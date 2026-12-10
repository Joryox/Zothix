"""Respuestas del agente conversacional: solo con lo que hay en la base y en los modelos, citando la fuente."""
from __future__ import annotations

import datetime as dt
import json
import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sothix.core.config import RAIZ
from sothix.models import (
    AstroObject,
    Candidate,
    ChatTurn,
    Detection,
    ObservationPlan,
    Observatory,
    PlanItem,
    Stamp,
)
from sothix.services import vocabulario as V
from sothix.services.ia.agente.conversacion import evaluar, interpretar, normalizar

SUGERENCIAS = ["¿Qué miro esta noche desde Cananea?", "Enséñame los más urgentes", "¿Por qué es raro el primero de la lista?",
               "Explícame qué es una supernova", "¿Dónde está la inteligencia artificial?", "¿Qué tan buena es la red neuronal?"]


def _fila(c: Candidate, o: AstroObject) -> dict:
    return dict(id=c.id, oid=o.oid, clase=V.clase(c.reasoning.get("clase_broker"))["es"], prioridad=round(c.priority, 2),
                frase=V.frase_prioridad(c.priority))


def _plan(s: Session, obs_id: int | None) -> tuple[str, list, list]:
    from sothix.services.pipeline import crear_plan
    if obs_id is None:
        return ("¿Desde qué observatorio? Puedo responder para San Pedro Mártir o Cananea.", [], [])
    o = s.get(Observatory, obs_id)
    hoy = dt.datetime.now(dt.UTC).date()
    p = s.scalar(select(ObservationPlan).where(ObservationPlan.observatory_id == obs_id, ObservationPlan.night == hoy))
    if p is None:
        crear_plan(s, obs_id, hoy)
        s.flush()
        p = s.scalar(select(ObservationPlan).where(ObservationPlan.observatory_id == obs_id, ObservationPlan.night == hoy))
    filas = s.execute(select(PlanItem, Candidate, AstroObject).join(Candidate, Candidate.id == PlanItem.candidate_id)
                      .join(AstroObject, AstroObject.id == Candidate.object_id).where(PlanItem.plan_id == p.id)
                      .order_by(PlanItem.start_utc)).all()
    from zoneinfo import ZoneInfo
    hora = lambda t: (t if t.tzinfo else t.replace(tzinfo=dt.UTC)).astimezone(ZoneInfo(o.timezone)).strftime("%H:%M")  # noqa: E731
    items = [dict(_fila(c, ob), hora=f"{hora(i.start_utc)}–{hora(i.end_utc)}", altura=round(i.altitude_deg)) for i, c, ob in filas]
    if not items:
        return (f"Esta noche ningún candidato cumple las restricciones desde {o.name}.", [], [dict(tipo="Planificador", detalle="tablas observation_plan y plan_item")])
    txt = (f"Esta noche desde {o.name} hay {len(items)} observaciones programadas (hora local). Las primeras: " +
           "; ".join(f"{x['hora']} {x['oid']} ({x['clase']}, a {x['altura']}°)" for x in items[:4]) + ".")
    return txt, items, [dict(tipo="Planificador (búsqueda con restricciones)", detalle=f"plan {p.id} en observation_plan y plan_item"),
                        dict(tipo="Observatorio", detalle=f"{o.name}: coordenadas de {o.source_url}")]


def _por_que(s: Session, oid: str | None) -> tuple[str, list, list]:
    if not oid:
        c, o = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                         .where(Candidate.status == "pendiente").order_by(Candidate.priority.desc()).limit(1)).first()
    else:
        r = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(AstroObject.oid == oid)).first()
        if r is None:
            return (f"No lo sé: {oid} no está en mi base de datos.", [], [dict(tipo="Base de datos", detalle="sin filas en astro_object")])
        c, o = r
    frases = c.reasoning.get("frases") or []
    txt = f"{o.oid} ({V.clase(c.reasoning.get('clase_broker'))['es']}): " + " ".join(frases[:5])
    return txt, [_fila(c, o)], [dict(tipo="Agente de prioridad", detalle=f"candidate.reasoning del candidato {c.id} (reglas, Bayes y lógica difusa)"),
                                dict(tipo="Modelos", detalle="predicciones en la tabla prediction")]


def _explicar(texto: str) -> tuple[str, list, list]:
    n = normalizar(texto)
    sinonimos = {"cuasar": "QSO", "quasar": "QSO", "agn": "AGN", "nucleo galactico": "AGN", "supernova": "SN", "rr lyrae": "RRL",
                 "cefeida": "CEP", "asteroide": "asteroid", "blazar": "Blazar", "estrella variable": "VS", "binaria": "E",
                 "falso": "bogus", "satelite": "satellite", "estrella joven": "YSO"}
    for g in V.vocab()["glosario"]:  # primero el glosario (definiciones generales)
        if normalizar(g["t"]).split(" (")[0] in n:
            return (f"{g['t']}: {g['d']}", [], [dict(tipo="Glosario de SothiX", detalle=g["t"])])
    for k, cod in sinonimos.items():
        if k in n:
            c = V.clase(cod)
            return (f"{c['es']}: {c['que_es']}", [], [dict(tipo="Vocabulario de SothiX", detalle=f"clase {cod}")])
    return ("No lo sé: ese concepto no está en mi glosario ni en mis tipos de objetos.", [], [])


