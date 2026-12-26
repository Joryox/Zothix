"""Rutas de los modelos que separan el cielo: sus métricas (para comparar) y cuál usa el sistema."""
from __future__ import annotations

from django.db import transaction
from django.http import HttpRequest
from ninja.errors import HttpError

from sothix.utils.auth import SESION
from sothix.utils.hilos import RouterEnHilos
from sothix_web import models as m

router = RouterEnHilos(tags=["modelos"])


def _ficha(x: m.Modelo) -> dict:
    return dict(id=x.id, tipo=x.tipo, nombre=x.get_tipo_display(), version=x.version, creado=x.creado.isoformat(),
                exactitud=x.exactitud, iou=x.iou, precision=x.precision, sensibilidad=x.sensibilidad,
                fotos_entrenamiento=x.fotos_entrenamiento, fotos_prueba=x.fotos_prueba, metricas=x.metricas,
                activo=x.activo)


@router.get("/modelos", summary="Los modelos entrenados con sus métricas en las fotos de prueba")
def lista(request: HttpRequest):
    """Del entrenamiento más reciente de cada tipo; el activo va primero."""
    vistos, salida = set(), []
    for x in m.Modelo.objects.defer("parametros").order_by("-activo", "-creado"):
        if x.tipo not in vistos:
            vistos.add(x.tipo)
            salida.append(_ficha(x))
    return salida


@router.post("/modelos/{int:mid}/activar", summary="Elige el modelo que usa el sistema", auth=SESION)
def activar(request: HttpRequest, mid: int):
    if not m.Modelo.objects.filter(pk=mid).exists():
        raise HttpError(404, "No existe ese modelo.")
    with transaction.atomic():
        m.Modelo.objects.filter(activo=True).update(activo=False)
        m.Modelo.objects.filter(pk=mid).update(activo=True)
    return dict(ok=True, activo=mid)
