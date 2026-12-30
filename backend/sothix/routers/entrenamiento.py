"""Rutas de las fotos de entrenamiento: subir fotos al conjunto de datos y marcar qué cuadritos son cielo.

Todas piden haber iniciado sesión. Al subir una foto se guarda reducida a 1024 px y sin metadatos (se borra el GPS),
y el modelo activo propone qué cuadritos son cielo; la persona corrige y guarda. Esas marcas (tabla
bloque_etiquetado) son las respuestas correctas con las que se entrena y se mide el modelo."""
from __future__ import annotations

import uuid
from datetime import timedelta

from django.db import transaction
from django.db.models import Count
from django.http import HttpRequest, HttpResponse
from django.utils import timezone
from ninja import File, Form, Schema
from ninja.errors import HttpError
from ninja.files import UploadedFile

from sothix.core.config import get_settings
from sothix.routers.analisis import leer_foto
from sothix.services.ia import metadatos, segmentacion
from sothix.utils.auth import LECTURA_CON_SESION, SESION
from sothix.utils.hilos import RouterEnHilos
from sothix_web import datos
from sothix_web import models as m

router = RouterEnHilos(tags=["fotos de entrenamiento"])
ESCENAS = {k for k, _ in m.FotoEntrenamiento.ESCENAS}
CADA_CUANTOS_PRUEBA = 4   # uno de cada 4 grupos de fotos se aparta para la prueba


class Marcas(Schema):
    cielo: list[list[int]]          # filas × columnas con 1 (cielo) o 0 (no es cielo)
    escena: str | None = None


def _ficha(f: m.FotoEntrenamiento, n_bloques: int | None = None) -> dict:
    return dict(id=f.id, archivo=f.archivo, fuente=f.fuente, autor=f.autor, licencia=f.licencia,
                url_origen=f.url_origen, escena=f.escena, grupo=f.grupo, conjunto=f.conjunto, ancho=f.ancho, alto=f.alto,
                fecha_foto=f.fecha_foto.isoformat() if f.fecha_foto else None, rumbo=f.rumbo, altura=f.altura,
                giro=f.giro, revisada=f.revisada.isoformat() if f.revisada else None,
                revisada_por=(f.revisada_por.get_full_name() or f.revisada_por.username) if f.revisada_por else None,
                bloques=n_bloques, imagen=f"/api/v1/entrenamiento/fotos/{f.id}/imagen")


def grupo_de(foto: m.FotoEntrenamiento) -> str:
    """El grupo de una foto: las que se parecen demasiado para estar unas en entrenamiento y otras en prueba. Las del
    equipo se agrupan por noche (de mediodía a mediodía: la foto de las 23:50 y la de las 00:10 son de la misma); las de
    otras personas, por autor."""
    if foto.fuente != "propia":
        return foto.autor or foto.archivo
    return f"propias {timezone.localtime(foto.fecha_foto or timezone.now()) - timedelta(hours=12):%Y-%m-%d}"


def conjunto_del_grupo(foto: m.FotoEntrenamiento) -> str:
    """El conjunto de una foto nueva: el mismo que el resto de su grupo. Si es la primera de su grupo, va a entrenamiento,
    salvo que toque apartarla: el segundo grupo de cada 4 es para la prueba."""
    otras = m.FotoEntrenamiento.objects.filter(fuente=foto.fuente)
    ya = otras.filter(grupo=foto.grupo).values_list("conjunto", flat=True).first()
    grupos = otras.values("grupo").distinct().count()
    return ya or ("prueba" if grupos % CADA_CUANTOS_PRUEBA == 1 else "entrenamiento")


def proponer(foto: m.FotoEntrenamiento, rgb) -> None:
    """Llena bloque_etiquetado con lo que propone el modelo activo (la persona lo revisa después)."""
    cielo = segmentacion.separar(rgb, datos.modelo_activo()).bloques
    m.BloqueEtiquetado.objects.filter(foto=foto).delete()
    m.BloqueEtiquetado.objects.bulk_create([m.BloqueEtiquetado(foto=foto, fila=i, columna=j, clase=int(cielo[i, j]))
                                            for i in range(cielo.shape[0]) for j in range(cielo.shape[1])])


@router.get("/entrenamiento/fotos", summary="Las fotos del conjunto de datos", auth=LECTURA_CON_SESION)
def lista(request: HttpRequest):
    """`revisadas` cuenta las que ya revisó una persona del equipo (columna revisada_por)."""
    fotos = m.FotoEntrenamiento.objects.select_related("revisada_por").annotate(n=Count("bloques")).order_by("-subida")
    por = dict(total=0, revisadas=0, prueba=0, escenas={})
    salida = []
    for f in fotos:
        salida.append(_ficha(f, f.n))
        por["total"] += 1
        por["revisadas"] += f.revisada_por_id is not None
        por["prueba"] += f.conjunto == "prueba"
        por["escenas"][f.escena] = por["escenas"].get(f.escena, 0) + 1
    return dict(resumen=por, fotos=salida)


