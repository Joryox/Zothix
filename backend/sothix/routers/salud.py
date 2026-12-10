"""Rutas de salud: si Oracle responde y el estado detallado del sistema (en línea o con datos locales)."""
from __future__ import annotations

from django.http import HttpRequest
from sqlalchemy import func, select

from sothix.models import Observatory
from sothix.services import salud as srv_salud  # alias: la ruta `salud` taparía el módulo
from sothix.utils.hilos import RouterEnHilos
from sothix_web.middleware import bd

router = RouterEnHilos()


@router.get("/salud/detalle", tags=["panel"])
def salud_detalle(request: HttpRequest):
    """Cómo está el sistema: Oracle, modelos, caché de imágenes, fuentes externas y última ingesta.
    Dice si funciona «en línea» o con «datos locales» (sin conexión con ALeRCE)."""
    return srv_salud.detalle(bd(request))


@router.get("/salud", tags=["panel"])
def salud(request: HttpRequest):
    bd(request).scalar(select(func.count(Observatory.id)))  # prueba la conexión a Oracle
    return {"estado": "ok"}
