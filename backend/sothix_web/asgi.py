"""Punto de entrada ASGI (uvicorn). ASGI y no WSGI porque varias peticiones lentas (una foto) no deben formarse una detrás de otra."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sothix_web.settings")
application = get_asgi_application()
