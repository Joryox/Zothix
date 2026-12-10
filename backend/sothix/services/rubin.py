"""Rubin (LSST) · Ingesta de alertas públicas del Observatorio Vera C. Rubin vía ALeRCE (api-lsst).

Mismo cuidado que con ZTF: pocos hilos, pausa entre peticiones, espera creciente si el servicio pide calma
y cada petición queda en la bitácora. Diferencias con ZTF que se respetan sin inventar nada:
- Los flujos vienen en nanoJansky (nJy). Magnitud AB: m = 31.4 − 2.5·log10(|flujo|), porque 3631 Jy = 0 mag AB.
- El puntaje real/falso de cada detección se llama «reliability» (modelo de Rubin); se guarda donde ZTF guarda rb.
- Los recortes son de 31×31 píxeles a 0.2″/píxel (ZTF: 63×63 a 1″/píxel). Se guarda solo la imagen principal.
- El filtro por clase del servicio de Rubin sí funciona (en el de ZTF no).
"""
from __future__ import annotations

import gzip
import io
import math
import time
from concurrent.futures import ThreadPoolExecutor

import httpx
import numpy as np
from astropy.io import fits
from sqlalchemy import select
from sqlalchemy.orm import Session

from sothix.core.config import get_settings
from sothix.core.eventos import registrar
from sothix.models import AstroObject, BrokerClassification, Detection, IngestRun, Stamp
from sothix.services.ingest import Alerce, id_clase
from sothix.setup.seed import RUBIN, RUBIN_BANDA_OFFSET, seed_catalogs

SURVEY_ID = RUBIN["id"]
TIPOS = {"science": "cutoutScience", "template": "cutoutTemplate", "difference": "cutoutDifference"}
CLASIFICADOR = "stamp_classifier_rubin_beta_20260421"  # el más reciente de ALeRCE para Rubin (beta)
ZP_AB_NJY = 31.4


def flujo_a_mag(flujo: float | None, error: float | None) -> tuple[float | None, float | None]:
    """Flujo de la imagen diferencia (nJy, con signo) → magnitud AB de su valor absoluto y su error."""
    if flujo is None or not math.isfinite(flujo) or flujo == 0:
        return None, None
    m = ZP_AB_NJY - 2.5 * math.log10(abs(flujo))
    e = 1.0857 * abs(error / flujo) if error is not None and math.isfinite(error) else None
    return m, e


def recorte_principal(blob: bytes) -> bytes:
    """El servicio entrega FITS comprimido con varias extensiones (imagen, incertidumbre, máscara, PSF).
    Se conserva solo la imagen principal, como en ZTF, y se vuelve a comprimir."""
    data = gzip.decompress(blob) if blob[:2] == b"\x1f\x8b" else blob
    if data[:2] == b"\x1f\x8b":
        data = gzip.decompress(data)
    with fits.open(io.BytesIO(data), ignore_missing_simple=True) as h:
        hdu = next(x for x in h if x.data is not None)
        img = np.asarray(hdu.data, dtype=np.float32)
        cab = fits.Header()
        cab["BUNIT"] = hdu.header.get("BUNIT", "nJy")
        cab["ORIGEN"] = "Rubin/LSST via ALeRCE"
    buf = io.BytesIO()
    fits.PrimaryHDU(img, header=cab).writeto(buf)
    return gzip.compress(buf.getvalue())


