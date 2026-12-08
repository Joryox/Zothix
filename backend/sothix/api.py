"""API REST de SothiX hecha con Django Ninja (dentro de Django). Documentación interactiva en /api/docs.

Mirar es libre; marcar un candidato como revisado o descartado requiere iniciar sesión.

Cómo se lee este archivo:
- `app` es la API; cada función decorada con `@app.get(...)` o `@app.post(...)` es una ruta.
- `s = bd(request)` da la sesión de Oracle de esa petición (sothix_web/middleware.py la confirma o deshace).
- `auth=CABECERA` exige la cabecera propia X-SothiX en las escrituras; `auth=SESION`, además, haber iniciado sesión.
- La inteligencia (visión, curvas, agente, plan) vive en el paquete `sothix`, que no sabe nada de Django.
"""
from __future__ import annotations

import asyncio
import datetime as dt
import decimal
import functools
import io
import json
import random
from zoneinfo import ZoneInfo

import numpy as np
from PIL import Image
from pydantic import Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from sothix_web import arranque  # noqa: F401  (configura Django si este módulo se importa fuera del servidor)

# isort: split

from django.db import close_old_connections
from django.http import HttpRequest, HttpResponse, StreamingHttpResponse
from ninja import NinjaAPI, Query, Router, Schema
from ninja.errors import HttpError
from ninja.renderers import JSONRenderer
from ninja.responses import NinjaJSONEncoder
from ninja.security import APIKeyCookie, APIKeyHeader

from sothix import vocabulario as V
from sothix.config import RAIZ
from sothix.curvas import NOMBRES, caracteristicas
from sothix.datos import KINDS, leer_fits, normalizar, tripleta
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
from sothix_web.middleware import bd


# ---------- la API ----------
class CodificadorJSON(NinjaJSONEncoder):
    """Oracle entrega los números de las columnas JSON como Decimal; se envían como número (no como texto),
    igual que antes, para que la interfaz no cambie."""

    def default(self, o):
        if isinstance(o, decimal.Decimal):
            return int(o) if o == o.to_integral_value() else float(o)
        if isinstance(o, np.generic):
            return o.item()
        return super().default(o)


class Renderizador(JSONRenderer):
    encoder_class = CodificadorJSON
    json_dumps_params = {"ensure_ascii": False}


def en_hilo(vista):
    """Convierte una vista normal en una que corre en su propio hilo.

    Bajo ASGI, Django ejecuta las vistas síncronas de una en una en un solo hilo compartido: una imagen
    lenta (Grad-CAM, SkyView) frenaría a todas las demás peticiones. Así cada petición corre por su cuenta."""

    @functools.wraps(vista)
    async def envoltura(*args, **kwargs):
        def correr():
            try:
                return vista(*args, **kwargs)
            finally:
                close_old_connections()  # conexiones de Django abiertas en este hilo (admin, Mira tu cielo)
        return await asyncio.to_thread(correr)

    return envoltura


class RouterEnHilos(Router):
    """Router que aplica `en_hilo` a todas sus rutas (para no repetirlo en cada una)."""

    def add_api_operation(self, path, methods, view_func, **kwargs):
        if not asyncio.iscoroutinefunction(view_func):
            view_func = en_hilo(view_func)
        return super().add_api_operation(path, methods, view_func, **kwargs)


class SothixAPI(NinjaAPI):
    def openapi(self) -> dict:
        """El esquema OpenAPI como diccionario: lo leen docgen (tabla de rutas del PDF) y `make coherencia`."""
        return self.get_openapi_schema(path_prefix="/api/")


app = SothixAPI(title="SothiX API", version="4.0.0",
                description="Filtrado, clasificación y priorización de alertas astronómicas (ZTF y Rubin vía ALeRCE), "
                            "hecha con Django y Django Ninja. Los candidatos son para revisión humana: el sistema no "
                            "reporta a catálogos oficiales.",
                docs_url="/docs", openapi_url="/openapi.json", renderer=Renderizador(),
                default_router=RouterEnHilos(), urls_namespace="sothix")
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
class Cabecera(APIKeyHeader):
    """Defensa contra peticiones de otros sitios: las escrituras exigen esta cabecera propia
    (un sitio ajeno no puede añadirla sin permiso del navegador)."""

    param_name = "X-SothiX"

    def authenticate(self, request: HttpRequest, key: str | None):
        if key != "1":
            raise HttpError(403, "Falta la cabecera X-SothiX")
        return True


