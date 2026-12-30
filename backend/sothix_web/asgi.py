"""Punto de entrada ASGI (uvicorn). ASGI y no WSGI porque varias peticiones lentas (una foto) no deben formarse una detrás de otra."""
import logging
import os
import threading

from django.core.asgi import get_asgi_application
from django.db import connections


def sin_parametros(registro: logging.LogRecord) -> bool:
    """uvicorn anota cada petición con su dirección completa. Se le quita lo que va después de «?», porque ahí viajan la
    latitud y la longitud de quien usa el planetario: el lugar no debe quedar en los registros del servidor."""
    if isinstance(registro.args, tuple) and len(registro.args) == 5:      # (cliente, método, dirección, versión, estado)
        cliente, metodo, direccion, *resto = registro.args
        registro.args = (cliente, metodo, str(direccion).split("?")[0], *resto)
    return True


def preparar() -> None:
    """Carga el catálogo y el modelo antes de la primera foto. Va en otro hilo para que el servidor conteste desde el inicio."""
    from sothix_web import datos  # aquí y no arriba: necesita que Django ya esté configurado
    try:
        datos.preparar()
    except Exception:
        logging.getLogger(__name__).exception("No se cargó el catálogo o el modelo al arrancar: lo hará la primera foto.")
    finally:
        connections.close_all()


logging.getLogger("uvicorn.access").addFilter(sin_parametros)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sothix_web.settings")
application = get_asgi_application()
threading.Thread(target=preparar, name="preparar").start()