class AlerceRubin(Alerce):
    def __init__(self, eventos: bool = True) -> None:
        super().__init__(eventos=eventos, base=get_settings().alerce_lsst_url, etiqueta="ALeRCE Rubin")

    def stamp(self, oid: str, measurement_id: int, kind: str) -> bytes | None:  # type: ignore[override]
        for intento in range(3):
            time.sleep(self.st.alerce_pause_seconds)
            try:
                t0 = time.monotonic()
                r = self.http.get(f"{self.base}/stamps_api/stamp", params=dict(
                    oid=oid, measurement_id=measurement_id, stamp_type=TIPOS[kind], file_format="fits", survey_id="lsst"))
                if self.eventos:
                    registrar("peticion", f"ALeRCE Rubin recorte {kind} → {r.status_code}",
                              {"ruta": "stamps_api/stamp", "estado": r.status_code, "fuente": self.etiqueta,
                               "ms": round((time.monotonic() - t0) * 1000)})
                if r.status_code == 200:
                    return recorte_principal(r.content)
                if r.status_code == 404:
                    return None
            except (httpx.TransportError, OSError, StopIteration):
                pass
            time.sleep(2 ** intento)
        return None

    def listar(self, n: int, paginas_max: int = 40, **filtros) -> list[dict]:  # type: ignore[override]
        """Objetos (sin repetir; el servicio da una fila por clasificador) ordenados por última detección."""
        out: dict[str, dict] = {}
        pagina = 1
        while len(out) < n and pagina <= paginas_max:
            params = dict(survey="lsst", page=pagina, page_size=100, order_by="lastmjd", order_mode="DESC")
            params.update(filtros)
            items = self.get("/object_api/list_objects", params).get("items", [])
            if not items:
                break
            for o in items:
                out.setdefault(str(o["oid"]), o)
            pagina += 1
        return list(out.values())[:n]

    def detecciones(self, oid: str) -> list[dict]:
        return sorted(self.get("/lightcurve_api/detections", dict(survey_id="lsst", oid=oid)), key=lambda d: d["mjd"])

    def paquete(self, o: dict) -> dict:
        oid = str(o["oid"])
        dets = self.detecciones(oid)
        if not dets:
            raise IndexError(f"{oid} sin detecciones publicadas")
        probs = self.get("/probability_api/probability", dict(survey_id="lsst", oid=oid))
        con_stamp = [d for d in dets if d.get("has_stamp")] or dets[:1]
        ref = int(con_stamp[0]["measurement_id"])
        stamps = {k: self.stamp(oid, ref, k) for k in TIPOS}
        return dict(obj=o, dets=dets, probs=probs, ref=ref, stamps=stamps)


def guardar(s: Session, p: dict, cache: dict) -> bool:
    o = p["obj"]
    oid = str(o["oid"])
    if s.scalar(select(AstroObject.id).where(AstroObject.oid == oid)):
        return False
    ao = AstroObject(oid=oid, survey_id=SURVEY_ID, ra_deg=o["meanra"] % 360, dec_deg=o["meandec"],
                     first_mjd=o["firstmjd"], last_mjd=o["lastmjd"], n_det=len(p["dets"]))
    s.add(ao)
    s.flush()
    ref_det = None
    vistos: set[int] = set()
    for d in p["dets"]:
        mid = int(d["measurement_id"])
        if mid in vistos:
            continue
        vistos.add(mid)
        mag, err = flujo_a_mag(d.get("psfFlux"), d.get("psfFluxErr"))
        det = Detection(object_id=ao.id, candid=mid, band_id=RUBIN_BANDA_OFFSET + int(d["band"]), mjd=d["mjd"],
                        mag=mag, mag_err=err, broker_rb=d.get("reliability"),
                        is_diff_positive=(d.get("psfFlux") or 0) > 0)
        s.add(det)
        if mid == int(p["ref"]):
            ref_det = det
    s.flush()
    if ref_det is not None and all(p["stamps"].values()):  # recortes solo si están completos
        for kind, blob in p["stamps"].items():
            s.add(Stamp(detection_id=ref_det.id, kind=kind, fits_gz=blob))
    dup = set()
    for pr in p["probs"]:
        clave = (pr["classifier_name"], pr["class_name"])
        if clave in dup:
            continue
        dup.add(clave)
        tax = "stamp_classifier" if pr["classifier_name"].startswith("stamp_classifier") else pr["classifier_name"][:40]
        s.add(BrokerClassification(object_id=ao.id, classifier=pr["classifier_name"][:60],
                                   class_id=id_clase(s, tax, pr["class_name"], cache),
                                   probability=pr["probability"], ranking=pr["ranking"]))
    return True


