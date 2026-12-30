"""Rutas del cielo de un momento y un lugar.

- /cielo, para el planetario y para «Apuntar»: el Sol, la Luna y los planetas; la rotación que pasa del marco del lugar
  (este, norte, arriba) al del cielo; y cuánto se aparta la brújula del norte.
- /esta-noche: qué conviene buscar y por qué. Son las recomendaciones del paso 6, sin foto."""
from __future__ import annotations

from datetime import datetime

from django.http import HttpRequest
from django.utils import timezone

from sothix.services.ia import astronomia, explicacion, metadatos
from sothix.services.ia.camara import declinacion_magnetica, local_a_cielo
from sothix.utils.hilos import RouterEnHilos
from sothix.utils.peticion import fecha_pedida, lugar_pedido
from sothix_web import datos

router = RouterEnHilos(tags=["cielo"])


def _momento(fecha: str | None, zona: str | None, lat: float | None, lon: float | None) -> datetime:
    """La fecha pedida o, sin ella, ahora; con la hora de ese lugar."""
    pedida = fecha_pedida(fecha) or timezone.now().astimezone(
        metadatos.zona(zona) if zona else metadatos.zona_del_lugar(lat, lon))
    return metadatos.fecha_con_zona(pedida, zona, lat, lon)


@router.get("/cielo", summary="Sol, Luna y planetas en un momento y lugar")
def cielo(request: HttpRequest, lat: float, lon: float, fecha: str | None = None, zona: str | None = None):
    """`fecha` en hora local (AAAA-MM-DDThh:mm; sin ella, ahora) y `zona` horaria IANA (por omisión, la de ese lugar).
    `declinacion` son los grados que hay que sumarle a la brújula para tener el norte verdadero."""
    lugar_pedido(None, lat, lon)
    momento = _momento(fecha, zona, lat, lon)
    salida = astronomia.cielo(momento, lat, lon)
    salida["local_a_cielo"] = [[round(float(v), 6) for v in fila] for fila in local_a_cielo(momento, lat, lon)]
    salida["declinacion"] = declinacion_magnetica(lat, lon)
    return salida


@router.get("/esta-noche", summary="Qué buscar en el cielo esta noche y por qué")
def esta_noche(request: HttpRequest, lugar: str | None = None, lat: float | None = None, lon: float | None = None,
               fecha: str | None = None):
    """Hasta tres recomendaciones del sistema experto, sin foto. El lugar es uno de /lugares, o `lat` y `lon`; sin él se
    supone la Ciudad de México y se avisa. Con `fecha` (hora local) responde para otra noche. No guarda nada."""
    sitio = lugar_pedido(lugar, lat, lon)
    ahora = _momento(fecha, sitio["zona"], sitio["lat"], sitio["lon"])
    return explicacion.esta_noche(datos.catalogo(), ahora, sitio["lat"], sitio["lon"], sitio["nombre"], datos.fichas())
