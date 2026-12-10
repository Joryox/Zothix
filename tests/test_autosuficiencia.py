"""Spec 03 · Autosuficiencia (RF-34, RF-35): sin fuentes externas SothiX sigue funcionando con Oracle.

Se fuerza el modo sin red (como SOTHIX_SIN_RED=1) sobre la configuración en memoria; monkeypatch la
restaura al terminar. Lo que estas pruebas escriben en la bitácora se borra al final (base compartida).
"""
import functools
import time

import pytest
from sqlalchemy import delete, func, select

from sothix.core import fuentes
from sothix.core.config import get_settings
from sothix.core.db import session
from sothix.models import AstroObject, Candidate, Prediction, SystemEvent


@pytest.fixture
def sin_red(monkeypatch):
    monkeypatch.setattr(get_settings(), "sin_red", True)
    fuentes.olvidar()
    yield
    fuentes.olvidar()


def test_sin_red_imagen_cae_a_recorte(sin_red):
    from sothix.services import cielo
    with session() as s:
        o = s.scalar(select(AstroObject).join(Candidate, Candidate.object_id == AstroObject.id)
                     .where(AstroObject.survey_id == 1).order_by(AstroObject.id).limit(1))
        assert o is not None, "hace falta al menos un candidato con recortes en la base"
        ra, dec = round(o.ra_deg, 4), round(o.dec_deg, 4)
        if cielo._clave(ra, dec, 0.1).exists():  # si ya está en caché, se prueba con otro tamaño de campo
            fov = 0.123
        else:
            fov = 0.1
        assert not cielo._clave(ra, dec, fov).exists()
        t0 = time.monotonic()
        datos, fuente = cielo.imagen_o_recorte(s, ra, dec, fov)
        assert fuente == "recorte"
        assert datos[:2] == b"\xff\xd8"  # JPEG
        assert time.monotonic() - t0 < 3  # nunca espera a un servidor externo
        assert cielo.estado()["skyview"] is False
        with pytest.raises(cielo.SinImagen):  # posición sin objeto guardado
            cielo.imagen_o_recorte(s, 1.2345, -80.4321, 0.1)


def test_salud_detalle(sin_red):
    from sothix.services import salud
    with session() as s:
        t0 = time.monotonic()
        d = salud.detalle(s)
    assert time.monotonic() - t0 < 1.5
    for k in ("oracle", "modelos", "cache", "fuentes", "ultima_ingesta", "modo"):
        assert k in d
    assert d["oracle"]["ok"] is True
    assert d["modo"] == "datos locales"
    assert set(d["fuentes"].values()) == {False}
    assert {"imagenes", "candidatos", "cobertura"} <= set(d["cache"])
    assert "vision_cnn.pt" in d["modelos"]["presentes"]


def test_replica_sin_alerce(sin_red, monkeypatch):
    from sothix.services import vivo
    # Sin pausa entre alertas para que la prueba sea rápida (la pausa es solo para la pantalla).
    monkeypatch.setattr(vivo, "_repeticion", functools.partial(vivo._repeticion, pausa=0))
    with session() as s:
        desde = s.scalar(select(func.max(SystemEvent.id))) or 0
        predicciones = s.scalar(select(func.count(Prediction.id)))
    try:
        t0 = time.monotonic()
        vivo._trabajo(2, "ztf")  # el mismo camino que «Ingerir»: debe notar que no hay red y reproducir
        assert time.monotonic() - t0 < 60
        with session() as s:
            eventos = s.scalars(select(SystemEvent).where(SystemEvent.id > desde, SystemEvent.kind == "repeticion")
                                .order_by(SystemEvent.id)).all()
            otros = s.scalars(select(SystemEvent.kind).where(
                SystemEvent.id > desde, SystemEvent.kind.in_(("inferencia", "ingesta_inicio", "peticion")))).all()
            assert s.scalar(select(func.count(Prediction.id))) == predicciones
        assert "Sin conexión con ALeRCE" in eventos[0].message
        por_objeto = [e for e in eventos if (e.data or {}).get("oid")]
        assert len(por_objeto) == 2
        # La inferencia real corrió (o, si un modelo está dañado, el evento dice cuál falló en vez de callarlo)
        assert all(e.data["resultados"] or e.data["error"] for e in por_objeto)
        assert not otros  # ni inferencias registradas ni peticiones a ALeRCE
        assert vivo.ESTADO["activa"] is False and vivo.ESTADO["error"] is None
    finally:
        with session() as s:
            s.execute(delete(SystemEvent).where(SystemEvent.id > desde, SystemEvent.kind == "repeticion"))
            s.execute(delete(SystemEvent).where(SystemEvent.id > desde, SystemEvent.kind == "error",
                                                SystemEvent.message.like("La repetición%")))
