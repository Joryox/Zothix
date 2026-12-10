"""Imágenes reales del cielo alrededor de una posición, sin WebGL.

Fuente: SkyView (NASA GSFC) con el Digitized Sky Survey 2 (STScI/AURA; uso libre educativo y sin lucro,
CC BY-NC-SA 4.0). Cada imagen se pide una sola vez, se comprime y se guarda en caché local.
"""
from __future__ import annotations

import io
import threading
import time
from pathlib import Path

import httpx
from PIL import Image

from sothix.core import fuentes
from sothix.core.config import RAIZ, get_settings

CACHE = RAIZ / "datos" / "cielo_cache"
SKYVIEW = "https://skyview.gsfc.nasa.gov/current/cgi/runquery.pl"
ALADIN_HIPS = "https://alasky.cds.unistra.fr/DSS/DSSColor/properties"
CREDITO = "Imagen: Digitized Sky Survey 2 (STScI/AURA, CC BY-NC-SA 4.0) vía SkyView (NASA GSFC)."
CREDITO_RECORTE = "Recorte de ciencia del telescopio guardado en Oracle (ZTF/Rubin vía ALeRCE), sin conexión con SkyView."
_bloqueo = threading.Lock()
_ultima = 0.0
_estado: dict = {}
PAUSA_S = 1.0  # como mínimo un segundo entre consultas a SkyView
TIEMPO_SKYVIEW_S = 8  # antes 45 s: nadie espera tanto frente a una página; si tarda, se usa el recorte
RADIO_RECORTE_DEG = 0.0003  # ~1″: el recorte debe ser del mismo objeto, no de un vecino


class SinImagen(Exception):
    pass


def _clave(ra: float, dec: float, fov: float) -> Path:
    return CACHE / f"{ra:.4f}_{dec:+.4f}_{fov:.3f}.jpg"


def clave_api(ra: float, dec: float, fov: float = 0.1) -> Path:
    """La misma clave de caché que usa /api/v1/cielo/imagen (redondea igual), para precargar sin duplicar."""
    return _clave(round(ra, 4), round(dec, 4), round(fov, 3))


def _turno() -> None:
    """Reserva el siguiente turno para hablar con SkyView y espera a que llegue.
    El candado solo protege la reserva (microsegundos), NO la descarga: así, si SkyView tarda, las demás
    peticiones (las que salen de la caché o del recorte) no se quedan formadas detrás. La pausa de 1 s
    entre consultas se mantiene porque cada turno empieza al menos PAUSA_S después del anterior."""
    global _ultima
    with _bloqueo:
        inicio = max(time.monotonic(), _ultima + PAUSA_S)
        _ultima = inicio
    espera = inicio - time.monotonic()
    if espera > 0:
        time.sleep(espera)


def imagen(ra: float, dec: float, fov: float = 0.1) -> tuple[bytes, bool]:
    """Devuelve (jpeg, vino_de_cache). Lanza SinImagen si la fuente no responde (o no hay red)."""
    f = _clave(ra, dec, fov)
    if f.exists():
        return f.read_bytes(), True
    if not fuentes.disponible("skyview", SKYVIEW):
        raise SinImagen("Sin conexión con SkyView.")
    _turno()
    try:
        r = httpx.get(SKYVIEW, params={"Survey": "DSS2 Red", "Position": f"{ra},{dec}", "Size": fov,
                                       "Pixels": 300, "Return": "JPEG"},
                      headers={"User-Agent": get_settings().alerce_user_agent}, timeout=TIEMPO_SKYVIEW_S,
                      follow_redirects=True)
    except httpx.HTTPError as e:
        fuentes.marcar_falla("skyview")  # los siguientes no esperan: caen directo al recorte
        raise SinImagen(f"SkyView no respondió ({type(e).__name__}).") from e
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
        if r.status_code >= 500:
            fuentes.marcar_falla("skyview")
        raise SinImagen(f"SkyView respondió {r.status_code} sin imagen.")
    img = Image.open(io.BytesIO(r.content)).convert("L")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=78, optimize=True)  # compresión: ~15 KB por imagen
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_bytes(buf.getvalue())
    return buf.getvalue(), False


def recorte_jpg(blob: bytes, survey_id: int, lado: int = 300) -> bytes:
    """Recorte FITS guardado en Oracle → JPEG en gris, con la MISMA normalización que
    /objetos/{oid}/recorte/{tipo}.png (ZTF en lienzo de 63×63; Rubin en su tamaño natural)."""
    import numpy as np

    from sothix.services.ia.datos import leer_fits, normalizar
    a = (normalizar(leer_fits(blob), *((None, False) if survey_id == 2 else (63, False))) + 1) / 2
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).resize((lado, lado), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=85)
    return buf.getvalue()


def recorte_cercano(s, ra: float, dec: float) -> bytes | None:
    """El recorte de ciencia del objeto guardado más cercano a (ra, dec), a menos de RADIO_RECORTE_DEG."""
    import math

    from sqlalchemy import select

    from sothix.models import AstroObject, Detection, Stamp
    r = RADIO_RECORTE_DEG
    dra = r / max(math.cos(math.radians(dec)), 1e-3)  # en ascensión recta los grados «se encogen» con la declinación
    filas = s.execute(select(AstroObject.id, AstroObject.ra_deg, AstroObject.dec_deg, AstroObject.survey_id)
                      .where(AstroObject.dec_deg.between(dec - r, dec + r),
                             AstroObject.ra_deg.between(ra - dra, ra + dra))).all()
    if not filas:
        return None

    def distancia(f) -> float:
        return math.hypot((f.ra_deg - ra) * math.cos(math.radians(dec)), f.dec_deg - dec)

    for f in sorted(filas, key=distancia):
        if distancia(f) > r:
            break
        blob = s.scalar(select(Stamp.fits_gz).join(Detection, Detection.id == Stamp.detection_id)
                        .where(Detection.object_id == f.id, Stamp.kind == "science").limit(1))
        if blob is not None:
            return recorte_jpg(blob, f.survey_id)
    return None


