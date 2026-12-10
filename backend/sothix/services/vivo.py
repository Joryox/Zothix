"""Centro de control en vivo: ingesta pequeña bajo demanda, métricas medidas y transmisión de eventos.

Todo número sale de la bitácora real (system_event) o de contar filas en Oracle; nada se simula.
"""
from __future__ import annotations

import datetime as dt
import json
import threading
import time
from decimal import Decimal

import joblib
import numpy as np
import torch
from sqlalchemy import func, select, text

from sothix.core import fuentes
from sothix.core.config import get_settings
from sothix.core.db import session
from sothix.core.eventos import registrar
from sothix.models import AstroObject, Candidate, Detection, Prediction, Stamp, SystemEvent
from sothix.services import ingest
from sothix.services.ia.curvas import NOMBRES, caracteristicas
from sothix.services.ia.datos import tripleta
from sothix.services.ia.vision import cargar_red
from sothix.services.pipeline import contexto_agente, evaluar_objeto, mjd_ahora, modelo_principal
from sothix.setup.seed import seed_catalogs


def _num(v, defecto=0.0) -> float:
    """Oracle devuelve los números del JSON como Decimal."""
    try:
        return float(v)
    except (TypeError, ValueError):
        return defecto


def valor_json(o):
    return float(o) if isinstance(o, Decimal) else str(o)


ESTADO: dict = {"activa": False, "fase": "en espera", "total": 0, "hechos": 0, "nuevos": 0,
                "inicio": None, "fin": None, "error": None, "survey": None}
ESPERA_ENTRE_INGESTAS_S = 60
_lock = threading.Lock()
_ultima = 0.0


SURVEYS = {"ztf": "ZTF", "rubin": "Rubin (LSST)"}


def lanzar(n: int = 6, survey: str = "ztf") -> tuple[bool, str]:
    global _ultima
    if survey not in SURVEYS:
        return False, "Survey desconocido."
    with _lock:
        if ESTADO["activa"]:
            return False, "Ya hay una ingesta en curso."
        resta = ESPERA_ENTRE_INGESTAS_S - (time.monotonic() - _ultima)
        if _ultima and resta > 0:
            return False, f"Para respetar a ALeRCE, espera {int(resta)} s antes de otra ingesta."
        _ultima = time.monotonic()
        ESTADO.update(activa=True, fase="buscando objetos nuevos", total=n, hechos=0, nuevos=0, error=None,
                      inicio=dt.datetime.now(dt.UTC).isoformat(), fin=None, survey=SURVEYS[survey])
    threading.Thread(target=_trabajo, args=(n, survey), daemon=True).start()
    return True, f"Ingesta de {SURVEYS[survey]} iniciada."


def _predecir(s, o: AstroObject) -> list[dict]:
    """Red neuronal y clasificador de curvas sobre un objeto. Solo CALCULA: no escribe nada en Oracle.
    Cada survey con su modelo de visión; el de curvas (entrenado con ZTF) solo se aplica a ZTF.
    Devuelve una lista de resultados (modelo, etiqueta, puntaje, ms y el mensaje para la bitácora)."""
    out: list[dict] = []
    rubin = o.survey_id == 2
    vis = modelo_principal(s, "vision_rubin" if rubin else "vision")
    x = tripleta(s, o.id, o.survey_id)
    if x is not None and vis is not None:
        t0 = time.perf_counter()
        if rubin:
            from sothix.services.ia import vision_rubin
            p = vision_rubin.p_real(x)
        else:
            with torch.no_grad():
                p = float(torch.sigmoid(cargar_red()(torch.tensor(x[None]))).item())
        ms = (time.perf_counter() - t0) * 1000
        out.append(dict(modelo=vis, label="real" if p >= 0.5 else "falso", score=p,
                        mensaje=f"{'Modelo de Rubin' if rubin else 'Red neuronal'}: {o.oid} real con {p * 100:.0f} %",
                        datos={"oid": o.oid, "modelo": vis.name, "ms": round(ms, 2), "p": p}))
    if rubin:
        return out
    dets = s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                     .where(Detection.object_id == o.id).order_by(Detection.mjd)).all()
    cur = modelo_principal(s, "curvas")
    if cur is not None and len(dets) >= 20:
        art = joblib.load(get_settings().models_path / "curvas_rf_iso.joblib")
        a = np.array([[float(v) if v is not None else np.nan for v in f] for f in dets])
        f = caracteristicas(a[:, 0], a[:, 1], a[:, 2], a[:, 3])
        if f is not None:
            t0 = time.perf_counter()
            pr = art["modelo"].predict_proba(np.where(np.isfinite(f), f, art["med"])[None])[0]
            j = int(np.argmax(pr))
            clase = str(art["modelo"].classes_[j])
            out.append(dict(modelo=cur, label=clase, score=float(pr[j]),
                            mensaje=f"Clasificador de curvas: {o.oid} → {clase}",
                            datos={"oid": o.oid, "modelo": cur.name, "ms": round((time.perf_counter() - t0) * 1000, 2),
                                   "variables": len(NOMBRES)}))
    return out


