"""Une modelos y agente: genera candidatos priorizados y el plan de observación de la noche."""
from __future__ import annotations

import datetime as dt

import joblib
import numpy as np
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from sothix.core.config import get_settings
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
from sothix.services.ia.agente.motor import cargar_base, evaluar
from sothix.services.ia.agente.planificador import Cand, planear
from sothix.services.ia.curvas import caracteristicas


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
    """Lo que necesita el agente para evaluar objetos: base de conocimiento, modelos y artefactos.
    Cada survey usa su propio modelo de visión y la prevalencia con la que se entrenó (Bayes)."""
    base = cargar_base()
    vis = modelo_principal(s, "vision")
    if vis is None:
        raise RuntimeError("Faltan los modelos: ejecuta make entrenar")
    base["bayes"]["prevalencia_entrenamiento_real"] = float(vis.params.get("prevalencia_real", 0.6))
    bases, vis_ids = {1: base}, {1: vis.id}
    vr = modelo_principal(s, "vision_rubin")
    if vr is not None:
        br = cargar_base()
        br["bayes"]["prevalencia_entrenamiento_real"] = float(vr.params.get("prevalencia_real", 0.6))
        bases[2], vis_ids[2] = br, vr.id
    return dict(base=base, vis_id=vis.id, bases=bases, vis_ids=vis_ids,
                art=joblib.load(get_settings().models_path / "curvas_rf_iso.joblib"), ahora=mjd_ahora())


def clase_broker_principal(s: Session, object_id: int, survey_id: int) -> str | None:
    """Clase del broker que lee el agente. En Rubin, la del clasificador de recortes más reciente
    (el de supernovas fuera del núcleo responde otra pregunta y no se mezcla)."""
    q = select(ClassLabel.name).join(BrokerClassification, BrokerClassification.class_id == ClassLabel.id).where(
        BrokerClassification.object_id == object_id, BrokerClassification.ranking == 1)
    if survey_id == 2:
        for clf in ("stamp_classifier_rubin_beta_20260421", "stamp_classifier_rubin_beta"):
            c = s.scalar(q.where(BrokerClassification.classifier == clf))
            if c is not None:
                return c
        return None
    return s.scalar(q.order_by(BrokerClassification.probability.desc()).limit(1))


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
    vis_ids = cx.get("vis_ids", {1: cx["vis_id"]})
    if o.survey_id not in vis_ids:
        return None
    pv = s.scalar(select(Prediction.score).where(Prediction.object_id == o.id,
                                                 Prediction.model_id == vis_ids[o.survey_id]))
    if pv is None:
        return None
    dets = s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                     .where(Detection.object_id == o.id).order_by(Detection.mjd)).all()
    # El detector de rarezas se entrenó con curvas de ZTF: en Rubin no se aplica hasta validarlo.
    anom = anomalia_de(dets, cx["art"]) if o.survey_id == 1 else None
    clase = clase_broker_principal(s, o.id, o.survey_id)
    mags = [d[1] for d in dets if d[1] is not None]
    base = cx.get("bases", {}).get(o.survey_id, cx["base"])
    ev = evaluar(dict(object_id=o.id, oid=o.oid, survey=o.survey_id, p_real=float(pv), anomalia=anom, clase=clase,
                      mag=float(np.median(mags[-3:])) if mags else None,
                      dias_desde_ultima=max(0.0, cx["ahora"] - o.last_mjd), n_det=o.n_det), base)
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
