"""Rutas de salud: si Oracle responde y en qué estado está el sistema."""
from __future__ import annotations

from django.db import connection
from django.http import HttpRequest

from sothix.utils.hilos import RouterEnHilos
from sothix_web import models as m

router = RouterEnHilos(tags=["salud"])


@router.get("/salud", summary="¿Responde el servidor y la base de datos?")
def salud(request: HttpRequest):
    with connection.cursor() as c:
        c.execute("select 1 from dual")
    return {"estado": "ok"}


@router.get("/salud/detalle", summary="Qué hay en la base y qué modelo se usa")
def detalle(request: HttpRequest):
    activo = m.Modelo.objects.defer("parametros").filter(activo=True).first()
    return dict(
        estrellas=m.Estrella.objects.count(), constelaciones=m.Constelacion.objects.count(),
        analisis=m.Analisis.objects.count(), fotos_entrenamiento=m.FotoEntrenamiento.objects.count(),
        cuadritos=m.BloqueEtiquetado.objects.count(),
        modelo=None if activo is None else dict(id=activo.id, nombre=activo.get_tipo_display(),
                                                exactitud=activo.exactitud, version=activo.version))