class Sesion(APIKeyCookie):
    """Exige haber iniciado sesión (cookie httpOnly con un token aleatorio; en Oracle solo se guarda su hash)."""

    param_name = COOKIE

    def __init__(self, exige_cabecera: bool = True):
        super().__init__(csrf=False)  # la protección es la cabecera propia y SameSite=Strict
        self.exige_cabecera = exige_cabecera

    def authenticate(self, request: HttpRequest, key: str | None):
        if self.exige_cabecera and request.headers.get("X-SothiX") != "1":
            raise HttpError(403, "Falta la cabecera X-SothiX")
        u = usuario_de(bd(request), key)
        if u is None:
            raise HttpError(401, "Inicia sesión para marcar candidatos")
        return u  # queda en request.auth


CABECERA = Cabecera()
SESION = Sesion()


class Credenciales(Schema):
    usuario: str = Field(min_length=1, max_length=40)
    contrasena: str = Field(min_length=1, max_length=200)


@app.post("/v1/auth/entrar", tags=["sesión"], auth=CABECERA)
def entrar(request: HttpRequest, datos: Credenciales, response: HttpResponse):
    s = bd(request)
    clave = f"{datos.usuario}|{request.META.get('REMOTE_ADDR', '')}"
    if bloqueado(clave):
        raise HttpError(429, "Demasiados intentos. Espera 15 minutos.")
    u = s.scalar(select(AppUser).where(AppUser.username == datos.usuario))
    if u is None or not verificar(datos.contrasena, u.password_hash):
        registrar_fallo(clave)
        raise HttpError(401, "Usuario o contraseña incorrectos")
    token = crear_sesion(s, u)
    response.set_cookie(COOKIE, token, httponly=True, samesite="Strict", max_age=int(DURACION.total_seconds()),
                        secure=False, path="/")  # en producción con HTTPS: secure=True
    return {"usuario": u.username, "nombre": u.display_name}


@app.post("/v1/auth/salir", tags=["sesión"], auth=CABECERA)
def salir(request: HttpRequest, response: HttpResponse):
    cerrar_sesion(bd(request), request.COOKIES.get(COOKIE))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@app.get("/v1/auth/yo", tags=["sesión"], auth=Sesion(exige_cabecera=False))
def yo(request: HttpRequest):
    u: AppUser = request.auth
    return {"usuario": u.username, "nombre": u.display_name}


class Revision(Schema):
    estado: str = Field(pattern="^(pendiente|revisado|descartado)$")
    comentario: str | None = Field(default=None, max_length=500)


@app.post("/v1/candidatos/{cid}/revision", tags=["candidatos"], auth=SESION)
def revisar(request: HttpRequest, cid: int, r: Revision):
    s, u = bd(request), request.auth
    c = s.get(Candidate, cid)
    if c is None:
        raise HttpError(404, "Candidato no encontrado")
    s.add(HumanReview(object_id=c.object_id, user_id=u.id, status=r.estado, note=r.comentario))
    c.status = r.estado
    return {"id": cid, "estado": r.estado, "por": u.display_name}


# ---------- consulta ----------
@app.get("/v1/vocabulario", tags=["panel"])
def vocabulario(request: HttpRequest):
    v = V.vocab()
    return dict(materias=v["materias"], nombre_objeto=v["nombre_objeto"], recortes=v["recortes"], clases=v["clases"],
                metricas=v["metricas"], glosario=v["glosario"], escalas=v["escalas"],
                modelos={k: V.modelo(k) for k in v["modelos"]})


@app.get("/v1/resumen", tags=["panel"])
def resumen(request: HttpRequest):
    s = bd(request)
    return dict(
        objetos=s.scalar(select(func.count(AstroObject.id))) or 0,
        detecciones=s.scalar(select(func.count(Detection.id))) or 0,
        candidatos_pendientes=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "pendiente")) or 0,
        descartados=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "descartado")) or 0,
        revisados=s.scalar(select(func.count(Candidate.id)).where(Candidate.status == "revisado")) or 0,
        ultima_deteccion_mjd=s.scalar(select(func.max(AstroObject.last_mjd))), survey="ZTF y Rubin (vía ALeRCE)",
        por_survey={SURVEYS.get(k, str(k)): n for k, n in s.execute(
            select(AstroObject.survey_id, func.count(AstroObject.id)).group_by(AstroObject.survey_id)).all()})


@app.get("/v1/candidatos", tags=["candidatos"])
def candidatos(request: HttpRequest, estado: str = Query("pendiente", pattern="^(pendiente|revisado|descartado)$"),
               limite: int = Query(50, ge=1, le=400)):
    s = bd(request)
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status == estado).order_by(Candidate.priority.desc()).limit(limite)).all()
    return [_fila_candidato(c, o) for c, o in filas]


