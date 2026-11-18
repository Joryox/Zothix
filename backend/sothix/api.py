"""API REST de SothiX (FastAPI). Documentación interactiva en /api/docs.

Mirar es libre; marcar un candidato como revisado o descartado requiere iniciar sesión.
"""
from __future__ import annotations

import datetime as dt
import io
import json
import random
from zoneinfo import ZoneInfo

import numpy as np
from fastapi import Cookie, Depends, FastAPI, Header, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sothix import vocabulario as V
from sothix.config import RAIZ
from sothix.curvas import NOMBRES, caracteristicas
from sothix.datos import KINDS, leer_fits, normalizar, tripleta
from sothix.db import get_session
from sothix.models import (
    AppUser,
    AstroObject,
    Band,
    BrokerClassification,
    Candidate,
    ClassLabel,
    DatasetSplit,
    Detection,
    HumanReview,
    MLModel,
    ObservationPlan,
    Observatory,
    PlanItem,
    Prediction,
    Stamp,
)
from sothix.pipeline import crear_plan, generar_candidatos, modelo_principal
from sothix.seguridad import (
    COOKIE,
    DURACION,
    bloqueado,
    cerrar_sesion,
    crear_sesion,
    registrar_fallo,
    usuario_de,
    verificar,
)

app = FastAPI(title="SothiX API", version="3.1.0",
              description="Filtrado, clasificación y priorización de alertas astronómicas (ZTF y Rubin vía ALeRCE). "
                          "Los candidatos son para revisión humana: el sistema no reporta a catálogos oficiales.",
              docs_url="/api/docs", redoc_url="/api/redoc", openapi_url="/api/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5173", "http://localhost:5173"],
                   allow_methods=["GET", "POST"], allow_headers=["Content-Type", "X-SothiX"], allow_credentials=True)
RES = RAIZ / "modelos" / "resultados"
SURVEYS = {1: "ZTF", 2: "Rubin"}
_BANDAS: dict[int, str] = {}


def _banda(s: Session, band_id: int) -> str:
    """Nombre del filtro (u, g, r, i, z, y); la tabla band dice a qué survey pertenece cada código."""
    if band_id not in _BANDAS:
        _BANDAS.update({b.id: b.name for b in s.scalars(select(Band))})
    return _BANDAS.get(band_id, "?")


# ---------- utilidades ----------
def _clase_broker(s: Session, object_id: int, prefijo: str) -> tuple[str | None, float | None]:
    r = s.execute(select(ClassLabel.name, BrokerClassification.probability)
                  .join(ClassLabel, ClassLabel.id == BrokerClassification.class_id)
                  .where(BrokerClassification.object_id == object_id, BrokerClassification.ranking == 1,
                         BrokerClassification.classifier == prefijo)).first()
    return (r[0], float(r[1])) if r else (None, None)


def _curva(s: Session, object_id: int):
    return s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                     .where(Detection.object_id == object_id).order_by(Detection.mjd)).all()


def _descripcion_curva(dets) -> list[str] | None:
    if len(dets) < 8:
        return None
    a = np.array([[float(x) if x is not None else np.nan for x in f] for f in dets])
    f = caracteristicas(a[:, 0], a[:, 1], a[:, 2], a[:, 3])
    return None if f is None else V.describir_curva(dict(zip(NOMBRES, f, strict=True)))


def _prediccion(s: Session, object_id: int, tarea: str):
    m = modelo_principal(s, tarea)
    if m is None:
        return None, None
    p = s.scalar(select(Prediction).where(Prediction.object_id == object_id, Prediction.model_id == m.id))
    return m, p


