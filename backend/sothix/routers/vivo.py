"""Rutas del centro de control en vivo: métricas, ingesta pequeña bajo demanda, últimos eventos y transmisión (SSE).

services/vivo.py carga PyTorch; por eso se importa dentro de cada ruta y la API arranca sin esperarlo."""
from __future__ import annotations

import json

from django.http import HttpRequest, StreamingHttpResponse
from ninja import Query
from ninja.errors import HttpError
from sqlalchemy import select

from sothix.models import SystemEvent
from sothix.utils.auth import CABECERA
from sothix.utils.hilos import RouterEnHilos
from sothix.utils.json import iso
from sothix_web.middleware import bd

router = RouterEnHilos()


@router.get("/vivo", tags=["en vivo"])
def vivo(request: HttpRequest):
    """Métricas reales del momento: peticiones a ALeRCE, esperas, filas, inferencias y estado de la ingesta."""
    from sothix.services.vivo import metricas
    return metricas()


@router.post("/vivo/ingerir", tags=["en vivo"], auth=CABECERA)
def vivo_ingerir(request: HttpRequest, n: int = Query(6, ge=1, le=10), survey: str = Query("ztf", pattern="^(ztf|rubin)$")):
    """Dispara una ingesta real y pequeña de ZTF o de Rubin (máximo 10 objetos, una cada minuto como mínimo)."""
    from sothix.services.vivo import lanzar
    ok, msg = lanzar(n, survey)
    if not ok:
        raise HttpError(429, msg)
    return {"ok": True, "mensaje": msg}


@router.get("/vivo/recientes", tags=["en vivo"])
def vivo_recientes(request: HttpRequest, n: int = Query(40, ge=1, le=200)):
    """Los últimos eventos de la bitácora (para no abrir la página con la lista vacía)."""
    s = bd(request)
    from sothix.services.vivo import valor_json
    filas = s.scalars(select(SystemEvent).order_by(SystemEvent.id.desc()).limit(n)).all()
    return json.loads(json.dumps([dict(id=e.id, tipo=e.kind, mensaje=e.message, datos=e.data or {}, cuando=iso(e.created_at))
                                  for e in filas], default=valor_json))


@router.get("/vivo/eventos", tags=["en vivo"])
def vivo_eventos(request: HttpRequest, desde: int | None = None, max_segundos: float = Query(3600, ge=1, le=3600)):
    """Transmisión de eventos del servidor (SSE) leída de la bitácora real; llega evento por evento."""
    from sothix.services.vivo import flujo_async
    return StreamingHttpResponse(flujo_async(desde, max_segundos), content_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
