"""Rutas de Django. Todo vive bajo /api para pasar por el mismo proxy que la interfaz."""
from django.contrib import admin
from django.urls import path

urlpatterns = [
    path("api/admin/", admin.site.urls),
]