def _fila_candidato(c: Candidate, o: AstroObject) -> dict:
    an = None if c.anomaly_score < 0 else c.anomaly_score
    cl = V.clase(c.reasoning.get("clase_broker"))
    return dict(id=c.id, oid=o.oid, survey=SURVEYS.get(o.survey_id, "?"), ra=o.ra_deg, dec=o.dec_deg,
                observaciones=o.n_det, prioridad=c.priority,
                prioridad_frase=V.frase_prioridad(c.priority), p_real=c.p_real, p_real_frase=V.frase_p_real(c.p_real),
                anomalia=an, anomalia_frase=V.frase_anomalia(an), banderas=c.reasoning.get("banderas", []),
                clase=cl, resumen=c.reasoning.get("resumen", ""), estado=c.status)


def _iso(t: dt.datetime) -> str:
    """ISO 8601 siempre con zona (UTC), para que el navegador no la confunda con hora local."""
    return (t if t.tzinfo else t.replace(tzinfo=dt.UTC)).isoformat()


def _hora_local(t: dt.datetime, tz: str) -> str:
    t = t if t.tzinfo else t.replace(tzinfo=dt.UTC)
    return t.astimezone(ZoneInfo(tz)).strftime("%H:%M")


# ---------- sesión ----------
def usuario_actual(sothix_sesion: str | None = Cookie(default=None), s: Session = Depends(get_session)) -> AppUser:
    u = usuario_de(s, sothix_sesion)
    if u is None:
        raise HTTPException(401, "Inicia sesión para marcar candidatos")
    return u


def exige_cabecera(x_sothix: str | None = Header(default=None)) -> None:
    """Defensa contra peticiones de otros sitios: las escrituras exigen esta cabecera propia."""
    if x_sothix != "1":
        raise HTTPException(403, "Falta la cabecera X-SothiX")


class Credenciales(BaseModel):
    usuario: str = Field(min_length=1, max_length=40)
    contrasena: str = Field(min_length=1, max_length=200)


@app.post("/api/v1/auth/entrar", tags=["sesión"], dependencies=[Depends(exige_cabecera)])
def entrar(datos: Credenciales, request: Request, response: Response, s: Session = Depends(get_session)):
    clave = f"{datos.usuario}|{request.client.host if request.client else ''}"
    if bloqueado(clave):
        raise HTTPException(429, "Demasiados intentos. Espera 15 minutos.")
    u = s.scalar(select(AppUser).where(AppUser.username == datos.usuario))
    if u is None or not verificar(datos.contrasena, u.password_hash):
        registrar_fallo(clave)
        raise HTTPException(401, "Usuario o contraseña incorrectos")
    token = crear_sesion(s, u)
    response.set_cookie(COOKIE, token, httponly=True, samesite="strict", max_age=int(DURACION.total_seconds()),
                        secure=False, path="/")  # en producción con HTTPS: secure=True
    return {"usuario": u.username, "nombre": u.display_name}


@app.post("/api/v1/auth/salir", tags=["sesión"], dependencies=[Depends(exige_cabecera)])
def salir(response: Response, sothix_sesion: str | None = Cookie(default=None), s: Session = Depends(get_session)):
    cerrar_sesion(s, sothix_sesion)
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@app.get("/api/v1/auth/yo", tags=["sesión"])
def yo(u: AppUser = Depends(usuario_actual)):
    return {"usuario": u.username, "nombre": u.display_name}


class Revision(BaseModel):
    estado: str = Field(pattern="^(pendiente|revisado|descartado)$")
    comentario: str | None = Field(default=None, max_length=500)


@app.post("/api/v1/candidatos/{cid}/revision", tags=["candidatos"], dependencies=[Depends(exige_cabecera)])
def revisar(cid: int, r: Revision, u: AppUser = Depends(usuario_actual), s: Session = Depends(get_session)):
    c = s.get(Candidate, cid)
    if c is None:
        raise HTTPException(404, "Candidato no encontrado")
    s.add(HumanReview(object_id=c.object_id, user_id=u.id, status=r.estado, note=r.comentario))
    c.status = r.estado
    return {"id": cid, "estado": r.estado, "por": u.display_name}