@router.post("/entrenamiento/fotos", summary="Sube una foto al conjunto de datos", auth=SESION)
def subir(request: HttpRequest, foto: UploadedFile = File(...), escena: str = Form("otra"),
          rumbo: float | None = Form(None), altura: float | None = Form(None), giro: float | None = Form(None)):
    if escena not in ESCENAS:
        raise HttpError(422, f"Escena desconocida: elige una de {sorted(ESCENAS)}.")
    contenido = leer_foto(foto)
    try:
        preparada = metadatos.preparar(contenido)
        md = metadatos.combinar(metadatos.leer_metadatos(contenido))
    except metadatos.FotoInvalida as e:
        raise HttpError(415, str(e)) from e
    archivo = f"propias/{timezone.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}.jpg"
    ruta = get_settings().entrenamiento_dir / archivo
    ruta.parent.mkdir(parents=True, exist_ok=True)
    preparada.imagen.save(ruta, "JPEG", quality=92)  # sin EXIF: el GPS de la foto no se guarda
    with transaction.atomic():
        f = m.FotoEntrenamiento(
            archivo=archivo, fuente="propia", autor=request.user.get_full_name() or request.user.username,
            licencia="Propia del equipo", escena=escena, ancho=preparada.ancho, alto=preparada.alto, fecha_foto=md.fecha,
            rumbo=rumbo, altura=altura, giro=giro, subida_por=request.user)
        f.grupo = grupo_de(f)
        f.conjunto = conjunto_del_grupo(f)
        f.save()
        proponer(f, preparada.rgb)
    return _ficha(f, f.bloques.count())


def _foto(fid: int) -> m.FotoEntrenamiento:
    f = m.FotoEntrenamiento.objects.filter(pk=fid).first()
    if f is None:
        raise HttpError(404, "No existe esa foto.")
    return f


@router.get("/entrenamiento/fotos/{int:fid}", summary="Una foto con sus cuadritos", auth=LECTURA_CON_SESION)
def ficha(request: HttpRequest, fid: int):
    f = _foto(fid)
    filas, cols = segmentacion.rejilla(f.alto, f.ancho)
    cielo = [[0] * cols for _ in range(filas)]
    for i, j, c in f.bloques.values_list("fila", "columna", "clase"):
        if i < filas and j < cols:
            cielo[i][j] = c
    return dict(**_ficha(f, filas * cols), filas=filas, columnas=cols, bloque=segmentacion.BLOQUE, cielo=cielo)


@router.put("/entrenamiento/fotos/{int:fid}/bloques", summary="Guarda las marcas corregidas en la pantalla", auth=SESION)
def guardar_marcas(request: HttpRequest, fid: int, marcas: Marcas):
    f = _foto(fid)
    filas, cols = segmentacion.rejilla(f.alto, f.ancho)
    if len(marcas.cielo) != filas or any(len(r) != cols or any(v not in (0, 1) for v in r) for r in marcas.cielo):
        raise HttpError(422, f"Se esperaban {filas} filas × {cols} columnas de 0 y 1.")
    if marcas.escena is not None and marcas.escena not in ESCENAS:
        raise HttpError(422, "Escena desconocida.")
    with transaction.atomic():
        m.BloqueEtiquetado.objects.filter(foto=f).delete()
        m.BloqueEtiquetado.objects.bulk_create([m.BloqueEtiquetado(foto=f, fila=i, columna=j, clase=v)
                                                for i, r in enumerate(marcas.cielo) for j, v in enumerate(r)])
        f.revisada, f.revisada_por = timezone.now(), request.user
        if marcas.escena:
            f.escena = marcas.escena
        f.save(update_fields=["revisada", "revisada_por", "escena"])
    return dict(ok=True, cielo=sum(map(sum, marcas.cielo)), total=filas * cols)


@router.get("/entrenamiento/fotos/{int:fid}/imagen", summary="La imagen de una foto de entrenamiento",
            auth=LECTURA_CON_SESION)
def imagen(request: HttpRequest, fid: int):
    f = _foto(fid)
    base = get_settings().entrenamiento_dir.resolve()
    ruta = (base / f.archivo).resolve()
    if base not in ruta.parents or not ruta.is_file():  # nunca sale de la carpeta de entrenamiento
        raise HttpError(404, "No encontré el archivo de esa foto.")
    return HttpResponse(ruta.read_bytes(), content_type="image/jpeg")


@router.delete("/entrenamiento/fotos/{int:fid}", summary="Quita una foto del conjunto de datos", auth=SESION)
def borrar(request: HttpRequest, fid: int):
    f = _foto(fid)
    ruta = get_settings().entrenamiento_dir / f.archivo
    f.delete()
    if f.fuente == "propia":
        ruta.unlink(missing_ok=True)
    return dict(ok=True)


@router.post("/entrenamiento/fotos/{int:fid}/proponer", summary="Vuelve a proponer las marcas con el modelo activo",
             auth=SESION)
def volver_a_proponer(request: HttpRequest, fid: int):
    f = _foto(fid)
    ruta = get_settings().entrenamiento_dir / f.archivo
    rgb = metadatos.preparar(ruta.read_bytes()).rgb
    with transaction.atomic():
        proponer(f, rgb)
        f.revisada = f.revisada_por = None
        f.save(update_fields=["revisada", "revisada_por"])
    return ficha(request, fid)

