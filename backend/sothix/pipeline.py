"""Une modelos y agente: genera candidatos priorizados y el plan de observación de la noche."""
from __future__ import annotations

import datetime as dt

import joblib
import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from sothix.agente.motor import cargar_base, evaluar
from sothix.agente.planificador import Cand, planear
from sothix.config import get_settings
from sothix.curvas import caracteristicas
from sothix.models import (
    AstroObject,
    BrokerClassification,
    Candidate,
    ClassLabel,
    Detection,
    HumanReview,
    MLModel,
    ObservationPlan,
    Observatory,
    PlanItem,
    Prediction,
)


def mjd_ahora() -> float:
    return dt.datetime.now(dt.UTC).timestamp() / 86400 + 40587


def _modelo_id(s: Session, nombre: str) -> int | None:
    return s.scalar(select(MLModel.id).where(MLModel.name == nombre))


def modelo_principal(s: Session, tarea: str) -> MLModel | None:
    """El modelo que se eligió con validación para una tarea (vision, curvas, anomalias)."""
    for m in s.scalars(select(MLModel).where(MLModel.task == tarea)):
        if (m.params or {}).get("principal"):
            return m
    return None


def contexto_agente(s: Session) -> dict:
    """Lo que necesita el agente para evaluar objetos: base de conocimiento, modelos y artefactos."""
    base = cargar_base()
    vis = modelo_principal(s, "vision")
    if vis is None:
        raise RuntimeError("Faltan los modelos: ejecuta make entrenar")
    base["bayes"]["prevalencia_entrenamiento_real"] = float(vis.params.get("prevalencia_real", 0.6))
    return dict(base=base, vis_id=vis.id, art=joblib.load(get_settings().models_path / "curvas_rf_iso.joblib"),
                ahora=mjd_ahora())


def anomalia_de(dets, art) -> float | None:
    if len(dets) < 8:
        return None
    a = np.array([[float(x) if x is not None else np.nan for x in f] for f in dets])
    f = caracteristicas(a[:, 0], a[:, 1], a[:, 2], a[:, 3])
    if f is None:
        return None
    x = np.where(np.isfinite(f), f, art["med"])[None]
    raw = -art["iso"].score_samples(art["sc"].transform(x))[0]
    return float(np.clip((raw - art["anom_min"]) / (art["anom_max"] - art["anom_min"] + 1e-9), 0, 1))


def evaluar_objeto(s: Session, o: AstroObject, cx: dict) -> Candidate | None:
    """El agente evalúa un objeto que ya tiene predicción de visión y crea su candidato."""
    pv = s.scalar(select(Prediction.score).where(Prediction.object_id == o.id, Prediction.model_id == cx["vis_id"]))
    if pv is None:
        return None
    dets = s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                     .where(Detection.object_id == o.id).order_by(Detection.mjd)).all()
    anom = anomalia_de(dets, cx["art"])
    clase = s.scalar(select(ClassLabel.name).join(
        BrokerClassification, BrokerClassification.class_id == ClassLabel.id).where(
        BrokerClassification.object_id == o.id, BrokerClassification.ranking == 1).order_by(
        BrokerClassification.probability.desc()).limit(1))
    mags = [d[1] for d in dets if d[1] is not None]
    ev = evaluar(dict(object_id=o.id, oid=o.oid, p_real=float(pv), anomalia=anom, clase=clase,
                      mag=float(np.median(mags[-3:])) if mags else None,
                      dias_desde_ultima=max(0.0, cx["ahora"] - o.last_mjd), n_det=o.n_det), cx["base"])
    c = Candidate(object_id=o.id, priority=ev.utilidad, anomaly_score=anom if anom is not None else -1.0,
                  p_real=float(pv), status="descartado" if ev.descartado else "pendiente",
                  reasoning=dict(posterior=ev.posterior, banderas=ev.banderas, traza=ev.traza, difusa=ev.difusa,
                                 clase_broker=clase, frases=ev.frases, resumen=ev.resumen, familia=ev.familia))
    s.add(c)
    r = s.scalar(select(HumanReview).where(HumanReview.object_id == o.id)
                 .order_by(HumanReview.created_at.desc(), HumanReview.id.desc()).limit(1))
    if r is not None:  # la última decisión humana manda sobre la del agente
        c.status = r.status
    return c


def generar_candidatos(s: Session, ventana_dias: float = 30.0) -> dict:
    cx = contexto_agente(s)
    s.execute(delete(PlanItem))
    s.execute(delete(ObservationPlan))
    s.execute(delete(Candidate))
    n = {"evaluados": 0, "descartados": 0, "candidatos": 0}
    for o in s.scalars(select(AstroObject).where(AstroObject.last_mjd >= cx["ahora"] - ventana_dias)).all():
        c = evaluar_objeto(s, o, cx)
        if c is None:
            continue
        n["evaluados"] += 1
        n["descartados" if c.status == "descartado" else "candidatos"] += 1
    s.flush()
    return n


def crear_plan(s: Session, observatory_id: int, fecha: dt.date | None = None) -> dict:
    base = cargar_base()["observacion"]
    obs = s.get(Observatory, observatory_id)
    fecha = fecha or dt.datetime.now(dt.UTC).date()
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status == "pendiente")).all()
    cands = [Cand(c.id, o.oid, o.ra_deg, o.dec_deg, c.priority) for c, o in filas]
    r = planear(obs.lat_deg, obs.lon_deg, obs.elevation_m, fecha, cands, base)
    s.execute(delete(PlanItem).where(PlanItem.plan_id.in_(
        select(ObservationPlan.id).where(ObservationPlan.observatory_id == obs.id,
                                         ObservationPlan.night == fecha))))
    s.execute(delete(ObservationPlan).where(ObservationPlan.observatory_id == obs.id,
                                            ObservationPlan.night == fecha))
    plan = ObservationPlan(observatory_id=obs.id, night=fecha,
                           params={k: r[k] for k in ("ranuras", "voraz", "optimo", "nodos", "exacto", "visibles",
                                                     "considerados", "inicio_noche", "fin_noche") if k in r} | base)
    s.add(plan)
    s.flush()
    for it in r["items"]:
        s.add(PlanItem(plan_id=plan.id, candidate_id=it["candidate_id"], start_utc=it["inicio_utc"],
                       end_utc=it["fin_utc"], altitude_deg=it["altitud_deg"],
                       moon_sep_deg=it["sep_luna_deg"]))
    return dict(plan_id=plan.id, **{k: v for k, v in r.items() if k != "items"}, n_items=len(r["items"]))