# ---------- consulta ----------
@app.get("/api/v1/vocabulario", tags=["panel"])
def vocabulario():
    v = V.vocab()
    return dict(materias=v["materias"], nombre_objeto=v["nombre_objeto"], recortes=v["recortes"], clases=v["clases"],
                metricas=v["metricas"], glosario=v["glosario"], escalas=v["escalas"],
                modelos={k: V.modelo(k) for k in v["modelos"]})


@app.get("/api/v1/resumen", tags=["panel"])
def resumen(s: Session = Depends(get_session)):
    return dict(
        objetos=s.scalar(select(func.count(AstroObject.id))) or 0,
        detecciones=s.scalar(select(func.count(Detection.id))) or 0,
        candidatos_pendientes=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "pendiente")) or 0,
        descartados=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "descartado")) or 0,
        revisados=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "revisado")) or 0,
        ultima_deteccion_mjd=s.scalar(select(func.max(AstroObject.last_mjd))), survey="ZTF y Rubin (vía ALeRCE)",
        por_survey={SURVEYS.get(k, str(k)): n for k, n in s.execute(
            select(AstroObject.survey_id, func.count(AstroObject.id)).group_by(AstroObject.survey_id)).all()})


@app.get("/api/v1/candidatos", tags=["candidatos"])
def candidatos(estado: str = Query("pendiente", pattern="^(pendiente|revisado|descartado)$"),
               limite: int = Query(50, ge=1, le=400), s: Session = Depends(get_session)):
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status == estado).order_by(Candidate.priority.desc()).limit(limite)).all()
    return [_fila_candidato(c, o) for c, o in filas]


@app.get("/api/v1/candidatos/{cid}", tags=["candidatos"])
def detalle(cid: int, s: Session = Depends(get_session)):
    c = s.get(Candidate, cid)
    if c is None:
        raise HTTPException(404, "Candidato no encontrado")
    o = s.get(AstroObject, c.object_id)
    dets = _curva(s, o.id)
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
    return dict(_fila_candidato(c, o), nombre_explicado=V.vocab()["nombre_objeto"],
                anio_deteccion=f"20{o.oid[3:5]}" if o.oid.startswith("ZTF") else
                str((dt.date(1858, 11, 17) + dt.timedelta(days=o.first_mjd)).year),  # MJD 0 = 17-nov-1858
                nota_survey=V.vocab()["surveys"].get(SURVEYS.get(o.survey_id, ""), ""),
                razonamiento=dict(frases=c.reasoning.get("frases", []), traza=c.reasoning.get("traza", []),
                                  posterior=c.reasoning.get("posterior"), difusa=c.reasoning.get("difusa", {}),
                                  familia=c.reasoning.get("familia")),
                curva=[dict(mjd=d[0], mag=d[1], err=d[2], banda=_banda(s, d[3])) for d in dets],
                curva_descripcion=_descripcion_curva(dets), modelos=modelos, broker=broker,
                broker_resumen=(f"{principal['clasificador']}: «{principal['clase']}» con "
                                f"{principal['probabilidad'] * 100:.0f} % de probabilidad.") if principal else None,
                recortes=V.vocab()["recortes"], revisiones=revs,
                aviso="Candidato para revisión humana; no es un descubrimiento.")


@app.get("/api/v1/objetos/{oid}/recorte/{tipo}.png", tags=["imágenes"])
def recorte(oid: str, tipo: str, s: Session = Depends(get_session)):
    if tipo not in KINDS:
        raise HTTPException(404, "Tipo de recorte inválido")
    fila = s.execute(select(Stamp.fits_gz, AstroObject.survey_id).join(Detection, Detection.id == Stamp.detection_id)
                     .join(AstroObject, AstroObject.id == Detection.object_id)
                     .where(AstroObject.oid == oid, Stamp.kind == tipo)).first()
    if fila is None:
        raise HTTPException(404, "Sin recorte")
    blob, survey_id = fila
    # ZTF: lienzo de 63×63 como siempre; Rubin: su tamaño natural (31×31), ampliado igual a 252 px
    a = (normalizar(leer_fits(blob), *((None, False) if survey_id == 2 else (63, False))) + 1) / 2
    return _png((np.clip(a, 0, 1) * 255).astype("uint8"))


