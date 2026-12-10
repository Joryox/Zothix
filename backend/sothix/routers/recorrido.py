"""Rutas de «Cómo piensa SothiX»: los siete pasos que sigue una alerta real, cada uno con su materia."""
from __future__ import annotations

from django.http import HttpRequest
from ninja.errors import HttpError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sothix.models import AstroObject, Candidate, ObservationPlan, Observatory, PlanItem, Prediction
from sothix.routers.candidatos import SURVEYS, banda, curva, descripcion_curva
from sothix.services import vocabulario as V
from sothix.services.ia.datos import KINDS
from sothix.services.pipeline import modelo_principal
from sothix.utils.hilos import RouterEnHilos
from sothix.utils.json import hora_local
from sothix_web.middleware import bd

router = RouterEnHilos()


def _prediccion(s: Session, object_id: int, tarea: str):
    m = modelo_principal(s, tarea)
    if m is None:
        return None, None
    p = s.scalar(select(Prediction).where(Prediction.object_id == object_id, Prediction.model_id == m.id))
    return m, p


@router.get("/recorrido", tags=["cómo funciona"])
def recorrido_principal(request: HttpRequest):
    """Los siete pasos que sigue la alerta más prioritaria dentro de SothiX, con su materia."""
    return recorrido(None, bd(request))


@router.get("/recorrido/{cid}", tags=["cómo funciona"])
def recorrido_de(request: HttpRequest, cid: int):
    """Los siete pasos que sigue una alerta real dentro de SothiX, con su materia."""
    return recorrido(cid, bd(request))


def recorrido(cid: int | None, s: Session) -> dict:
    """Arma el recorrido de siete pasos (también lo usa docgen para el PDF)."""
    if cid is None:
        cid = s.scalar(select(Candidate.id).where(Candidate.status == "pendiente").order_by(Candidate.priority.desc()))
    c = s.get(Candidate, cid) if cid else None
    if c is None:
        raise HttpError(404, "Candidato no encontrado")
    o = s.get(AstroObject, c.object_id)
    dets = curva(s, o.id)
    mc, pc = _prediccion(s, o.id, "curvas")
    an = None if c.anomaly_score < 0 else c.anomaly_score
    rz = c.reasoning
    reglas = [t for t in rz.get("traza", []) if t.startswith("R")]
    posicion = (s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "pendiente",
                                                                 Candidate.priority > c.priority)) or 0) + 1
    total = s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "pendiente")) or 0
    item = s.execute(select(PlanItem, ObservationPlan, Observatory)
                     .join(ObservationPlan, ObservationPlan.id == PlanItem.plan_id)
                     .join(Observatory, Observatory.id == ObservationPlan.observatory_id)
                     .where(PlanItem.candidate_id == c.id).order_by(Observatory.id)).first()
    rubin = o.survey_id == 2
    desc = descripcion_curva(dets)
    if rubin:
        pc = None
    pasos = [
        dict(n=1, materia="VCML", titulo="La foto del telescopio",
             texto=("El Observatorio Rubin (Chile) fotografió esta zona y la comparó con una plantilla; lo que cambió "
                    "generó la alerta pública. Cada recorte mide 6″ de lado, diez veces menos que en ZTF." if rubin else
                    "ZTF fotografió esta zona del cielo y la comparó con una foto anterior. Lo que cambió generó la alerta."),
             datos=dict(oid=o.oid, survey=SURVEYS.get(o.survey_id),
                        recortes=[dict(tipo=k, **V.vocab()["recortes"][k]) for k in KINDS])),
        dict(n=2, materia="VCML", titulo="La red neuronal decide si es real",
             texto=(f"{'El modelo reentrenado con Rubin' if rubin else 'La red neuronal'} mira las tres imágenes: "
                    f"{V.frase_p_real(c.p_real).lower()} ({c.p_real * 100:.0f} %). "
                    "El mapa de calor (Grad-CAM) muestra dónde se fijó."),
             datos=dict(p_real=c.p_real, gradcam=f"/api/v1/objetos/{o.oid}/gradcam.png")),
        dict(n=3, materia="VCML", titulo="El clasificador lee la curva de luz",
             texto=(f"Tiene {len(dets)} mediciones de Rubin. El clasificador de curvas se entrenó con ZTF y todavía no se "
                    "aplica a Rubin: primero hay que validarlo con etiquetas de Rubin." if rubin else
                    f"Con {len(dets)} mediciones de brillo, el clasificador de curvas sugiere «{V.clase(pc.label)['es']}» "
                    f"({pc.score * 100:.0f} %)." if pc else
                    f"Tiene {len(dets)} mediciones; el clasificador necesita al menos 20 para opinar."),
             datos=dict(descripcion=desc or [], modelo=V.modelo(mc.name)["nombre"] if mc and not rubin else None,
                        curva=[dict(mjd=d[0], mag=d[1], banda=banda(s, d[3])) for d in dets][-400:])),
        dict(n=4, materia="VCML", titulo="El detector mide qué tan raro es",
             texto=("El detector de rarezas se entrenó con curvas de ZTF; en Rubin no se usa hasta validarlo." if rubin else
                    "No hay mediciones suficientes para medir su rareza." if an is None else
                    f"Comparada con cientos de curvas, la suya es {V.frase_anomalia(an).lower()} ({an:.2f} de 1)."),
             datos=dict(anomalia=an)),
        dict(n=5, materia="IA", titulo="El agente aplica su conocimiento",
             texto="El agente usa reglas («si… entonces…»), el teorema de Bayes para combinar la evidencia y lógica "
                   "difusa para juzgar brillo, recencia y número de observaciones.",
             datos=dict(frases=rz.get("frases", []), reglas=reglas, posterior=rz.get("posterior"),
                        difusa=rz.get("difusa", {}), familia=rz.get("familia"))),
        dict(n=6, materia="IA", titulo="La prioridad",
             texto=(f"Resultado: prioridad {V.frase_prioridad(c.priority).lower()} ({c.priority:.2f} de 1). "
                    f"Ocupa el lugar {posicion} de {total} candidatos pendientes.") if c.status != "descartado"
             else "Resultado: el agente lo descartó y no entra al plan.",
             datos=dict(prioridad=c.priority, posicion=posicion, total=total)),
        dict(n=7, materia="IA", titulo="El horario en el plan de la noche",
             texto=(f"Entra al plan de {item[2].name}: de {hora_local(item[0].start_utc, item[2].timezone)} a "
                    f"{hora_local(item[0].end_utc, item[2].timezone)} (hora local), a {item[0].altitude_deg:.0f}° de altura "
                    f"y {item[0].moon_sep_deg:.0f}° de la Luna.") if item else
             "No entra al plan de esta noche: no está entre los más prioritarios que se pueden ver desde México.",
             datos=dict(en_plan=bool(item))),
    ]
    return dict(candidato_id=c.id, oid=o.oid, clase=V.clase(rz.get("clase_broker")), pasos=pasos)
