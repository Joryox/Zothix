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


def generar_candidatos(s: Session, ventana_dias: float = 30.0) -> dict:
    base = cargar_base()
    ahora = mjd_ahora()
    vis = modelo_principal(s, "vision")
    vis_id = vis.id if vis else None
    if vis_id is None:
        raise RuntimeError("Faltan los modelos: ejecuta make entrenar")
    art = joblib.load(get_settings().models_path / "curvas_rf_iso.joblib")
    if vis is not None:
        base["bayes"]["prevalencia_entrenamiento_real"] = float(vis.params.get("prevalencia_real", 0.6))
    s.execute(delete(PlanItem))
    s.execute(delete(ObservationPlan))
    s.execute(delete(Candidate))
    objs = s.scalars(select(AstroObject).where(AstroObject.last_mjd >= ahora - ventana_dias)).all()
    n = {"evaluados": 0, "descartados": 0, "candidatos": 0}
    for o in objs:
        pv = s.scalar(select(Prediction.score).where(Prediction.object_id == o.id,
                                                      Prediction.model_id == vis_id))
        if pv is None:
            continue
        dets = s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                         .where(Detection.object_id == o.id).order_by(Detection.mjd)).all()
        anom = None
        if len(dets) >= 8:
            a = np.array([[float(x) if x is not None else np.nan for x in f] for f in dets])
            f = caracteristicas(a[:, 0], a[:, 1], a[:, 2], a[:, 3])
            if f is not None:
                x = np.where(np.isfinite(f), f, art["med"])[None]
                raw = -art["iso"].score_samples(art["sc"].transform(x))[0]
                anom = float(np.clip((raw - art["anom_min"]) / (art["anom_max"] - art["anom_min"] + 1e-9), 0, 1))
        clase = s.scalar(select(ClassLabel.name).join(
            BrokerClassification, BrokerClassification.class_id == ClassLabel.id).where(
            BrokerClassification.object_id == o.id, BrokerClassification.ranking == 1).order_by(
            BrokerClassification.probability.desc()).limit(1))
        mags = [d[1] for d in dets if d[1] is not None]
        ev = evaluar(dict(object_id=o.id, oid=o.oid, p_real=float(pv), anomalia=anom, clase=clase,
                          mag=float(np.median(mags[-3:])) if mags else None,
                          dias_desde_ultima=max(0.0, ahora - o.last_mjd), n_det=o.n_det), base)
        n["evaluados"] += 1
        s.add(Candidate(object_id=o.id, priority=ev.utilidad, anomaly_score=anom if anom is not None else -1.0,
                        p_real=float(pv), status="descartado" if ev.descartado else "pendiente",
                        reasoning=dict(posterior=ev.posterior, banderas=ev.banderas, traza=ev.traza,
                                       difusa=ev.difusa, clase_broker=clase, frases=ev.frases,
                                       resumen=ev.resumen, familia=ev.familia)))
        n["descartados" if ev.descartado else "candidatos"] += 1
    s.flush()
    # La última decisión humana sobre cada objeto manda sobre la del agente.
    for c in s.scalars(select(Candidate)):
        r = s.scalar(select(HumanReview).where(HumanReview.object_id == c.object_id)
                     .order_by(HumanReview.created_at.desc(), HumanReview.id.desc()).limit(1))
        if r is not None:
            c.status = r.status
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