def _png(arr: np.ndarray, lado: int = 252) -> Response:
    img = Image.fromarray(arr).resize((lado, lado), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Response(buf.getvalue(), media_type="image/png", headers={"Cache-Control": "max-age=3600"})


def _red():
    from sothix.vision import cargar_red
    return cargar_red()


@app.get("/api/v1/objetos/{oid}/gradcam.png", tags=["imágenes"])
def gradcam_objeto(oid: str, s: Session = Depends(get_session)):
    """Dónde se fijó la red neuronal (más claro = más atención) sobre la imagen de diferencia."""
    import matplotlib

    from sothix.vision import gradcam
    o = s.scalar(select(AstroObject).where(AstroObject.oid == oid))
    x = tripleta(s, o.id, o.survey_id) if o else None
    if x is None:
        raise HTTPException(404, "Sin recortes")
    if o.survey_id == 2:
        from sothix import vision_rubin
        red = vision_rubin.red()
        if red is None:
            raise HTTPException(404, "El modelo principal de Rubin no es una red neuronal: no tiene mapa de atención")
    else:
        red = _red()
    cam = gradcam(red, x)
    gris = (x[2] + 1) / 2
    color = matplotlib.colormaps["magma"](cam)[..., :3]
    mezcla = 0.5 * np.stack([gris] * 3, -1) + 0.5 * color
    return _png((np.clip(mezcla, 0, 1) * 255).astype("uint8"))


@app.get("/api/v1/observatorios", tags=["plan"])
def observatorios(s: Session = Depends(get_session)):
    return [dict(id=o.id, nombre=o.name, lat=o.lat_deg, lon=o.lon_deg, elevacion_m=o.elevation_m,
                 zona=o.timezone, fuente=o.source_url) for o in s.scalars(select(Observatory))]


@app.get("/api/v1/plan/{observatorio_id}", tags=["plan"])
def plan(observatorio_id: int, regenerar: bool = False, s: Session = Depends(get_session)):
    obs = s.get(Observatory, observatorio_id)
    if obs is None:
        raise HTTPException(404, "Observatorio no encontrado")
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
                items=[dict(candidato_id=c.id, oid=o.oid, inicio_utc=_iso(i.start_utc),
                            fin_utc=_iso(i.end_utc), inicio_local=_hora_local(i.start_utc, obs.timezone),
                            fin_local=_hora_local(i.end_utc, obs.timezone), altitud_deg=i.altitude_deg,
                            sep_luna_deg=i.moon_sep_deg, prioridad=c.priority,
                            clase=V.clase(c.reasoning.get("clase_broker"))["es"]) for i, c, o in items])


@app.get("/api/v1/modelos", tags=["modelos"])
def modelos(s: Session = Depends(get_session)):
    out = []
    for m in s.scalars(select(MLModel).order_by(MLModel.id)):
        info = V.modelo(m.name)
        out.append(dict(id=m.id, codigo=m.name, nombre=info["nombre"], que_hace=info["que_hace"],
                        materia=info["materia"], tarea=m.task, linea_base=m.is_baseline,
                        principal=bool((m.params or {}).get("principal")), metricas=m.metrics,
                        entrenado=m.trained_at.isoformat()))
    return out


@app.get("/api/v1/resultados", tags=["modelos"])
def resultados():
    """Métricas completas guardadas al entrenar (para dibujar las gráficas en la interfaz)."""
    leer = lambda n: json.loads((RES / n).read_text()) if (RES / n).exists() else {}  # noqa: E731
    v, c, r = leer("vision_metricas.json"), leer("curvas_metricas.json"), leer("vision_rubin_metricas.json")
    v.pop("errores_prueba", None)
    r.pop("errores_prueba", None)
    return dict(vision=v, curvas=c, rubin=r)


