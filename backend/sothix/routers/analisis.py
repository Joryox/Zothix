"""Rutas del análisis de una fotografía del cielo nocturno (los 6 pasos de sothix/services/ia/analisis.py).

Aquí solo se valida la petición, se le pasan a la inteligencia el catálogo, el modelo y las fichas leídos de Oracle
(sothix_web/datos.py) y se guarda el resultado en las tablas analisis, estrella_reconocida, constelacion_reconocida,
cuerpo_reconocido y recomendacion.
La foto se lee en memoria y nunca se escribe en disco ni en la base de datos."""
from __future__ import annotations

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
from sothix.utils.peticion import fecha_pedida, lugar_pedido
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


def _guardar(reg: dict, request: HttpRequest, modelo_id: int | None, compartir_lugar: bool) -> dict:
    """Guarda el resultado (nunca la foto) y devuelve qué quedó en cada tabla. El lugar solo se guarda con permiso y
    redondeado a 0.1° (unos 11 km)."""
    con_lugar = compartir_lugar and reg["lat"] is not None
    campos = {k: reg[k] for k in ("fecha_foto", "origen", "rumbo", "altura", "giro", "ancho", "alto", "fraccion_cielo",
                                  "estrellas_detectadas", "estrellas_reconocidas", "reconocida", "modo", "centro_ra",
                                  "centro_dec", "angulo_norte", "campo_ancho", "campo_alto", "error_px",
                                  "confianza_log10", "indice_calidad", "calidad")}
    usuario = request.user if request.user.is_authenticated else None
    filas = {
        m.EstrellaReconocida: [dict(estrella_id=e["hip"], x=e["x"], y=e["y"], error_px=e["error_px"])
                               for e in reg["estrellas"]],
        m.ConstelacionReconocida: [dict(constelacion_id=c["abreviatura"], estrellas=c["estrellas"])
                                   for c in reg["constelaciones"]],
        m.CuerpoReconocido: [dict(cuerpo=c["nombre"], x=c["x"], y=c["y"], visto=c["visto"], certeza=c["certeza"],
                                  separacion=c["separacion"]) for c in reg["cuerpos"]],
        m.Recomendacion: [dict(x, orden=n) for n, x in enumerate(reg["recomendaciones"], 1)],
    }
    with transaction.atomic():
        a = m.Analisis.objects.create(**campos, usuario=usuario, modelo_id=modelo_id,
                                      lat=round(reg["lat"], 1) if con_lugar else None,
                                      lon=round(reg["lon"], 1) if con_lugar else None,
                                      segundos=reg["segundos"])
        for tabla, lista in filas.items():
            tabla.objects.bulk_create([tabla(analisis=a, **fila) for fila in lista])
    tablas = [(m.Analisis, 1), *((tabla, len(lista)) for tabla, lista in filas.items() if lista)]
    return dict(id=a.id, foto=False, lugar=con_lugar,
                tablas=[dict(tabla=tabla._meta.db_table, filas=n) for tabla, n in tablas])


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
    sitio, momento = lugar_pedido(lugar, lat, lon), fecha_pedida(fecha)
    for nombre, valor, minimo, maximo in (("rumbo", rumbo, 0, 360), ("altura", altura, -90, 90),
                                          ("giro", giro, -180, 180), ("campo", campo, 5, 150)):
        if valor is not None and not minimo <= valor <= maximo:
            raise HttpError(422, f"«{nombre}» debe estar entre {minimo} y {maximo}.")
    modelo = datos.modelo_activo()
    try:
        r = srv.analizar(contenido, datos.catalogo(), modelo, fecha=momento, lat=sitio["lat"], lon=sitio["lon"],
                         alt_m=sitio["alt_m"], zona=sitio["zona"], rumbo=rumbo, altura=altura, giro=giro, campo=campo,
                         lugar=sitio["nombre"], fichas=datos.fichas())
    except metadatos.FotoInvalida as e:
        raise HttpError(415, str(e)) from e
    guardado = _guardar(r.registro, request, modelo.id, compartir_lugar)
    return r.respuesta | dict(id=guardado["id"], guardado=guardado)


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
    recomendaciones = list(a.recomendaciones.values("nombre", "tipo", "puntaje", "regla", "porque"))
    campos = {f.name: getattr(a, f.attname) for f in m.Analisis._meta.fields if f.name not in ("usuario",)}
    campos["creado"] = a.creado.isoformat()
    campos["fecha_foto"] = a.fecha_foto.isoformat() if a.fecha_foto else None
    return dict(**campos, estrellas=estrellas, constelaciones=constelaciones, cuerpos=cuerpos,
                recomendaciones=recomendaciones)


@router.get("/lugares", summary="Ciudades de México para cuando la foto no trae GPS")
def lugares(request: HttpRequest):
    return metadatos.lugares()
