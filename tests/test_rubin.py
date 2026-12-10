"""Rubin (LSST): conversión de flujos, recortes, etiquetas, guardado y API, sin red y sin dejar rastro."""
import gzip
import io

import numpy as np
import pytest
from astropy.io import fits
from starlette.testclient import TestClient

from sothix.services import rubin
from sothix.services.ia.datos import GEOMETRIA, centrar_en_lienzo, etiqueta_vision_rubin, normalizar


def test_flujo_a_magnitud_ab():
    m, e = rubin.flujo_a_mag(3631e9, 3631e8)  # 3631 Jy = magnitud AB 0
    assert abs(m) < 1e-3 and abs(e - 0.10857) < 1e-4
    m2, _ = rubin.flujo_a_mag(-1000.0, 100.0)  # flujo negativo de la diferencia: se usa su valor absoluto
    assert abs(m2 - (31.4 - 7.5)) < 1e-9
    assert rubin.flujo_a_mag(0, 1) == (None, None) and rubin.flujo_a_mag(None, None) == (None, None)


def _fits_multi(en_primaria: bool = True):
    img = np.arange(31 * 31, dtype=np.float32).reshape(31, 31)
    hdus = [fits.PrimaryHDU(img if en_primaria else None)]
    if not en_primaria:
        hdus.append(fits.ImageHDU(img, name="IMAGE"))
    hdus.append(fits.ImageHDU(np.ones((31, 31), np.float32), name="UNCERT"))
    buf = io.BytesIO()
    fits.HDUList(hdus).writeto(buf)
    return gzip.compress(buf.getvalue()), img


@pytest.mark.parametrize("en_primaria", [True, False])
def test_recorte_conserva_solo_la_imagen(en_primaria):
    blob, img = _fits_multi(en_primaria)
    out = rubin.recorte_principal(blob)
    with fits.open(io.BytesIO(gzip.decompress(out))) as h:
        assert len(h) == 1 and h[0].data.dtype.kind == "f" and h[0].data.dtype.itemsize == 4
        assert np.array_equal(h[0].data, img)


def test_recortes_de_rubin_se_centran_en_31():
    assert GEOMETRIA[2] == (31, True) and GEOMETRIA[1] == (63, False)
    c = centrar_en_lienzo(np.ones((30, 30), np.float32), 31)
    assert c.shape == (31, 31) and c.sum() == 900
    a = np.arange(33 * 33, dtype=np.float32).reshape(33, 33)
    assert centrar_en_lienzo(a, 31)[0, 0] == a[1, 1]  # recorta alrededor del centro
    assert normalizar(np.random.default_rng(1).normal(size=(30, 30)), 31, True).shape == (31, 31)


@pytest.mark.parametrize(("n_det", "clase", "p", "esperado"), [
    (1, "asteroid", 0.95, "real"),   # se mueve: real aunque tenga una sola detección
    (5, "AGN", 0.80, "real"),        # persiste y ALeRCE no lo llama artefacto
    (5, "bogus", 0.99, None),        # persiste pero ALeRCE lo llama artefacto: ambiguo, sin etiqueta
    (1, "bogus", 0.95, "falso"),
    (1, "bogus", 0.60, None),        # poca seguridad: sin etiqueta
    (2, "SN", 0.99, None),
])
def test_etiqueta_debil_de_rubin(n_det, clase, p, esperado):
    assert etiqueta_vision_rubin(n_det, clase, p) == esperado


def test_guardar_objeto_de_rubin_con_bandas_y_magnitudes():
    from sqlalchemy import select

    from sothix.core.db import session
    from sothix.models import AstroObject, Band, Detection, Stamp
    rec = rubin.recorte_principal(_fits_multi(True)[0])
    oid = "999000000000000001"
    p = dict(obj=dict(oid=int(oid), meanra=-10.0, meandec=-30.0, firstmjd=61300.0, lastmjd=61301.0),
             dets=[dict(measurement_id=999000000000000011, band=6, mjd=61300.0, psfFlux=1000.0, psfFluxErr=100.0,
                        reliability=0.8),
                   dict(measurement_id=999000000000000012, band=1, mjd=61301.0, psfFlux=-2000.0, psfFluxErr=100.0,
                        reliability=0.9)],
             probs=[dict(classifier_name=rubin.CLASIFICADOR, class_name="SN", probability=0.9, ranking=1)],
             ref=999000000000000011, stamps={k: rec for k in rubin.TIPOS})
    with session() as s:
        try:
            assert rubin.guardar(s, p, {})
            s.flush()
            o = s.scalar(select(AstroObject).where(AstroObject.oid == oid))
            assert o.survey_id == 2 and o.ra_deg == 350.0 and o.n_det == 2
            dets = s.execute(select(Detection.band_id, Detection.mag, Detection.is_diff_positive, Detection.broker_rb)
                             .where(Detection.object_id == o.id).order_by(Detection.mjd)).all()
            assert [d[0] for d in dets] == [16, 11]  # u y g de Rubin, no las de ZTF
            assert abs(dets[0][1] - 23.9) < 1e-9 and dets[0][2] is True and dets[1][2] is False
            assert abs(dets[0][3] - 0.8) < 1e-6  # la reliability de Rubin va donde ZTF guarda rb
            assert s.get(Band, 16).name == "u" and s.get(Band, 16).survey_id == 2
            n_rec = s.scalar(select(Stamp.id).join(Detection, Detection.id == Stamp.detection_id)
                             .where(Detection.object_id == o.id).limit(1))
            assert n_rec is not None
            assert not rubin.guardar(s, p, {})  # repetible: no duplica
        finally:
            s.rollback()


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application as app
    return TestClient(app)


def test_api_distingue_surveys(cli):
    r = cli.get("/api/v1/resumen").json()
    assert "Rubin" in r["survey"] and "ZTF" in r["por_survey"]
    filas = cli.get("/api/v1/candidatos?limite=400").json()
    assert filas and all(f["survey"] in ("ZTF", "Rubin") for f in filas)


def test_ingesta_en_vivo_solo_acepta_surveys_conocidos(cli):
    r = cli.post("/api/v1/vivo/ingerir?survey=marte", headers={"X-SothiX": "1"})
    assert r.status_code == 422
