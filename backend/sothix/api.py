"""API REST de SothiX (FastAPI). Documentación interactiva en /api/docs."""
from __future__ import annotations

import datetime as dt
import io

import numpy as np
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from PIL import Image
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sothix.config import RAIZ
from sothix.datos import KINDS, leer_fits, normalizar
from sothix.db import get_session
from sothix.models import (
    AstroObject,
    BrokerClassification,
    Candidate,
    ClassLabel,
    Detection,
    MLModel,
    ObservationPlan,
    Observatory,
    PlanItem,
    Prediction,
    Stamp,
)
from sothix.pipeline import crear_plan, generar_candidatos

app = FastAPI(title="SothiX API", version="1.0.0",
              description="Filtrado, clasificación y priorización de alertas astronómicas (ZTF vía ALeRCE). "
                          "Los candidatos son para revisión humana: el sistema no reporta a catálogos oficiales.",
              docs_url="/api/docs", redoc_url="/api/redoc", openapi_url="/api/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["*"])
RES = RAIZ / "modelos" / "resultados"


class Resumen(BaseModel):
    objetos: int
    detecciones: int
    candidatos_pendientes: int
    descartados: int
    ultima_deteccion_mjd: float | None
    survey: str = "ZTF (vía ALeRCE)"


@app.get("/api/v1/resumen", response_model=Resumen, tags=["panel"])
def resumen(s: Session = Depends(get_session)):
    return Resumen(
        objetos=s.scalar(select(func.count(AstroObject.id))) or 0,
        detecciones=s.scalar(select(func.count(Detection.id))) or 0,
        candidatos_pendientes=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "pendiente")) or 0,
        descartados=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "descartado")) or 0,
        ultima_deteccion_mjd=s.scalar(select(func.max(AstroObject.last_mjd))))


@app.get("/api/v1/candidatos", tags=["candidatos"])
def candidatos(estado: str = Query("pendiente", pattern="^(pendiente|revisado|descartado)$"),
               limite: int = Query(50, ge=1, le=200), s: Session = Depends(get_session)):
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status == estado).order_by(Candidate.priority.desc()).limit(limite)).all()
    return [dict(id=c.id, oid=o.oid, ra=o.ra_deg, dec=o.dec_deg, n_det=o.n_det, prioridad=c.priority,
                 p_real=c.p_real, anomalia=None if c.anomaly_score < 0 else c.anomaly_score,
                 banderas=c.reasoning.get("banderas", []), clase_broker=c.reasoning.get("clase_broker"),
                 estado=c.status) for c, o in filas]


@app.get("/api/v1/candidatos/{cid}", tags=["candidatos"])
def detalle(cid: int, s: Session = Depends(get_session)):
    c = s.get(Candidate, cid)
    if c is None:
        raise HTTPException(404, "Candidato no encontrado")
    o = s.get(AstroObject, c.object_id)
    dets = s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                     .where(Detection.object_id == o.id).order_by(Detection.mjd)).all()
    pred = s.execute(select(MLModel.name, Prediction.label, Prediction.score)
                     .join(MLModel, MLModel.id == Prediction.model_id)
                     .where(Prediction.object_id == o.id)).all()
    broker = s.execute(select(BrokerClassification.classifier, ClassLabel.name, BrokerClassification.probability)
                       .join(ClassLabel, ClassLabel.id == BrokerClassification.class_id)
                       .where(BrokerClassification.object_id == o.id, BrokerClassification.ranking == 1)).all()
    return dict(id=c.id, oid=o.oid, ra=o.ra_deg, dec=o.dec_deg, n_det=o.n_det, prioridad=c.priority,
                p_real=c.p_real, anomalia=None if c.anomaly_score < 0 else c.anomaly_score,
                estado=c.status, razonamiento=c.reasoning,
                curva=[dict(mjd=d[0], mag=d[1], err=d[2], banda={1: "g", 2: "r", 3: "i"}.get(d[3], "?"))
                       for d in dets],
                modelos=[dict(modelo=p[0], etiqueta=p[1], puntaje=p[2]) for p in pred],
                broker=[dict(clasificador=b[0], clase=b[1], probabilidad=b[2]) for b in broker],
                aviso="Candidato para revisión humana; no es un descubrimiento.")