@app.get("/api/v1/figuras/{nombre}.png", tags=["modelos"])
def figura(nombre: str):
    f = RES / f"{nombre}.png"
    if "/" in nombre or not f.exists():
        raise HTTPException(404, "Figura no disponible")
    return Response(f.read_bytes(), media_type="image/png")


@app.get("/api/v1/recorrido", tags=["cómo piensa"])
@app.get("/api/v1/recorrido/{cid}", tags=["cómo piensa"])
def recorrido(cid: int | None = None, s: Session = Depends(get_session)):
    """Los siete pasos que sigue una alerta real dentro de SothiX, con su materia."""
    if cid is None:
        cid = s.scalar(select(Candidate.id).where(Candidate.status == "pendiente").order_by(Candidate.priority.desc()))
    c = s.get(Candidate, cid) if cid else None
    if c is None:
        raise HTTPException(404, "Candidato no encontrado")
    o = s.get(AstroObject, c.object_id)
    dets = _curva(s, o.id)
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
    desc = _descripcion_curva(dets)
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
                        curva=[dict(mjd=d[0], mag=d[1], banda=_banda(s, d[3])) for d in dets][-400:])),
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
             texto=(f"Entra al plan de {item[2].name}: de {_hora_local(item[0].start_utc, item[2].timezone)} a "
                    f"{_hora_local(item[0].end_utc, item[2].timezone)} (hora local), a {item[0].altitude_deg:.0f}° de altura "
                    f"y {item[0].moon_sep_deg:.0f}° de la Luna.") if item else
             "No entra al plan de esta noche: no está entre los más prioritarios que se pueden ver desde México.",
             datos=dict(en_plan=bool(item))),
    ]
    return dict(candidato_id=c.id, oid=o.oid, clase=V.clase(rz.get("clase_broker")), pasos=pasos)


@app.get("/api/v1/cielo/imagen", tags=["mapa"])
def cielo_imagen(ra: float = Query(ge=0, lt=360), dec: float = Query(ge=-90, le=90), fov: float = Query(0.1, ge=0.02, le=2)):
    """Imagen real del cielo (DSS2 vía SkyView) alrededor de una posición; se guarda en caché local."""
    from sothix.cielo import CREDITO, SinImagen, imagen
    try:
        datos, cache = imagen(round(ra, 4), round(dec, 4), round(fov, 3))
    except SinImagen as e:
        raise HTTPException(503, f"No hay imagen real disponible: {e}") from e
    return Response(datos, media_type="image/jpeg", headers={"Cache-Control": "max-age=86400", "X-Credito": CREDITO.encode("ascii", "ignore").decode(), "X-Desde-Cache": str(cache)})


@app.get("/api/v1/cielo/estado", tags=["mapa"])
def cielo_estado():
    """Disponibilidad de las fuentes de imágenes del cielo (para no mostrar una esfera vacía)."""
    from sothix.cielo import CREDITO, estado
    e = estado()
    return dict(e, credito=CREDITO,
                explicacion=None if e["aladin_teselas"] else
                "Los servidores de imágenes del CDS (Estrasburgo) no responden ahora; por eso el visor Aladin no puede dibujar el cielo. Se usan recortes de SkyView (NASA).")