# ---------- muestras para entrenar ----------
# Hallazgo (18-nov-2026): en los datos publicados, ninguna alerta de Rubin se dispara con reliability < 0.5
# (objetos de una sola detección: mínimo 0.502; en 1100 revisados ninguno < 0.25). Las detecciones anteriores
# del historial sí pueden ser más bajas; los datos no dicen si el filtro es de Rubin o del broker. La etiqueta
# «falso» de ZTF (una detección con rb < 0.25) no existe en Rubin, así que aquí «falso» = una sola detección
# que el clasificador de recortes de ALeRCE para Rubin llama «bogus» con p >= 0.9: un segundo filtro.
def muestra_falsos(api: AlerceRubin, n: int, ahora_mjd: float) -> list[dict]:
    """Etiqueta débil de «falso»: objeto reciente con UNA detección que ALeRCE ve como artefacto (p >= 0.9)."""
    out = api.listar(n, classifier=CLASIFICADOR, class_name="bogus", ranking=1, probability=0.9,
                     n_det=[1, 1], firstmjd=[ahora_mjd - 30, ahora_mjd + 1])
    print(f"[rubin] falsos débiles: {len(out)}", flush=True)
    return out


def muestra_reales(api: AlerceRubin, n: int, ahora_mjd: float) -> list[dict]:
    """Contraparte «real» de la misma época: objetos recientes que persisten (3 a 40 detecciones)."""
    return api.listar(n, n_det=[3, 40], firstmjd=[ahora_mjd - 45, ahora_mjd + 1])


def muestra_clase(api: AlerceRubin, clase: str, n: int, p_min: float = 0.9, **filtros) -> list[dict]:
    """Objetos de una clase del clasificador de recortes de ALeRCE para Rubin (aquí el filtro sí funciona)."""
    objs = api.listar(n * 2, classifier=CLASIFICADOR, class_name=clase, ranking=1, probability=p_min, **filtros)
    return objs[:n]


def ingest(s: Session, n_falsos: int = 0, n_reales: int = 0, clases: dict[str, int] | None = None,
           n_det_curvas: tuple[int, int] = (20, 400)) -> int:
    import datetime as dt
    seed_catalogs(s)
    run = IngestRun(params=dict(survey="Rubin (LSST)", falsos=n_falsos, reales=n_reales, clases=clases or {}))
    s.add(run)
    s.flush()
    api = AlerceRubin()
    ahora = dt.datetime.now(dt.UTC).timestamp() / 86400 + 40587
    lotes: list[tuple[str, list[dict]]] = []
    if n_falsos:
        lotes.append(("falsos", muestra_falsos(api, n_falsos, ahora)))
    if n_reales:
        lotes.append(("reales recientes", muestra_reales(api, n_reales, ahora)))
    for clase, k in (clases or {}).items():
        filtros = {} if clase == "asteroid" else {"n_det": list(n_det_curvas)}
        lotes.append((f"clase {clase}", muestra_clase(api, clase, k, **filtros)))
    cache: dict = {}
    nuevos = 0
    for nombre, objs in lotes:
        def bajar(o):
            try:
                return api.paquete(o)
            except (IndexError, RuntimeError) as e:
                registrar("aviso", f"Rubin {o['oid']}: {e}; se omite", {"oid": str(o["oid"])})
                return None
        with ThreadPoolExecutor(get_settings().alerce_max_concurrency) as ex:
            for p in ex.map(bajar, objs):
                if p is not None and guardar(s, p, cache):
                    nuevos += 1
        s.commit()
        print(f"[rubin] {nombre}: {len(objs)} objetos, acumulado nuevos {nuevos}", flush=True)
    run.n_objects = nuevos
    run.finished_at = dt.datetime.now(dt.UTC)
    run.note = "Rubin (LSST) vía ALeRCE api-lsst"
    s.commit()
    return nuevos