def _inferir(s, o: AstroObject) -> None:
    """Inferencia sobre un objeto recién llegado: guarda cada predicción y la anota en la bitácora."""
    for r in _predecir(s, o):
        s.add(Prediction(object_id=o.id, model_id=r["modelo"].id, label=r["label"], score=r["score"]))
        registrar("inferencia", r["mensaje"], r["datos"])
    s.flush()


MENSAJE_REPETICION = "Sin conexión con ALeRCE: reproduciendo alertas guardadas"


def _repeticion(n: int, survey: str = "ztf", pausa: float = 1.0) -> int:
    """Sin ALeRCE, «En vivo» no se queda vacío ni esperando: toma n objetos YA guardados en Oracle,
    les corre la inferencia real (los mismos modelos) y emite eventos `repeticion`.
    No escribe predicciones ni eventos `inferencia`, así que las métricas de la ingesta no cambian:
    es una demostración honesta, marcada como «sin conexión», no una ingesta inventada."""
    sid = 2 if survey == "rubin" else 1
    nombre = SURVEYS[survey]
    registrar("repeticion", f"{MENSAJE_REPETICION} de {nombre}", {"n": n, "survey": nombre, "fase": "inicio"})
    ESTADO.update(fase="sin conexión: reproduciendo alertas guardadas", hechos=0, nuevos=0)
    hechos = 0
    with session() as s:
        con_recortes = select(Stamp.id).join(Detection, Detection.id == Stamp.detection_id).where(
            Detection.object_id == AstroObject.id).exists()
        objetos = s.scalars(select(AstroObject).where(AstroObject.survey_id == sid, con_recortes)
                            .order_by(text("dbms_random.value")).limit(n)).all()
        ESTADO["total"] = len(objetos)
        for o in objetos:
            error = None
            try:
                res = _predecir(s, o)
            except Exception as e:  # noqa: BLE001  — un modelo ilegible no detiene la réplica; se dice cuál falló
                res, error = [], f"{type(e).__name__}: {str(e)[:120]}"
            c = s.scalar(select(Candidate).where(Candidate.object_id == o.id).order_by(Candidate.id.desc()).limit(1))
            partes = ([r["mensaje"].split(": ", 1)[-1] for r in res] or
                      [f"{o.oid}: el modelo no se pudo ejecutar ({error})" if error else f"{o.oid} sin recortes completos"])
            registrar("repeticion", f"Repetición (sin conexión) · {' · '.join(partes)}",
                      {"oid": o.oid, "ra": o.ra_deg, "dec": o.dec_deg, "survey": nombre, "sin_conexion": True,
                       "resultados": [dict(modelo=r["datos"]["modelo"], etiqueta=r["label"], p=r["score"],
                                           ms=r["datos"]["ms"]) for r in res],
                       "error": error, "candidato_id": c.id if c else None, "prioridad": c.priority if c else None})
            hechos += 1
            ESTADO["hechos"] = hechos
            if pausa:
                time.sleep(pausa)  # a ritmo humano, para que se vea en la pantalla
        s.rollback()  # nada que guardar: la réplica es de solo lectura
    registrar("repeticion", f"Repetición terminada: {hechos} alertas guardadas analizadas de nuevo (sin conexión)",
              {"n": hechos, "survey": nombre, "fase": "fin"})
    return hechos


def _url_alerce(survey: str) -> str:
    st = get_settings()
    return st.alerce_lsst_url if survey == "rubin" else st.alerce_base_url


