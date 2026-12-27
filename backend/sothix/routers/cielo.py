"""Ruta del cielo de un momento y un lugar, para el planetario y para «Apuntar»: el Sol, la Luna y los planetas; la
rotación que pasa del marco del lugar (este, norte, arriba) al del cielo; y cuánto se aparta la brújula del norte."""
from __future__ import annotations

from datetime import datetime

from django.http import HttpRequest
from django.utils import timezone
from ninja.errors import HttpError

from sothix.services.ia import astronomia, metadatos
from sothix.services.ia.camara import declinacion_magnetica, local_a_cielo
from sothix.utils.hilos import RouterEnHilos

router = RouterEnHilos(tags=["cielo"])


@router.get("/cielo", summary="Sol, Luna y planetas en un momento y lugar")
def cielo(request: HttpRequest, lat: float, lon: float, fecha: str | None = None, zona: str | None = None):
    """`fecha` en hora local (AAAA-MM-DDThh:mm; sin ella, ahora) y `zona` horaria IANA (por omisión, la del centro de
    México). `declinacion` son los grados que hay que sumarle a la brújula para tener el norte verdadero."""
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HttpError(422, "Latitud o longitud fuera de rango.")
    try:
        momento = metadatos.fecha_con_zona(datetime.fromisoformat(fecha) if fecha else
                                           timezone.now().astimezone(metadatos.zona(zona)), zona)
    except ValueError as e:
        raise HttpError(422, "La fecha debe tener el formato AAAA-MM-DDThh:mm.") from e
    salida = astronomia.cielo(momento, lat, lon, con_eventos=False)
    salida["local_a_cielo"] = [[round(float(v), 6) for v in fila] for fila in local_a_cielo(momento, lat, lon)]
    salida["declinacion"] = declinacion_magnetica(lat, lon)
    return salida