@app.get("/v1/candidatos/{cid}", tags=["candidatos"])
def detalle(request: HttpRequest, cid: int):
    s = bd(request)
    c = s.get(Candidate, cid)
    if c is None:
        raise HttpError(404, "Candidato no encontrado")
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


@app.get("/v1/objetos/{oid}/recorte/{tipo}.png", tags=["imágenes"])
def recorte(request: HttpRequest, oid: str, tipo: str):
    s = bd(request)
    if tipo not in KINDS:
        raise HttpError(404, "Tipo de recorte inválido")
    fila = s.execute(select(Stamp.fits_gz, AstroObject.survey_id).join(Detection, Detection.id == Stamp.detection_id)
                     .join(AstroObject, AstroObject.id == Detection.object_id)
                     .where(AstroObject.oid == oid, Stamp.kind == tipo)).first()
    if fila is None:
        raise HttpError(404, "Sin recorte")
    blob, survey_id = fila
    # ZTF: lienzo de 63×63 como siempre; Rubin: su tamaño natural (31×31), ampliado igual a 252 px
    a = (normalizar(leer_fits(blob), *((None, False) if survey_id == 2 else (63, False))) + 1) / 2
    return _png((np.clip(a, 0, 1) * 255).astype("uint8"))


def _png(arr: np.ndarray, lado: int = 252) -> HttpResponse:
    img = Image.fromarray(arr).resize((lado, lado), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png", headers={"Cache-Control": "max-age=3600"})


def _red():
    from sothix.vision import cargar_red
    return cargar_red()


@app.get("/v1/objetos/{oid}/gradcam.png", tags=["imágenes"])
def gradcam_objeto(request: HttpRequest, oid: str):
    """Dónde se fijó la red neuronal (más claro = más atención) sobre la imagen de diferencia."""
    s = bd(request)
    import matplotlib

    from sothix.vision import gradcam
    o = s.scalar(select(AstroObject).where(AstroObject.oid == oid))
    x = tripleta(s, o.id, o.survey_id) if o else None
    if x is None:
        raise HttpError(404, "Sin recortes")
    if o.survey_id == 2:
        from sothix import vision_rubin
        red = vision_rubin.red()
        if red is None:
            raise HttpError(404, "El modelo principal de Rubin no es una red neuronal: no tiene mapa de atención")
    else:
        red = _red()
    cam = gradcam(red, x)
    gris = (x[2] + 1) / 2
    color = matplotlib.colormaps["magma"](cam)[..., :3]
    mezcla = 0.5 * np.stack([gris] * 3, -1) + 0.5 * color
    return _png((np.clip(mezcla, 0, 1) * 255).astype("uint8"))


@app.get("/v1/observatorios", tags=["plan"])
def observatorios(request: HttpRequest):
    s = bd(request)
    return [dict(id=o.id, nombre=o.name, lat=o.lat_deg, lon=o.lon_deg, elevacion_m=o.elevation_m,
                 zona=o.timezone, fuente=o.source_url) for o in s.scalars(select(Observatory))]


@app.get("/v1/plan/{observatorio_id}", tags=["plan"])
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
                items=[dict(candidato_id=c.id, oid=o.oid, inicio_utc=_iso(i.start_utc),
                            fin_utc=_iso(i.end_utc), inicio_local=_hora_local(i.start_utc, obs.timezone),
                            fin_local=_hora_local(i.end_utc, obs.timezone), altitud_deg=i.altitude_deg,
                            sep_luna_deg=i.moon_sep_deg, prioridad=c.priority,
                            clase=V.clase(c.reasoning.get("clase_broker"))["es"]) for i, c, o in items])


@app.get("/v1/modelos", tags=["modelos"])
def modelos(request: HttpRequest):
    s = bd(request)
    out = []
    for m in s.scalars(select(MLModel).order_by(MLModel.id)):
        info = V.modelo(m.name)
        out.append(dict(id=m.id, codigo=m.name, nombre=info["nombre"], que_hace=info["que_hace"],
                        materia=info["materia"], tarea=m.task, linea_base=m.is_baseline,
                        principal=bool((m.params or {}).get("principal")), metricas=m.metrics,
                        entrenado=m.trained_at.isoformat()))
    return out


