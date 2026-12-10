"""Rutas de los candidatos: la lista por prioridad, la ficha explicada, la revisión humana y regenerarlos.

También define lo que comparten otras rutas sobre un objeto (su survey, su curva de luz y la fila de la lista)."""
from __future__ import annotations

import datetime as dt

import numpy as np
from django.http import HttpRequest
from ninja import Query
from ninja.errors import HttpError
from sqlalchemy import select
from sqlalchemy.orm import Session

from sothix.models import (
    AppUser,
    AstroObject,
    Band,
    BrokerClassification,
    Candidate,
    ClassLabel,
    Detection,
    HumanReview,
    MLModel,
    Prediction,
)
from sothix.schemas.candidatos import Revision
from sothix.services import vocabulario as V
from sothix.services.ia.curvas import NOMBRES, caracteristicas
from sothix.services.pipeline import generar_candidatos
from sothix.utils.auth import SESION
from sothix.utils.hilos import RouterEnHilos
from sothix_web.middleware import bd

router = RouterEnHilos()
SURVEYS = {1: "ZTF", 2: "Rubin"}
_BANDAS: dict[int, str] = {}


def banda(s: Session, band_id: int) -> str:
    """Nombre del filtro (u, g, r, i, z, y); la tabla band dice a qué survey pertenece cada código."""
    if band_id not in _BANDAS:
        _BANDAS.update({b.id: b.name for b in s.scalars(select(Band))})
    return _BANDAS.get(band_id, "?")


def curva(s: Session, object_id: int):
    """Las mediciones de brillo del objeto en orden de tiempo: (mjd, magnitud, error, filtro)."""
    return s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                     .where(Detection.object_id == object_id).order_by(Detection.mjd)).all()


def descripcion_curva(dets) -> list[str] | None:
    """Frases sobre lo que se midió en la curva (con 8 mediciones o más)."""
    if len(dets) < 8:
        return None
    a = np.array([[float(x) if x is not None else np.nan for x in f] for f in dets])
    f = caracteristicas(a[:, 0], a[:, 1], a[:, 2], a[:, 3])
    return None if f is None else V.describir_curva(dict(zip(NOMBRES, f, strict=True)))


def fila_candidato(c: Candidate, o: AstroObject) -> dict:
    an = None if c.anomaly_score < 0 else c.anomaly_score
    cl = V.clase(c.reasoning.get("clase_broker"))
    return dict(id=c.id, oid=o.oid, survey=SURVEYS.get(o.survey_id, "?"), ra=o.ra_deg, dec=o.dec_deg,
                observaciones=o.n_det, prioridad=c.priority,
                prioridad_frase=V.frase_prioridad(c.priority), p_real=c.p_real, p_real_frase=V.frase_p_real(c.p_real),
                anomalia=an, anomalia_frase=V.frase_anomalia(an), banderas=c.reasoning.get("banderas", []),
                clase=cl, resumen=c.reasoning.get("resumen", ""), estado=c.status)


@router.get("/candidatos", tags=["candidatos"])
def candidatos(request: HttpRequest, estado: str = Query("pendiente", pattern="^(pendiente|revisado|descartado)$"),
               limite: int = Query(50, ge=1, le=400)):
    s = bd(request)
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status == estado).order_by(Candidate.priority.desc()).limit(limite)).all()
    return [fila_candidato(c, o) for c, o in filas]


@router.get("/candidatos/{int:cid}", tags=["candidatos"])
def detalle(request: HttpRequest, cid: int):
    s = bd(request)
    c = s.get(Candidate, cid)
    if c is None:
        raise HttpError(404, "Candidato no encontrado")
    o = s.get(AstroObject, c.object_id)
    dets = curva(s, o.id)
    modelos = []
    for m, p in s.execute(select(MLModel, Prediction).join(Prediction, Prediction.model_id == MLModel.id)
                          .where(Prediction.object_id == o.id)).all():
        info = V.modelo(m.name)
        modelos.append(dict(modelo=info["nombre"], codigo=m.name, materia=info["materia"],
                            salida=V.clase(p.label)["es"] if p.label not in (None, "real", "falso") else
                            ({"real": "Real", "falso": "Falso"}.get(p.label) if p.label else None),
                            puntaje=p.score))
    broker = [dict(clasificador=V.clasificador(b[0]), codigo=b[0], clase=V.clase(b[1])["es"], codigo_clase=b[1],
                   probabilidad=float(b[2]))
              for b in s.execute(select(BrokerClassification.classifier, ClassLabel.name, BrokerClassification.probability)
                                 .join(ClassLabel, ClassLabel.id == BrokerClassification.class_id)
                                 .where(BrokerClassification.object_id == o.id, BrokerClassification.ranking == 1)
                                 .order_by(BrokerClassification.classifier)).all()]
    principal = next((b for b in broker if b["codigo"] == "lc_classifier"), None) or \
        next((b for b in broker if b["codigo"] == "stamp_classifier"), None) or \
        next((b for b in broker if b["codigo"] == "stamp_classifier_rubin_beta_20260421"), None)
    revs = [dict(estado=r.status, comentario=r.note, por=u.display_name, cuando=r.created_at.isoformat())
            for r, u in s.execute(select(HumanReview, AppUser).join(AppUser, AppUser.id == HumanReview.user_id)
                                  .where(HumanReview.object_id == o.id).order_by(HumanReview.created_at.desc())).all()]
    return dict(fila_candidato(c, o), nombre_explicado=V.vocab()["nombre_objeto"],
                anio_deteccion=f"20{o.oid[3:5]}" if o.oid.startswith("ZTF") else
                str((dt.date(1858, 11, 17) + dt.timedelta(days=o.first_mjd)).year),  # MJD 0 = 17-nov-1858
                nota_survey=V.vocab()["surveys"].get(SURVEYS.get(o.survey_id, ""), ""),
                razonamiento=dict(frases=c.reasoning.get("frases", []), traza=c.reasoning.get("traza", []),
                                  posterior=c.reasoning.get("posterior"), difusa=c.reasoning.get("difusa", {}),
                                  familia=c.reasoning.get("familia")),
                curva=[dict(mjd=d[0], mag=d[1], err=d[2], banda=banda(s, d[3])) for d in dets],
                curva_descripcion=descripcion_curva(dets), modelos=modelos, broker=broker,
                broker_resumen=(f"{principal['clasificador']}: «{principal['clase']}» con "
                                f"{principal['probabilidad'] * 100:.0f} % de probabilidad.") if principal else None,
                recortes=V.vocab()["recortes"], revisiones=revs,
                aviso="Candidato para revisión humana; no es un descubrimiento.")


@router.post("/candidatos/{int:cid}/revision", tags=["candidatos"], auth=SESION)
def revisar(request: HttpRequest, cid: int, r: Revision):
    s, u = bd(request), request.auth
    c = s.get(Candidate, cid)
    if c is None:
        raise HttpError(404, "Candidato no encontrado")
    s.add(HumanReview(object_id=c.object_id, user_id=u.id, status=r.estado, note=r.comentario))
    c.status = r.estado
    return {"id": cid, "estado": r.estado, "por": u.display_name}


@router.post("/candidatos/regenerar", tags=["candidatos"], auth=SESION)
def regenerar(request: HttpRequest):
    return generar_candidatos(bd(request))
