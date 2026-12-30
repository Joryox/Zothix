"""Lo que varias rutas revisan igual: el lugar y la fecha que mandó la persona."""
from __future__ import annotations

from datetime import datetime

from ninja.errors import HttpError

from sothix.services.ia import metadatos

ANIOS = 1900, 2100     # fuera de estos años, las tablas del Sol, la Luna y los planetas ya no son exactas


def lugar_pedido(lugar: str | None, lat: float | None, lon: float | None) -> dict:
    """El lugar elegido de la lista o las coordenadas. Sin ninguno de los dos, todo queda vacío."""
    if lugar:
        elegido = metadatos.lugar(lugar)
        if elegido is None:
            raise HttpError(422, f"No conozco el lugar «{lugar}».")
        return dict(lat=elegido["lat"], lon=elegido["lon"], alt_m=elegido["elev"], zona=elegido["zona"],
                    nombre=elegido["nombre"])
    if (lat is None) != (lon is None):
        raise HttpError(422, "Envía la latitud y la longitud juntas.")
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HttpError(422, "Latitud o longitud fuera de rango.")
    return dict(lat=lat, lon=lon, alt_m=None, zona=None, nombre=None)


def fecha_pedida(fecha: str | None) -> datetime | None:
    """La fecha escrita por la persona, casi siempre sin zona horaria: es la hora de su reloj."""
    if not fecha:
        return None
    try:
        momento = datetime.fromisoformat(fecha.strip())
    except ValueError as e:
        raise HttpError(422, "La fecha debe tener el formato AAAA-MM-DDThh:mm.") from e
    if not ANIOS[0] <= momento.year < ANIOS[1]:
        raise HttpError(422, f"El año debe estar entre {ANIOS[0]} y {ANIOS[1]}.")
    return momento
