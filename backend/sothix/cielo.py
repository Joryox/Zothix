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

from sothix.config import RAIZ, get_settings

CACHE = RAIZ / "datos" / "cielo_cache"
SKYVIEW = "https://skyview.gsfc.nasa.gov/current/cgi/runquery.pl"
ALADIN_HIPS = "https://alasky.cds.unistra.fr/DSS/DSSColor/properties"
CREDITO = "Imagen: Digitized Sky Survey 2 (STScI/AURA, CC BY-NC-SA 4.0) vía SkyView (NASA GSFC)."
_bloqueo = threading.Lock()
_ultima = 0.0
_estado: dict = {}
PAUSA_S = 1.0  # como mínimo un segundo entre consultas a SkyView


class SinImagen(Exception):
    pass


def _clave(ra: float, dec: float, fov: float) -> Path:
    return CACHE / f"{ra:.4f}_{dec:+.4f}_{fov:.3f}.jpg"


def imagen(ra: float, dec: float, fov: float = 0.1) -> tuple[bytes, bool]:
    """Devuelve (jpeg, vino_de_cache). Lanza SinImagen si la fuente no responde."""
    global _ultima
    f = _clave(ra, dec, fov)
    if f.exists():
        return f.read_bytes(), True
    with _bloqueo:
        espera = PAUSA_S - (time.monotonic() - _ultima)
        if espera > 0:
            time.sleep(espera)
        try:
            r = httpx.get(SKYVIEW, params={"Survey": "DSS2 Red", "Position": f"{ra},{dec}", "Size": fov,
                                           "Pixels": 300, "Return": "JPEG"},
                          headers={"User-Agent": get_settings().alerce_user_agent}, timeout=45, follow_redirects=True)
        except httpx.HTTPError as e:
            raise SinImagen(f"SkyView no respondió ({type(e).__name__}).") from e
        finally:
            _ultima = time.monotonic()
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image/"):
        raise SinImagen(f"SkyView respondió {r.status_code} sin imagen.")
    img = Image.open(io.BytesIO(r.content)).convert("L")
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=78, optimize=True)  # compresión: ~15 KB por imagen
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_bytes(buf.getvalue())
    return buf.getvalue(), False


def estado(forzar: bool = False) -> dict:
    """¿Están disponibles las teselas que usa Aladin Lite y SkyView? (se comprueba cada 10 minutos)."""
    global _estado
    if _estado and not forzar and time.time() - _estado["comprobado_en"] < 600:
        return _estado

    def ok(url: str, **kw) -> bool:
        try:
            r = httpx.get(url, timeout=8, follow_redirects=True, **kw)
            return r.status_code == 200 and "unavailable" not in r.text[:3000].lower()
        except httpx.HTTPError:
            return False

    _estado = {"aladin_teselas": ok(ALADIN_HIPS),
               "skyview": any(CACHE.glob("*.jpg")) or ok("https://skyview.gsfc.nasa.gov/current/docs/overview.html"),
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