@app.get("/v1/resultados", tags=["modelos"])
def resultados(request: HttpRequest):
    """Métricas completas guardadas al entrenar (para dibujar las gráficas en la interfaz)."""
    leer = lambda n: json.loads((RES / n).read_text()) if (RES / n).exists() else {}  # noqa: E731
    v, c, r = leer("vision_metricas.json"), leer("curvas_metricas.json"), leer("vision_rubin_metricas.json")
    v.pop("errores_prueba", None)
    r.pop("errores_prueba", None)
    return dict(vision=v, curvas=c, rubin=r)


@app.get("/v1/figuras/{nombre}.png", tags=["modelos"])
def figura(request: HttpRequest, nombre: str):
    f = RES / f"{nombre}.png"
    if "/" in nombre or not f.exists():
        raise HttpError(404, "Figura no disponible")
    return HttpResponse(f.read_bytes(), content_type="image/png")


@app.get("/v1/recorrido", tags=["cómo piensa"])
def recorrido_principal(request: HttpRequest):
    """Los siete pasos que sigue la alerta más prioritaria dentro de SothiX, con su materia."""
    return recorrido(None, bd(request))


@app.get("/v1/recorrido/{cid}", tags=["cómo piensa"])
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


@app.get("/v1/cielo/imagen", tags=["mapa"])
def cielo_imagen(request: HttpRequest, ra: float = Query(..., ge=0, lt=360), dec: float = Query(..., ge=-90, le=90),
                 fov: float = Query(0.1, ge=0.02, le=2)):
    """Imagen real del cielo (DSS2 vía SkyView) alrededor de una posición; se guarda en caché local."""
    from sothix.cielo import CREDITO, SinImagen, imagen
    try:
        datos, cache = imagen(round(ra, 4), round(dec, 4), round(fov, 3))
    except SinImagen as e:
        raise HttpError(503, f"No hay imagen real disponible: {e}") from e
    return HttpResponse(datos, content_type="image/jpeg", headers={"Cache-Control": "max-age=86400", "X-Credito": CREDITO.encode("ascii", "ignore").decode(), "X-Desde-Cache": str(cache)})


@app.get("/v1/cielo/estado", tags=["mapa"])
def cielo_estado(request: HttpRequest):
    """Disponibilidad de las fuentes de imágenes del cielo (para no mostrar una esfera vacía)."""
    from sothix.cielo import CREDITO, estado
    e = estado()
    return dict(e, credito=CREDITO,
                explicacion=None if e["aladin_teselas"] else
                "Los servidores de imágenes del CDS (Estrasburgo) no responden ahora; por eso el visor Aladin no puede dibujar el cielo. Se usan recortes de SkyView (NASA).")


@app.get("/v1/cielo/noche", tags=["mapa"])
def cielo_noche(request: HttpRequest, observatorio_id: int | None = None, lat: float | None = Query(None, ge=-90, le=90),
                lon: float | None = Query(None, ge=-180, le=180), elev: float = Query(0, ge=-500, le=9000),
                ):
    """El cielo en este momento desde un observatorio o una ubicación: cenit, Luna y candidatos observables."""
    s = bd(request)
    from sothix.cielo import noche
    if observatorio_id is not None:
        o = s.get(Observatory, observatorio_id)
        if o is None:
            raise HttpError(404, "Observatorio no encontrado")
        lat, lon, elev, nombre = o.lat_deg, o.lon_deg, o.elevation_m, o.name
    elif lat is not None and lon is not None:
        nombre = "Tu ubicación"
    else:
        raise HttpError(422, "Indica un observatorio o una latitud y longitud")
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status != "descartado").order_by(Candidate.priority.desc()).limit(300)).all()
    puntos = [dict(id=c.id, oid=o2.oid, survey=SURVEYS.get(o2.survey_id), ra=o2.ra_deg, dec=o2.dec_deg,
                   prioridad=c.priority,
                   clase=V.clase(c.reasoning.get("clase_broker"))["es"]) for c, o2 in filas]
    return dict(noche(lat, lon, elev, puntos), nombre=nombre)


@app.get("/v1/cielo", tags=["mapa"])
def cielo(request: HttpRequest, limite: int = Query(300, ge=1, le=1000)):
    s = bd(request)
    en_plan = set(s.scalars(select(PlanItem.candidate_id)).all())
    filas = s.execute(select(Candidate, AstroObject).join(AstroObject, AstroObject.id == Candidate.object_id)
                      .where(Candidate.status != "descartado").order_by(Candidate.priority.desc()).limit(limite)).all()
    return [dict(id=c.id, oid=o.oid, survey=SURVEYS.get(o.survey_id), ra=o.ra_deg, dec=o.dec_deg,
                 prioridad=c.priority, prioridad_frase=V.frase_prioridad(c.priority), clase=V.clase(c.reasoning.get("clase_broker"))["es"],
                 en_plan=c.id in en_plan) for c, o in filas]


