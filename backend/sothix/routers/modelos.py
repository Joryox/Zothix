"""Rutas de los modelos de IA: la lista con sus métricas, las métricas completas del entrenamiento y sus figuras."""
from __future__ import annotations

import json

from django.http import HttpRequest, HttpResponse
from ninja.errors import HttpError
from sqlalchemy import select

from sothix.core.config import RAIZ
from sothix.models import MLModel
from sothix.services import vocabulario as V
from sothix.utils.hilos import RouterEnHilos
from sothix_web.middleware import bd

router = RouterEnHilos()
RES = RAIZ / "modelos" / "resultados"


@router.get("/modelos", tags=["modelos"])
def modelos(request: HttpRequest):
    s = bd(request)
    out = []
    for m in s.scalars(select(MLModel).order_by(MLModel.id)):
        info = V.modelo(m.name)
        out.append(dict(id=m.id, codigo=m.name, nombre=info["nombre"], que_hace=info["que_hace"],
                        materia=info["materia"], tarea=m.task, linea_base=m.is_baseline,
                        principal=bool((m.params or {}).get("principal")), metricas=m.metrics,
                        entrenado=m.trained_at.isoformat()))
    return out


@router.get("/resultados", tags=["modelos"])
def resultados(request: HttpRequest):
    """Métricas completas guardadas al entrenar (para dibujar las gráficas en la interfaz)."""
    leer = lambda n: json.loads((RES / n).read_text()) if (RES / n).exists() else {}  # noqa: E731
    v, c, r = leer("vision_metricas.json"), leer("curvas_metricas.json"), leer("vision_rubin_metricas.json")
    v.pop("errores_prueba", None)
    r.pop("errores_prueba", None)
    return dict(vision=v, curvas=c, rubin=r)


@router.get("/figuras/{nombre}.png", tags=["modelos"])
def figura(request: HttpRequest, nombre: str):
    f = RES / f"{nombre}.png"
    if "/" in nombre or not f.exists():
        raise HttpError(404, "Figura no disponible")
    return HttpResponse(f.read_bytes(), content_type="image/png")