def _trabajo(n: int, survey: str = "ztf") -> None:
    nombre = SURVEYS[survey]
    # Antes de pedirle nada a ALeRCE: ¿responde? (al instante si ya se sabe que no). Este hilo corre de
    # fondo, así que se le dan hasta 6 s para no confundir una red lenta con una caída. Si no responde,
    # en lugar de reintentar durante minutos (ingest.Alerce), se reproducen alertas guardadas.
    if not fuentes.disponible(f"alerce_{survey}", _url_alerce(survey), timeout=6.0):
        try:
            _repeticion(n, survey)
        except Exception as e:  # noqa: BLE001  — se reporta tal cual, sin inventar
            ESTADO["error"] = f"{type(e).__name__}: {e}"
            registrar("error", f"La repetición sin conexión falló: {ESTADO['error']}", {})
        finally:
            ESTADO.update(activa=False, fase="en espera", fin=dt.datetime.now(dt.UTC).isoformat())
        return
    registrar("ingesta_inicio", f"Ingesta en vivo: hasta {n} objetos nuevos de {nombre} vía ALeRCE", {"n": n, "survey": nombre})
    try:
        ahora = mjd_ahora()
        if survey == "rubin":
            from sothix.services import rubin
            api = rubin.AlerceRubin()
            items = api.listar(60, paginas_max=1, firstmjd=[ahora - 7, ahora + 1])
            for o in items:
                o["oid"] = str(o["oid"])
            guardar = rubin.guardar
        else:
            api = ingest.Alerce()
            d = api.get("/objects/", dict(page=1, page_size=60, order_by="lastmjd", order_mode="DESC",
                                          firstmjd=[ahora - 7, ahora + 1]))
            items = d.get("items", [])
            guardar = ingest.guardar
        with session() as s:
            existentes = set(s.scalars(select(AstroObject.oid).where(AstroObject.oid.in_([o["oid"] for o in items]))).all())
        nuevos = [o for o in items if o["oid"] not in existentes][:n]
        ESTADO.update(total=len(nuevos), fase="descargando y analizando")
        if not nuevos:
            registrar("ingesta_fin", "No había objetos nuevos en este momento (todos ya estaban en la base)", {"nuevos": 0})
        for o in nuevos:
            try:
                p = api.paquete(o)
            except IndexError:  # ALeRCE aún no publica sus detecciones: se omite sin inventar nada
                registrar("aviso", f"{o['oid']} todavía no tiene detecciones publicadas; se omite", {"oid": o["oid"]})
                ESTADO["hechos"] += 1
                continue
            with session() as s:
                seed_catalogs(s)
                if guardar(s, p, {}):
                    s.flush()
                    obj = s.scalar(select(AstroObject).where(AstroObject.oid == o["oid"]))
                    registrar("objeto_nuevo", f"Nuevo objeto {obj.oid} con {obj.n_det} detecciones",
                              {"oid": obj.oid, "n_det": obj.n_det, "ra": obj.ra_deg, "dec": obj.dec_deg})
                    _inferir(s, obj)
                    t0 = time.perf_counter()
                    c = evaluar_objeto(s, obj, contexto_agente(s))
                    s.flush()
                    if c is not None:
                        registrar("candidato_nuevo", f"El agente evaluó {obj.oid}: {'descartado' if c.status == 'descartado' else f'prioridad {c.priority:.2f}'}",
                                  {"id": c.id, "oid": obj.oid, "prioridad": c.priority, "estado": c.status, "ra": obj.ra_deg,
                                   "dec": obj.dec_deg, "ms_agente": round((time.perf_counter() - t0) * 1000, 1)})
                    ESTADO["nuevos"] += 1
            ESTADO["hechos"] += 1
        if nuevos:
            registrar("ingesta_fin", f"Ingesta en vivo terminada: {ESTADO['nuevos']} objetos nuevos", {"nuevos": ESTADO["nuevos"]})
    except Exception as e:  # noqa: BLE001  — se reporta tal cual, sin inventar
        ESTADO["error"] = f"{type(e).__name__}: {e}"
        registrar("error", f"La ingesta en vivo falló: {ESTADO['error']}", {})
    finally:
        ESTADO.update(activa=False, fase="en espera", fin=dt.datetime.now(dt.UTC).isoformat())


