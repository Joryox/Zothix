"""Rutas del panel: el vocabulario en español que usa la interfaz y el resumen de lo que hay en Oracle."""
from __future__ import annotations

from django.http import HttpRequest
from sqlalchemy import func, select

from sothix.models import AstroObject, Candidate, Detection
from sothix.routers.candidatos import SURVEYS
from sothix.services import vocabulario as V
from sothix.utils.hilos import RouterEnHilos
from sothix_web.middleware import bd

router = RouterEnHilos()


@router.get("/vocabulario", tags=["panel"])
def vocabulario(request: HttpRequest):
    v = V.vocab()
    return dict(materias=v["materias"], nombre_objeto=v["nombre_objeto"], recortes=v["recortes"], clases=v["clases"],
                metricas=v["metricas"], glosario=v["glosario"], escalas=v["escalas"],
                modelos={k: V.modelo(k) for k in v["modelos"]})


@router.get("/resumen", tags=["panel"])
def resumen(request: HttpRequest):
    s = bd(request)
    return dict(
        objetos=s.scalar(select(func.count(AstroObject.id))) or 0,
        detecciones=s.scalar(select(func.count(Detection.id))) or 0,
        candidatos_pendientes=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "pendiente")) or 0,
        descartados=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "descartado")) or 0,
        revisados=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "revisado")) or 0,
        ultima_deteccion_mjd=s.scalar(select(func.max(AstroObject.last_mjd))), survey="ZTF y Rubin (vía ALeRCE)",
        por_survey={SURVEYS.get(k, str(k)): n for k, n in s.execute(
            select(AstroObject.survey_id, func.count(AstroObject.id)).group_by(AstroObject.survey_id)).all()})
