"""Rutas del análisis de una fotografía del cielo nocturno (los 5 pasos de sothix/services/ia/analisis.py).

Aquí solo se valida la petición, se le pasan a la inteligencia el catálogo y el modelo leídos de Oracle
(sothix_web/datos.py) y se guarda el resultado en las tablas analisis, estrella_reconocida, constelacion_reconocida y
cuerpo_reconocido.
La foto se lee en memoria y nunca se escribe en disco ni en la base de datos."""
from __future__ import annotations

from datetime import datetime

from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpRequest
from ninja import File, Form
from ninja.errors import HttpError
from ninja.files import UploadedFile

from sothix.core.seguridad import demasiadas_fotos
from sothix.services.ia import analisis as srv
from sothix.services.ia import metadatos
from sothix.utils.auth import CABECERA
from sothix.utils.hilos import RouterEnHilos
from sothix_web import datos
from sothix_web import models as m

router = RouterEnHilos(tags=["análisis"])  # cada foto se analiza en su propio hilo

MAX_BYTES = 15 * 1024 * 1024
TIPOS = {"image/jpeg", "image/jpg", "image/png", "image/webp", "", "application/octet-stream"}


def leer_foto(foto: UploadedFile) -> bytes:
    """Valida tamaño y tipo y devuelve los bytes (también la usan las fotos de entrenamiento)."""
    if foto.size is not None and foto.size > MAX_BYTES:
        raise HttpError(413, "La foto pesa más de 15 MB.")
    tipo = (foto.content_type or "").lower()
    if tipo.startswith("image/hei"):
        raise HttpError(415, "Las fotos HEIC (iPhone) no se pueden leer aquí. En el iPhone: Ajustes → Cámara → "
                             "Formatos → Más compatible.")
    if tipo not in TIPOS:
        raise HttpError(415, "Tipo de archivo no soportado: sube una foto JPEG, PNG o WebP.")
    contenido = foto.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise HttpError(413, "La foto pesa más de 15 MB.")
    return contenido


def _guardar(reg: dict, request: HttpRequest, modelo_id: int | None, compartir_lugar: bool) -> m.Analisis:
    """Guarda el resultado (nunca la foto). El lugar solo con permiso y redondeado a 0.1° (unos 11 km)."""
    con_lugar = compartir_lugar and reg["lat"] is not None
    campos = {k: reg[k] for k in ("fecha_foto", "origen", "rumbo", "altura", "giro", "ancho", "alto", "fraccion_cielo",
                                  "estrellas_detectadas", "estrellas_reconocidas", "reconocida", "modo", "centro_ra",
                                  "centro_dec", "angulo_norte", "campo_ancho", "campo_alto", "error_px",
                                  "confianza_log10", "indice_calidad", "calidad")}
    usuario = request.user if request.user.is_authenticated else None
    with transaction.atomic():
        a = m.Analisis.objects.create(**campos, usuario=usuario, modelo_id=modelo_id,
                                      lat=round(reg["lat"], 1) if con_lugar else None,
                                      lon=round(reg["lon"], 1) if con_lugar else None,
                                      segundos=reg.get("segundos", 0.0))
        m.EstrellaReconocida.objects.bulk_create([
            m.EstrellaReconocida(analisis=a, estrella_id=e["hip"], x=e["x"], y=e["y"], error_px=e["error_px"])
            for e in reg["estrellas"]])
        m.ConstelacionReconocida.objects.bulk_create([
            m.ConstelacionReconocida(analisis=a, constelacion_id=c["abreviatura"], estrellas=c["estrellas"])
            for c in reg["constelaciones"]])
        m.CuerpoReconocido.objects.bulk_create([
            m.CuerpoReconocido(analisis=a, cuerpo=c["nombre"], x=c["x"], y=c["y"], visto=c["visto"],
                               certeza=c["certeza"], separacion=c["separacion"]) for c in reg["cuerpos"]])
    return a