def metricas() -> dict:
    st = get_settings()
    with session() as s:
        hace = lambda seg: dt.datetime.now(dt.UTC) - dt.timedelta(seconds=seg)  # noqa: E731
        def eventos(tipo, seg):
            return s.scalars(select(SystemEvent).where(SystemEvent.kind == tipo, SystemEvent.created_at >= hace(seg))).all()
        pet = eventos("peticion", 60)
        lat = [_num(e.data.get("ms")) for e in pet if e.data]
        esperas = eventos("espera", 600)
        inf = eventos("inferencia", 60)
        errores = eventos("error", 600)
        filas = {t: s.execute(text(f"select count(*) from {t}")).scalar() for t in  # noqa: S608 (lista fija)
                 ("astro_object", "detection", "stamp", "prediction", "candidate", "human_review", "system_event")}
        nuevos10 = s.execute(text("select count(*) from astro_object where ingested_at >= systimestamp - interval '10' minute")).scalar() or 0
        ultimo = s.scalar(select(SystemEvent).where(SystemEvent.kind == "peticion").order_by(SystemEvent.id.desc()).limit(1))
        vis = modelo_principal(s, "vision")
    lat_media = float(np.mean(lat)) if lat else None
    ciclo = st.alerce_pause_seconds + (lat_media or 400) / 1000
    return dict(
        peticiones_minuto=len(pet), latencia_ms=lat_media,
        limite_propio_minuto=round(st.alerce_max_concurrency * 60 / ciclo),
        limite_explicacion=(f"ALeRCE no publica un límite exacto. SothiX se limita a {st.alerce_max_concurrency} conexiones "
                            f"con {st.alerce_pause_seconds} s de pausa, y si recibe un error 429 espera cada vez más."),
        esperas_10min=len(esperas), segundos_espera_10min=sum(_num((e.data or {}).get("segundos")) for e in esperas),
        errores_10min=[e.message for e in errores][-3:],
        inferencias_segundo=round(len(inf) / 60, 3),
        ms_por_inferencia=round(float(np.mean([_num(e.data.get("ms")) for e in inf])), 2) if inf else None,
        filas=filas, objetos_nuevos_10min=nuevos10,
        ultima_peticion=None if ultimo is None else dict(cuando=ultimo.created_at.isoformat(), estado=int(_num((ultimo.data or {}).get("estado")))),
        ingesta=dict(ESTADO), modelo_vision=vis.name if vis else None,
        medido_en=dt.datetime.now(dt.UTC).isoformat())


def _evento_sse(e: SystemEvent) -> str:
    cuando = (e.created_at if e.created_at.tzinfo else e.created_at.replace(tzinfo=dt.UTC)).isoformat()
    datos = json.dumps(dict(id=e.id, tipo=e.kind, mensaje=e.message, datos=e.data or {}, cuando=cuando),
                       ensure_ascii=False, default=valor_json)
    return f"id: {e.id}\nevent: evento\ndata: {datos}\n\n"


def _punto_de_partida(desde: int | None) -> int:
    with session() as s:
        return desde if desde is not None else (s.scalar(select(func.max(SystemEvent.id))) or 0) - 15


def _eventos_despues(ultimo: int) -> list[tuple[int, str]]:
    """Los eventos nuevos de la bitácora (id, texto SSE). Cada lectura abre y cierra su sesión."""
    with session() as s:
        nuevos = s.scalars(select(SystemEvent).where(SystemEvent.id > ultimo).order_by(SystemEvent.id).limit(200)).all()
        return [(e.id, _evento_sse(e)) for e in nuevos]


def flujo(desde: int | None = None, max_segundos: float = 3600, intervalo: float = 1.0):
    """Generador de eventos SSE (versión síncrona): lee la bitácora de Oracle."""
    ultimo = _punto_de_partida(desde)
    t0 = latido = time.monotonic()
    yield "retry: 3000\n\n"
    while time.monotonic() - t0 < max_segundos:
        for id_evento, texto in _eventos_despues(ultimo):
            ultimo = id_evento
            yield texto
        if time.monotonic() - latido > 15:
            latido = time.monotonic()
            yield ": latido\n\n"
        time.sleep(intervalo)


async def flujo_async(desde: int | None = None, max_segundos: float = 3600, intervalo: float = 1.0):
    """La misma transmisión para el servidor ASGI de Django. La lectura de Oracle corre en un hilo y la espera
    es asíncrona: así una transmisión abierta durante una hora no ocupa al servidor ni frena otras peticiones.
    (Un generador síncrono, bajo ASGI, Django lo leería completo antes de enviar nada.)"""
    import asyncio

    ultimo = await asyncio.to_thread(_punto_de_partida, desde)
    t0 = latido = time.monotonic()
    yield "retry: 3000\n\n"
    while time.monotonic() - t0 < max_segundos:
        for id_evento, texto in await asyncio.to_thread(_eventos_despues, ultimo):
            ultimo = id_evento
            yield texto
        if time.monotonic() - latido > 15:
            latido = time.monotonic()
            yield ": latido\n\n"
        await asyncio.sleep(intervalo)