@app.get("/api/v1/cielo/noche", tags=["mapa"])
def cielo_noche(observatorio_id: int | None = None, lat: float | None = Query(None, ge=-90, le=90),
                lon: float | None = Query(None, ge=-180, le=180), elev: float = Query(0, ge=-500, le=9000),
                s: Session = Depends(get_session)):
    """El cielo en este momento desde un observatorio o una ubicación: cenit, Luna y candidatos observables."""
    from sothix.cielo import noche
    if observatorio_id is not None:
        o = s.get(Observatory, observatorio_id)
        if o is None:
            raise HTTPException(404, "Observatorio no encontrado")
        lat, lon, elev, nombre = o.lat_deg, o.lon_deg, o.elevation_m, o.name
    elif lat is not None and lon is not None:
        nombre = "Tu ubicación"
    else:
        raise HTTPException(422, "Indica un observatorio o una latitud y longitud")
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status != "descartado").order_by(Candidate.priority.desc()).limit(300)).all()
    puntos = [dict(id=c.id, oid=o2.oid, survey=SURVEYS.get(o2.survey_id), ra=o2.ra_deg, dec=o2.dec_deg,
                   prioridad=c.priority,
                   clase=V.clase(c.reasoning.get("clase_broker"))["es"]) for c, o2 in filas]
    return dict(noche(lat, lon, elev, puntos), nombre=nombre)


@app.get("/api/v1/cielo", tags=["mapa"])
def cielo(limite: int = Query(300, ge=1, le=1000), s: Session = Depends(get_session)):
    en_plan = set(s.scalars(select(PlanItem.candidate_id)).all())
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status != "descartado").order_by(Candidate.priority.desc()).limit(limite)).all()
    return [dict(id=c.id, oid=o.oid, survey=SURVEYS.get(o.survey_id), ra=o.ra_deg, dec=o.dec_deg,
                 prioridad=c.priority, prioridad_frase=V.frase_prioridad(c.priority), clase=V.clase(c.reasoning.get("clase_broker"))["es"],
                 en_plan=c.id in en_plan) for c, o in filas]