@app.get("/v1/reto", tags=["reto"])
def reto(request: HttpRequest, n: int = Query(10, ge=4, le=20), semilla: int | None = None):
    """Recortes del conjunto de PRUEBA (nunca vistos al entrenar): mitad reales y mitad falsos."""
    s = bd(request)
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


@app.post("/v1/candidatos/regenerar", tags=["candidatos"], auth=SESION)
def regenerar(request: HttpRequest):
    return generar_candidatos(bd(request))


@app.get("/v1/vivo", tags=["en vivo"])
def vivo(request: HttpRequest):
    """Métricas reales del momento: peticiones a ALeRCE, esperas, filas, inferencias y estado de la ingesta."""
    from sothix.vivo import metricas
    return metricas()


@app.post("/v1/vivo/ingerir", tags=["en vivo"], auth=CABECERA)
def vivo_ingerir(request: HttpRequest, n: int = Query(6, ge=1, le=10), survey: str = Query("ztf", pattern="^(ztf|rubin)$")):
    """Dispara una ingesta real y pequeña de ZTF o de Rubin (máximo 10 objetos, una cada minuto como mínimo)."""
    from sothix.vivo import lanzar
    ok, msg = lanzar(n, survey)
    if not ok:
        raise HttpError(429, msg)
    return {"ok": True, "mensaje": msg}


@app.get("/v1/vivo/recientes", tags=["en vivo"])
def vivo_recientes(request: HttpRequest, n: int = Query(40, ge=1, le=200)):
    """Los últimos eventos de la bitácora (para no abrir la página con la lista vacía)."""
    s = bd(request)
    from sothix.models import SystemEvent
    from sothix.vivo import _json
    filas = s.scalars(select(SystemEvent).order_by(SystemEvent.id.desc()).limit(n)).all()
    return json.loads(json.dumps([dict(id=e.id, tipo=e.kind, mensaje=e.message, datos=e.data or {}, cuando=_iso(e.created_at))
                                  for e in filas], default=_json))


@app.get("/v1/vivo/eventos", tags=["en vivo"])
def vivo_eventos(request: HttpRequest, desde: int | None = None, max_segundos: float = Query(3600, ge=1, le=3600)):
    """Transmisión de eventos del servidor (SSE) leída de la bitácora real; llega evento por evento."""
    from sothix.vivo import flujo_async
    return StreamingHttpResponse(flujo_async(desde, max_segundos), content_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/v1/galeria", tags=["galería"])
def galeria(request: HttpRequest):
    """Imágenes reales de agujeros negros (fuentes y licencias verificadas) y los AGN/cuásares que SothiX clasifica."""
    s = bd(request)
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


class Pregunta(Schema):
    pregunta: str = Field(min_length=1, max_length=500)
    conversacion: str | None = Field(default=None, max_length=36, pattern="^[0-9a-f-]{8,36}$")


@app.post("/v1/preguntar", tags=["pregúntale"], auth=CABECERA)
def preguntar(request: HttpRequest, p: Pregunta):
    """Agente conversacional: responde solo con la base y los modelos, cita fuentes y guarda la traza."""
    from sothix.agente.respuestas import responder
    return responder(bd(request), p.pregunta, p.conversacion)


@app.get("/v1/preguntar/evaluacion", tags=["pregúntale"])
def preguntar_evaluacion(request: HttpRequest):
    """Exactitud del clasificador de intenciones (Bayes ingenuo) frente a la línea base, en frases de prueba."""
    from sothix.agente.respuestas import metricas
    return metricas()


@app.get("/v1/conversaciones/{cid}", tags=["pregúntale"])
def conversacion(request: HttpRequest, cid: str):
    from sothix.models import ChatTurn
    s = bd(request)
    filas = s.scalars(select(ChatTurn).where(ChatTurn.conversation_id == cid).order_by(ChatTurn.id)).all()
    if not filas:
        raise HttpError(404, "Conversación no encontrada")
    return [dict(pregunta=t.question, respuesta=t.answer, intencion=t.intent, confianza=t.confidence,
                 fuentes=(t.sources or {}).get("fuentes", []), traza=(t.trace or {}).get("pasos", []), cuando=_iso(t.created_at))
            for t in filas]


@app.get("/v1/salud", tags=["panel"])
def salud(request: HttpRequest):
    bd(request).scalar(select(func.count(Observatory.id)))  # prueba la conexión a Oracle
    return {"estado": "ok"}