@app.get("/api/v1/objetos/{oid}/recorte/{tipo}.png", tags=["candidatos"])
def recorte(oid: str, tipo: str, s: Session = Depends(get_session)):
    if tipo not in KINDS:
        raise HTTPException(404, "Tipo de recorte inválido")
    blob = s.scalar(select(Stamp.fits_gz).join(Detection, Detection.id == Stamp.detection_id)
                    .join(AstroObject, AstroObject.id == Detection.object_id)
                    .where(AstroObject.oid == oid, Stamp.kind == tipo))
    if blob is None:
        raise HTTPException(404, "Sin recorte")
    a = (normalizar(leer_fits(blob)) + 1) / 2
    img = Image.fromarray((np.clip(a, 0, 1) * 255).astype("uint8")).resize((252, 252), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Response(buf.getvalue(), media_type="image/png", headers={"Cache-Control": "max-age=3600"})


@app.get("/api/v1/observatorios", tags=["plan"])
def observatorios(s: Session = Depends(get_session)):
    return [dict(id=o.id, nombre=o.name, lat=o.lat_deg, lon=o.lon_deg, elevacion_m=o.elevation_m,
                 fuente=o.source_url) for o in s.scalars(select(Observatory))]


@app.get("/api/v1/plan/{observatorio_id}", tags=["plan"])
def plan(observatorio_id: int, regenerar: bool = False, s: Session = Depends(get_session)):
    hoy = dt.datetime.now(dt.UTC).date()
    p = s.scalar(select(ObservationPlan).where(ObservationPlan.observatory_id == observatorio_id,
                                               ObservationPlan.night == hoy))
    if p is None or regenerar:
        if s.get(Observatory, observatorio_id) is None:
            raise HTTPException(404, "Observatorio no encontrado")
        crear_plan(s, observatorio_id, hoy)
        s.flush()
        p = s.scalar(select(ObservationPlan).where(ObservationPlan.observatory_id == observatorio_id,
                                                   ObservationPlan.night == hoy))
    items = s.execute(select(PlanItem, Candidate, AstroObject)
                      .join(Candidate, Candidate.id == PlanItem.candidate_id)
                      .join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(PlanItem.plan_id == p.id).order_by(PlanItem.start_utc)).all()
    return dict(noche=str(p.night), parametros=p.params,
                items=[dict(candidato_id=c.id, oid=o.oid, inicio_utc=i.start_utc.isoformat(),
                            fin_utc=i.end_utc.isoformat(), altitud_deg=i.altitude_deg,
                            sep_luna_deg=i.moon_sep_deg, prioridad=c.priority) for i, c, o in items])


@app.get("/api/v1/modelos", tags=["modelos"])
def modelos(s: Session = Depends(get_session)):
    return [dict(id=m.id, nombre=m.name, tarea=m.task, linea_base=m.is_baseline, metricas=m.metrics,
                 entrenado=m.trained_at.isoformat()) for m in s.scalars(select(MLModel).order_by(MLModel.id))]


@app.get("/api/v1/figuras/{nombre}.png", tags=["modelos"])
def figura(nombre: str):
    f = RES / f"{nombre}.png"
    if not f.exists() or "/" in nombre:
        raise HTTPException(404, "Figura no disponible")
    return Response(f.read_bytes(), media_type="image/png")


@app.post("/api/v1/candidatos/regenerar", tags=["candidatos"])
def regenerar(s: Session = Depends(get_session)):
    return generar_candidatos(s)


@app.get("/api/v1/salud", tags=["panel"])
def salud(s: Session = Depends(get_session)):
    s.scalar(select(func.count(Observatory.id)))  # prueba la conexión a Oracle
    return {"estado": "ok"}
