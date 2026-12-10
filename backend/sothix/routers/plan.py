"""Rutas del plan de la noche: los observatorios de México y el horario de observación que arma el agente."""
from __future__ import annotations

import datetime as dt

from django.http import HttpRequest
from ninja.errors import HttpError
from sqlalchemy import select

from sothix.models import AstroObject, Candidate, ObservationPlan, Observatory, PlanItem
from sothix.services import vocabulario as V
from sothix.services.pipeline import crear_plan
from sothix.utils.hilos import RouterEnHilos
from sothix.utils.json import hora_local, iso
from sothix_web.middleware import bd

router = RouterEnHilos()


@router.get("/observatorios", tags=["plan"])
def observatorios(request: HttpRequest):
    s = bd(request)
    return [dict(id=o.id, nombre=o.name, lat=o.lat_deg, lon=o.lon_deg, elevacion_m=o.elevation_m,
                 zona=o.timezone, fuente=o.source_url) for o in s.scalars(select(Observatory))]


@router.get("/plan/{observatorio_id}", tags=["plan"])
def plan(request: HttpRequest, observatorio_id: int, regenerar: bool = False):
    s = bd(request)
    obs = s.get(Observatory, observatorio_id)
    if obs is None:
        raise HttpError(404, "Observatorio no encontrado")
    hoy = dt.datetime.now(dt.UTC).date()
    p = s.scalar(select(ObservationPlan).where(ObservationPlan.observatory_id == observatorio_id,
                                               ObservationPlan.night == hoy))
    if p is None or regenerar:
        crear_plan(s, observatorio_id, hoy)
        s.flush()
        p = s.scalar(select(ObservationPlan).where(ObservationPlan.observatory_id == observatorio_id,
                                                   ObservationPlan.night == hoy))
    items = s.execute(select(PlanItem, Candidate, AstroObject)
                      .join(Candidate, Candidate.id == PlanItem.candidate_id)
                      .join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(PlanItem.plan_id == p.id).order_by(PlanItem.start_utc)).all()
    pr = p.params
    iguales = abs(pr.get("optimo", 0) - pr.get("voraz", 0)) < 1e-9
    explicacion = (
        f"Esta noche hay {pr.get('ranuras', 0)} espacios de {pr.get('ranura_min', 20)} minutos con el cielo oscuro. "
        f"De los {pr.get('considerados', 0)} candidatos más prioritarios, {pr.get('visibles', 0)} se pueden ver "
        f"a más de {pr.get('altitud_min_deg', 30)}° de altura y lejos de la Luna. "
        + ("Se probó una estrategia rápida (llenar los espacios en orden de prioridad) y una búsqueda exhaustiva; "
           "esta noche coinciden porque sobra tiempo para todos los visibles, y la búsqueda lo comprobó."
           if iguales else
           "La búsqueda exhaustiva encontró un acomodo mejor que la estrategia rápida."))
    return dict(noche=str(p.night), observatorio=obs.name, zona=obs.timezone, parametros=pr, explicacion=explicacion,
                inicio_noche=pr.get("inicio_noche"), fin_noche=pr.get("fin_noche"),
                items=[dict(candidato_id=c.id, oid=o.oid, inicio_utc=iso(i.start_utc),
                            fin_utc=iso(i.end_utc), inicio_local=hora_local(i.start_utc, obs.timezone),
                            fin_local=hora_local(i.end_utc, obs.timezone), altitud_deg=i.altitude_deg,
                            sep_luna_deg=i.moon_sep_deg, prioridad=c.priority,
                            clase=V.clase(c.reasoning.get("clase_broker"))["es"]) for i, c, o in items])