def imagen_o_recorte(s, ra: float, dec: float, fov: float = 0.1) -> tuple[bytes, str]:
    """La mejor imagen disponible SIN quedarse esperando: (jpeg, "cache" | "skyview" | "recorte").
    1) caché local, 2) SkyView si responde, 3) el recorte de ciencia guardado del objeto. Lanza SinImagen
    si no hay ninguna (posición sin objeto guardado y sin conexión)."""
    f = _clave(ra, dec, fov)
    if f.exists():
        return f.read_bytes(), "cache"
    try:
        datos, cache = imagen(ra, dec, fov)
        return datos, "cache" if cache else "skyview"
    except SinImagen:
        pass
    rec = recorte_cercano(s, ra, dec)
    if rec is None:
        raise SinImagen("Sin conexión con SkyView y sin recorte guardado en esta posición.")
    return rec, "recorte"


def estado(forzar: bool = False) -> dict:
    """¿Están disponibles las teselas que usa Aladin Lite y SkyView? Sin red responde falso al instante;
    con red, a lo más ~3 s la primera vez y luego desde memoria (fuentes.py recuerda las fallas 5 min)."""
    global _estado
    if fuentes.sin_red():
        return {"aladin_teselas": False, "skyview": False, "cache_local": any(CACHE.glob("*.jpg")),
                "comprobado_en": time.time()}
    if _estado and not forzar and time.time() - _estado["comprobado_en"] < 60:
        return _estado
    _estado = {"aladin_teselas": fuentes.disponible("aladin", ALADIN_HIPS, rechazar="unavailable"),
               "skyview": fuentes.disponible("skyview", SKYVIEW),
               "cache_local": any(CACHE.glob("*.jpg")),
               "comprobado_en": time.time()}
    return _estado


def noche(lat: float, lon: float, elev: float, puntos: list[dict], alt_min: float = 30, sep_min: float = 30,
          momento=None) -> dict:
    """El cielo para un lugar: cenit, Sol, Luna y qué candidatos se pueden observar.
    Sin `momento` (datetime con zona horaria) usa el instante actual; «Mira tu cielo» pasa la hora de la foto."""
    import datetime as dt

    import numpy as np
    from astropy import units as u
    from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_body, get_sun
    from astropy.time import Time
    from astropy.utils import iers

    iers.conf.auto_download = False
    iers.conf.iers_degraded_accuracy = "ignore"
    # Sin descarga, los datos IERS del paquete envejecen; sin este límite astropy falla pasados 30 días.
    iers.conf.auto_max_age = None
    ahora = Time(momento if momento is not None else dt.datetime.now(dt.UTC))
    loc = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=elev * u.m)
    marco = AltAz(obstime=ahora, location=loc)
    lst = ahora.sidereal_time("apparent", longitude=lon * u.deg).deg
    sol_alt = float(get_sun(ahora).transform_to(marco).alt.deg)
    luna = get_body("moon", ahora, loc)
    # Coordenadas geocéntricas (GCRS). NO .icrs: ICRS es baricéntrico y, para la Luna (384 000 km),
    # daría la dirección de la Tierra vista desde el Sol, casi 180° fuera de lugar.
    luna_eq = luna
    luna_hz = luna.transform_to(marco)
    sol = get_sun(ahora)
    elong = float(sol.separation(luna).rad)
    ilum = float((1 - np.cos(elong)) / 2)
    out = []
    if puntos:
        sc = SkyCoord([p["ra"] for p in puntos] * u.deg, [p["dec"] for p in puntos] * u.deg)
        hz = sc.transform_to(marco)
        sep = hz.separation(luna_hz).deg
        for p, a, z, s in zip(puntos, hz.alt.deg, hz.az.deg, sep, strict=True):
            out.append(dict(p, alt=round(float(a), 1), az=round(float(z), 1), sep_luna=round(float(s), 1),
                            sobre_horizonte=bool(a > 0),
                            observable=bool(sol_alt <= -18 and a >= alt_min and s >= sep_min)))
    out.sort(key=lambda x: (not x["observable"], not x["sobre_horizonte"], -x.get("prioridad", 0)))
    fase = ("de día" if sol_alt > 0 else "crepúsculo" if sol_alt > -18 else "noche astronómica")
    return dict(momento=ahora.utc.isot + "Z", lugar=dict(lat=lat, lon=lon, elev=elev), lst_deg=round(float(lst), 3),
                cenit=dict(ra=round(float(lst), 3), dec=lat), sol_alt=round(sol_alt, 1), fase=fase,
                luna=dict(ra=round(float(luna_eq.ra.deg), 3), dec=round(float(luna_eq.dec.deg), 3),
                          alt=round(float(luna_hz.alt.deg), 1), az=round(float(luna_hz.az.deg), 1), iluminacion=round(ilum, 2)),
                criterio=dict(altitud_min=alt_min, separacion_luna_min=sep_min, sol_max=-18),
                candidatos=out, sobre_horizonte=sum(c["sobre_horizonte"] for c in out),
                observables=sum(c["observable"] for c in out))