@app.get("/api/v1/reto", tags=["reto"])
def reto(n: int = Query(10, ge=4, le=20), semilla: int | None = None, s: Session = Depends(get_session)):
    """Recortes del conjunto de PRUEBA (nunca vistos al entrenar): mitad reales y mitad falsos."""
    m = modelo_principal(s, "vision")
    filas = s.execute(select(DatasetSplit.object_id, DatasetSplit.label, AstroObject.oid, Prediction.score)
                      .join(AstroObject, AstroObject.id == DatasetSplit.object_id)
                      .join(Prediction, (Prediction.object_id == DatasetSplit.object_id) & (Prediction.model_id == m.id))
                      .where(DatasetSplit.task == "vision", DatasetSplit.split == "test")).all()
    rng = random.Random(semilla)  # noqa: S311 (no es criptográfico: solo baraja)
    reales = [f for f in filas if f[1] == "real"]
    falsos = [f for f in filas if f[1] == "falso"]
    elegidos = rng.sample(reales, min(n // 2, len(reales))) + rng.sample(falsos, min(n - n // 2, len(falsos)))
    rng.shuffle(elegidos)
    return [dict(oid=f[2], etiqueta=f[1], p_red=float(f[3]), red_dice="real" if f[3] >= 0.5 else "falso") for f in elegidos]


@app.post("/api/v1/candidatos/regenerar", tags=["candidatos"], dependencies=[Depends(exige_cabecera)])
def regenerar(u: AppUser = Depends(usuario_actual), s: Session = Depends(get_session)):
    return generar_candidatos(s)


@app.get("/api/v1/vivo", tags=["en vivo"])
def vivo():
    """Métricas reales del momento: peticiones a ALeRCE, esperas, filas, inferencias y estado de la ingesta."""
    from sothix.vivo import metricas
    return metricas()


@app.post("/api/v1/vivo/ingerir", tags=["en vivo"], dependencies=[Depends(exige_cabecera)])
def vivo_ingerir(n: int = Query(6, ge=1, le=10), survey: str = Query("ztf", pattern="^(ztf|rubin)$")):
    """Dispara una ingesta real y pequeña de ZTF o de Rubin (máximo 10 objetos, una cada minuto como mínimo)."""
    from sothix.vivo import lanzar
    ok, msg = lanzar(n, survey)
    if not ok:
        raise HTTPException(429, msg)
    return {"ok": True, "mensaje": msg}


@app.get("/api/v1/vivo/recientes", tags=["en vivo"])
def vivo_recientes(n: int = Query(40, ge=1, le=200), s: Session = Depends(get_session)):
    """Los últimos eventos de la bitácora (para no abrir la página con la lista vacía)."""
    from sothix.models import SystemEvent
    from sothix.vivo import _json
    filas = s.scalars(select(SystemEvent).order_by(SystemEvent.id.desc()).limit(n)).all()
    return json.loads(json.dumps([dict(id=e.id, tipo=e.kind, mensaje=e.message, datos=e.data or {}, cuando=_iso(e.created_at))
                                  for e in filas], default=_json))


@app.get("/api/v1/vivo/eventos", tags=["en vivo"])
def vivo_eventos(desde: int | None = None, max_segundos: float = Query(3600, ge=1, le=3600)):
    """Transmisión de eventos del servidor (SSE) leída de la bitácora real."""
    from fastapi.responses import StreamingResponse

    from sothix.vivo import flujo
    return StreamingResponse(flujo(desde, max_segundos), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/api/v1/galeria", tags=["galería"])
def galeria(s: Session = Depends(get_session)):
    """Imágenes reales de agujeros negros (fuentes y licencias verificadas) y los AGN/cuásares que SothiX clasifica."""
    import yaml
    g = yaml.safe_load((RAIZ / "backend" / "sothix" / "galeria.yaml").read_text(encoding="utf-8"))
    activos = ("AGN", "QSO", "Blazar")
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status != "descartado").order_by(Candidate.priority.desc())).all()
    sel = [(c, o) for c, o in filas if c.reasoning.get("clase_broker") in activos]
    g["lo_que_sothix_ve"] = dict(
        total=len(sel), por_clase={k: sum(1 for c, _ in sel if c.reasoning.get("clase_broker") == k) for k in activos},
        ejemplos=[dict(id=c.id, oid=o.oid, clase=V.clase(c.reasoning.get("clase_broker"))["es"], prioridad=c.priority)
                  for c, o in sel[:6]])
    return g


class Pregunta(BaseModel):
    pregunta: str = Field(min_length=1, max_length=500)
    conversacion: str | None = Field(default=None, max_length=36, pattern="^[0-9a-f-]{8,36}$")


@app.post("/api/v1/preguntar", tags=["pregúntale"], dependencies=[Depends(exige_cabecera)])
def preguntar(p: Pregunta, s: Session = Depends(get_session)):
    """Agente conversacional: responde solo con la base y los modelos, cita fuentes y guarda la traza."""
    from sothix.agente.respuestas import responder
    return responder(s, p.pregunta, p.conversacion)


@app.get("/api/v1/preguntar/evaluacion", tags=["pregúntale"])
def preguntar_evaluacion():
    """Exactitud del clasificador de intenciones (Bayes ingenuo) frente a la línea base, en frases de prueba."""
    from sothix.agente.respuestas import metricas
    return metricas()


@app.get("/api/v1/conversaciones/{cid}", tags=["pregúntale"])
def conversacion(cid: str, s: Session = Depends(get_session)):
    from sothix.models import ChatTurn
    filas = s.scalars(select(ChatTurn).where(ChatTurn.conversation_id == cid).order_by(ChatTurn.id)).all()
    if not filas:
        raise HTTPException(404, "Conversación no encontrada")
    return [dict(pregunta=t.question, respuesta=t.answer, intencion=t.intent, confianza=t.confidence,
                 fuentes=(t.sources or {}).get("fuentes", []), traza=(t.trace or {}).get("pasos", []), cuando=_iso(t.created_at))
            for t in filas]


@app.get("/api/v1/salud", tags=["panel"])
def salud(s: Session = Depends(get_session)):
    s.scalar(select(func.count(Observatory.id)))  # prueba la conexión a Oracle
    return {"estado": "ok"}
