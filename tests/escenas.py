"""Fotos dibujadas para probar el paso 6: la que se habría tomado en un lugar, a una hora y hacia un rumbo.

Se sabe de antemano qué debe salir en ellas y no dependen de ningún archivo."""
import io
from datetime import datetime
from functools import lru_cache
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image
from scipy import ndimage

from sothix.services.ia import analisis, simulador
from sothix.services.ia.camara import ejes_locales, local_a_cielo
from sothix.services.ia.catalogo import desde_csv

CAT = desde_csv()
MEXICO = ZoneInfo("America/Mexico_City")
CDMX, SIDNEY = dict(lat=19.43, lon=-99.13), dict(lat=-33.87, lon=151.21)
NOCHE = datetime(2026, 12, 29, 21, 0, tzinfo=MEXICO)       # Orión ya salió por el este; la Luna, todavía no
ABRIL = datetime(2027, 4, 20, 21, 0, tzinfo=MEXICO)        # la Osa Mayor está muy arriba, al norte


@lru_cache
def foto(fecha: datetime = NOCHE, rumbo: float = 120, altura: float = 45, campo: float = 65, m_lim: float = 4.5,
         movida: int = 0) -> bytes:
    """El cielo de la Ciudad de México a esa hora. `movida` son los píxeles que se corrió la cámara durante la toma."""
    rng = np.random.default_rng(3)
    R = local_a_cielo(fecha, **CDMX) @ ejes_locales(rumbo, altura, 0)
    gris, _ = simulador.dibujar(simulador.simular(CAT, rng, campo=campo, m_lim=m_lim, R=R, k1=0.0), rng)
    if movida:
        gris = np.clip(ndimage.uniform_filter1d(gris, movida, axis=1) * 3, 0, 1)
    buf = io.BytesIO()
    Image.fromarray((np.clip(np.stack([gris] * 3, -1), 0, 1) * 255).astype(np.uint8)).save(buf, "PNG")
    return buf.getvalue()


def orion() -> bytes:
    return foto()


def osa_mayor() -> bytes:
    return foto(ABRIL, rumbo=10, altura=50)


def pocas_estrellas() -> bytes:
    return foto(rumbo=90, altura=30, campo=30, m_lim=3.0)


def analizar(contenido: bytes, ahora: datetime = NOCHE, fichas: dict | None = None, **datos) -> dict:
    return analisis.analizar(contenido, CAT, ahora=ahora, fichas=fichas, **datos).respuesta
