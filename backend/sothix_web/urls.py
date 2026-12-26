"""Rutas de Django. Todo vive bajo /api para pasar por el mismo proxy que la interfaz
(Vite en desarrollo; Caddy en el servidor)."""
from django.contrib import admin
from django.contrib.staticfiles.views import serve
from django.urls import path, re_path

from sothix.api import app

urlpatterns = [
    path("api/admin/", admin.site.urls),
    # Estilos del admin y de /api/docs, servidos por Django sin depender de internet (Swagger va incluido).
    re_path(r"^api/static/(?P<path>.*)$", serve, {"insecure": True}),
    path("api/", app.urls),
]