def responder(s: Session, pregunta: str, conversacion: str | None) -> dict:
    conversacion = conversacion or str(uuid.uuid4())
    previo = s.scalar(select(ChatTurn.mentioned_oid).where(ChatTurn.conversation_id == conversacion,
                                                            ChatTurn.mentioned_oid.is_not(None)).order_by(ChatTurn.id.desc()).limit(1))
    it = interpretar(pregunta, previo)
    k, fuentes, elementos = it["intencion"], [], []
    if k == "plan_noche":
        txt, elementos, fuentes = _plan(s, it["observatorio"])
    elif k == "por_que_raro":
        txt, elementos, fuentes = _por_que(s, it["oid"])
    elif k == "explicar":
        txt, elementos, fuentes = _explicar(pregunta)
    elif k in ("urgentes", "prioritarios"):
        filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                          .where(Candidate.status == "pendiente").order_by(Candidate.priority.desc()).limit(200)).all()
        sel = [(c, o) for c, o in filas if k == "prioritarios" or "urgente" in (c.reasoning.get("banderas") or [])][:5]
        elementos = [_fila(c, o) for c, o in sel]
        txt = (("Los más urgentes (transitorios recientes según las reglas del agente): " if k == "urgentes" else "Los más prioritarios ahora: ")
               + "; ".join(f"{e['oid']} ({e['clase']}, prioridad {e['prioridad']})" for e in elementos) + "."
               if elementos else "Ahora mismo ningún candidato tiene la bandera de urgente.")
        fuentes = [dict(tipo="Agente de prioridad", detalle="tabla candidate, banderas y prioridad")]
    elif k == "cuantos":
        n = {t.__tablename__: s.scalar(select(func.count()).select_from(t)) for t in (AstroObject, Detection, Stamp, Candidate)}
        pend = s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "pendiente"))
        txt = (f"Tengo {n['astro_object']} objetos, {n['detection']} mediciones de brillo, {n['stamp']} imágenes y "
               f"{pend} candidatos pendientes de revisión.")
        fuentes = [dict(tipo="Base de datos Oracle", detalle="conteo de astro_object, detection, stamp y candidate")]
    elif k == "metricas":
        v = json.loads((RAIZ / "modelos/resultados/vision_metricas.json").read_text())
        c = json.loads((RAIZ / "modelos/resultados/curvas_metricas.json").read_text())
        txt = (f"La red neuronal (elegida con validación) logró AUC {v['cnn']['auc_roc']:.3f} y exactitud {v['cnn']['exactitud'] * 100:.0f} % "
               f"en {v['cnn']['n']} casos de prueba. El clasificador de curvas principal logró F1 macro {c['principal_metricas']['f1_macro']:.3f}. "
               f"El detector de rarezas, AUC {c['anomalias_clases_retenidas']['auc']:.3f} con clases nunca vistas.")
        fuentes = [dict(tipo="Resultados medidos", detalle="modelos/resultados/vision_metricas.json y curvas_metricas.json")]
    elif k == "donde_ia":
        txt = ("La inteligencia artificial está en el agente de prioridad (reglas de producción, red semántica, teorema de Bayes y "
               "lógica difusa), en el planificador (búsqueda con restricciones) y en mí: clasifico tu pregunta con Bayes ingenuo y "
               "reglas. La visión por computadora y el machine learning son la red neuronal que mira las imágenes, el clasificador "
               "de curvas de luz y el detector de rarezas. «Cómo piensa SothiX» lo muestra paso a paso.")
        fuentes = [dict(tipo="Vocabulario de SothiX", detalle="materias y modelos")]
    elif k == "saludo":
        txt = "Hola, soy SothiX. Respondo solo con los datos de mi base y mis modelos. Prueba con: " + "; ".join(SUGERENCIAS[:4]) + "."
    else:
        txt = "No lo sé. Solo respondo sobre los candidatos, el plan de la noche, los modelos y los conceptos de mi glosario."
    oid_mencionado = it["oid"] or (elementos[0]["oid"] if k == "por_que_raro" and elementos else None)
    t = ChatTurn(conversation_id=conversacion, question=pregunta[:1000], intent=k, confidence=float(it["confianza"]),
                 answer=txt, sources={"fuentes": fuentes}, trace={"pasos": it["traza"] + [f"Respuesta: intención «{k}»."]},
                 mentioned_oid=oid_mencionado)
    s.add(t)
    s.flush()
    return dict(conversacion=conversacion, turno=t.id, respuesta=txt, intencion=k, confianza=round(float(it["confianza"]), 3),
                fuentes=fuentes, elementos=elementos, traza=t.trace["pasos"], sugerencias=SUGERENCIAS)


def metricas() -> dict:
    return evaluar()
