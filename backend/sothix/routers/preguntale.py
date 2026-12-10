"""Rutas de «Pregúntale a SothiX»: el agente conversacional, su evaluación y el historial de una conversación."""
from __future__ import annotations

from django.http import HttpRequest
from ninja.errors import HttpError
from sqlalchemy import select

from sothix.models import ChatTurn
from sothix.schemas.preguntale import Pregunta
from sothix.services.ia.agente import respuestas
from sothix.utils.auth import CABECERA
from sothix.utils.hilos import RouterEnHilos
from sothix.utils.json import iso
from sothix_web.middleware import bd

router = RouterEnHilos()


@router.post("/preguntar", tags=["pregúntale"], auth=CABECERA)
def preguntar(request: HttpRequest, p: Pregunta):
    """Agente conversacional: responde solo con la base y los modelos, cita fuentes y guarda la traza."""
    return respuestas.responder(bd(request), p.pregunta, p.conversacion)


@router.get("/preguntar/evaluacion", tags=["pregúntale"])
def preguntar_evaluacion(request: HttpRequest):
    """Exactitud del clasificador de intenciones (Bayes ingenuo) frente a la línea base, en frases de prueba."""
    return respuestas.metricas()


@router.get("/conversaciones/{cid}", tags=["pregúntale"])
def conversacion(request: HttpRequest, cid: str):
    s = bd(request)
    filas = s.scalars(select(ChatTurn).where(ChatTurn.conversation_id == cid).order_by(ChatTurn.id)).all()
    if not filas:
        raise HttpError(404, "Conversación no encontrada")
    return [dict(pregunta=t.question, respuesta=t.answer, intencion=t.intent, confianza=t.confidence,
                 fuentes=(t.sources or {}).get("fuentes", []), traza=(t.trace or {}).get("pasos", []), cuando=iso(t.created_at))
            for t in filas]