@router.post("/analisis", summary="Analiza una fotografía del cielo nocturno", auth=CABECERA)
def analizar(request: HttpRequest, foto: UploadedFile = File(...), fecha: str | None = Form(None),
             lat: float | None = Form(None), lon: float | None = Form(None), lugar: str | None = Form(None),
             rumbo: float | None = Form(None), altura: float | None = Form(None), giro: float | None = Form(None),
             campo: float | None = Form(None), compartir_lugar: bool = Form(False)):
    """Sube una foto (JPEG, PNG o WebP, hasta 15 MB). Todo lo demás es opcional y manda sobre los datos de la foto:
    `fecha` (hora local, AAAA-MM-DDThh:mm), el lugar (`lugar` de /lugares, o `lat` y `lon`), los sensores del
    celular (`rumbo` 0–360°, `altura` −90 a 90°, `giro` −180 a 180°) y `campo` (grados del lado largo).
    Con `compartir_lugar=true` se guarda el lugar redondeado a 0.1°."""
    if demasiadas_fotos(request.META.get("REMOTE_ADDR", "")):
        raise HttpError(429, "Hay muchas fotos en espera. Intenta otra vez en un minuto.")
    contenido = leer_foto(foto)
    zona, alt_m = None, None
    if lugar:
        lg = metadatos.lugar(lugar)
        if lg is None:
            raise HttpError(422, f"No conozco el lugar «{lugar}».")
        lat, lon, alt_m, zona = lg["lat"], lg["lon"], lg["elev"], lg["zona"]
    if (lat is None) != (lon is None):
        raise HttpError(422, "Envía la latitud y la longitud juntas.")
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise HttpError(422, "Latitud o longitud fuera de rango.")
    for nombre, valor, minimo, maximo in (("rumbo", rumbo, 0, 360), ("altura", altura, -90, 90),
                                          ("giro", giro, -180, 180), ("campo", campo, 5, 150)):
        if valor is not None and not minimo <= valor <= maximo:
            raise HttpError(422, f"«{nombre}» debe estar entre {minimo} y {maximo}.")
    fecha_dt = None
    if fecha:
        try:
            fecha_dt = datetime.fromisoformat(fecha.strip())
        except ValueError as e:
            raise HttpError(422, "La fecha debe tener el formato AAAA-MM-DDThh:mm.") from e
    modelo = datos.modelo_activo()
    try:
        r = srv.analizar(contenido, datos.catalogo(), modelo, fecha=fecha_dt, lat=lat, lon=lon, alt_m=alt_m,
                         zona=zona, rumbo=rumbo, altura=altura, giro=giro, campo=campo)
    except metadatos.FotoInvalida as e:
        raise HttpError(415, str(e)) from e
    r.respuesta["id"] = _guardar(r.registro, request, modelo.id, compartir_lugar).id
    return r.respuesta


@router.get("/analisis", summary="Los últimos análisis y el resumen de todos")
def ultimos(request: HttpRequest, n: int = 20):
    """Sin lugares ni fotos: cuántos hay, cuántos se reconocieron y los últimos `n` (máximo 100)."""
    n = max(1, min(int(n), 100))
    totales = m.Analisis.objects.aggregate(total=Count("id"), reconocidos=Count("id", filter=Q(reconocida=True)))
    filas = list(m.Analisis.objects.order_by("-creado")[:n])
    nombres = {}
    for c in m.ConstelacionReconocida.objects.filter(analisis__in=filas).select_related("constelacion") \
            .order_by("-estrellas"):
        nombres.setdefault(c.analisis_id, []).append(c.constelacion.nombre)
    return dict(**totales, analisis=[dict(id=a.id, creado=a.creado.isoformat(), modo=a.modo, reconocida=a.reconocida,
                                          estrellas_reconocidas=a.estrellas_reconocidas,
                                          constelaciones=nombres.get(a.id, [])[:4], calidad=a.calidad,
                                          segundos=a.segundos) for a in filas])


@router.get("/analisis/{int:aid}", summary="Lo que se guardó de un análisis")
def detalle(request: HttpRequest, aid: int):
    a = m.Analisis.objects.filter(pk=aid).first()
    if a is None:
        raise HttpError(404, "No existe ese análisis.")
    estrellas = [dict(hip=e.estrella_id, nombre=str(e.estrella), x=e.x, y=e.y, error_px=e.error_px)
                 for e in a.estrellas.select_related("estrella")]
    constelaciones = [dict(abreviatura=c.constelacion_id, nombre=c.constelacion.nombre, estrellas=c.estrellas)
                      for c in a.constelaciones.select_related("constelacion")]
    cuerpos = list(a.cuerpos.values("cuerpo", "x", "y", "visto", "certeza", "separacion"))
    campos = {f.name: getattr(a, f.attname) for f in m.Analisis._meta.fields if f.name not in ("usuario",)}
    campos["creado"] = a.creado.isoformat()
    campos["fecha_foto"] = a.fecha_foto.isoformat() if a.fecha_foto else None
    return dict(**campos, estrellas=estrellas, constelaciones=constelaciones, cuerpos=cuerpos)


@router.get("/lugares", summary="Ciudades de México para cuando la foto no trae GPS")
def lugares(request: HttpRequest):
    return metadatos.lugares()
