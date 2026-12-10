"""Rutas web de «Mira tu cielo» (Django Ninja). Se montan bajo /v1 en sothix/api.py.

La lógica vive en sothix/services/ia/tu_cielo.py (Python puro); aquí solo se valida la petición, se leen de
Oracle los objetos de SothiX y, si la persona da su permiso, se guarda la observación con el modelo Django
ObservacionCielo.
La foto se lee en memoria y nunca se escribe en disco ni en la base de datos."""
from __future__ import annotations

from datetime import datetime
from functools import lru_cache

import yaml
from django.db.models import Count
from django.http import JsonResponse
from ninja import File, Form
from ninja.errors import HttpError
from ninja.files import UploadedFile

from sothix.services.ia import tu_cielo
from sothix.setup import ruta
from sothix.utils.auth import CABECERA
from sothix.utils.hilos import RouterEnHilos

router = RouterEnHilos(tags=["Mira tu cielo"])  # cada foto se analiza en su propio hilo

MAX_BYTES = 5 * 1024 * 1024
TIPOS = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
TIPOS_HEIC = {"image/heic", "image/heif", "image/heic-sequence", "image/heif-sequence"}


@lru_cache(maxsize=1)
def _agujeros_negros() -> list[dict]:
    """M87* y Sagitario A* con su posición en el cielo (setup/agujeros_negros.yaml)."""
    datos = yaml.safe_load(ruta("agujeros_negros.yaml").read_text(encoding="utf-8"))
    return [dict(nombre=a["objeto"], tipo="agujero negro", ra=float(a["ra"]), dec=float(a["dec"]),
                 prioridad=0.0, galeria=a["id"]) for a in datos["agujeros_negros"]]


def _objetos(request) -> tuple[list[dict], str | None]:
    """Objetos de SothiX con posición: los candidatos no descartados (tabla candidate + astro_object, como
    /cielo/noche) y los agujeros negros de setup/agujeros_negros.yaml. Si Oracle no responde, sigue solo con ellos."""
    from sqlalchemy import select
    from sqlalchemy.exc import SQLAlchemyError

    from sothix.models import AstroObject, Candidate
    from sothix.services import vocabulario as V
    from sothix_web.middleware import bd

    objetos = [dict(o) for o in _agujeros_negros()]
    s = bd(request)
    try:
        filas = s.execute(select(Candidate.id, Candidate.priority, Candidate.reasoning, AstroObject.oid,
                                 AstroObject.ra_deg, AstroObject.dec_deg)
                          .join(AstroObject, AstroObject.id == Candidate.object_id)
                          .where(Candidate.status != "descartado")
                          .order_by(Candidate.priority.desc()).limit(300)).all()
    except SQLAlchemyError:
        s.rollback()
        return objetos, "No pude leer los candidatos de la base de datos; se muestran solo los agujeros negros."
    for cid, prioridad, razon, oid, ra, dec in filas:
        objetos.append(dict(id=cid, nombre=oid, tipo=V.clase((razon or {}).get("clase_broker"))["es"],
                            ra=float(ra), dec=float(dec), prioridad=float(prioridad)))
    return objetos, None


def _guardar(r: dict) -> dict:
    """Guarda la observación (nunca la foto) con el lugar redondeado a 2 decimales: unos 1.1 km."""
    from sothix_web.models import ObservacionCielo

    if not r["oscuridad"]["aplica"]:
        return dict(ok=False, motivo="De día no se guarda: el registro es de la calidad del cielo nocturno.")
    md, cielo, foto, osc = r["metadatos"], r["cielo"], r["foto"], r["oscuridad"]
    o = ObservacionCielo.objects.create(
        fecha_foto=datetime.fromisoformat(md["fecha"]), lat=round(md["lat"], 2), lon=round(md["lon"], 2),
        origen=md["origen"], fase=cielo["fase"], sol_alt=cielo["sol"]["alt"], luna_alt=cielo["luna"]["alt"],
        luna_iluminada=cielo["luna"]["iluminacion"], estrellas=foto["n_estrellas"], brillo_fondo=foto["brillo_fondo"],
        indice_oscuridad=osc["indice"], categoria=osc["categoria"], coincide=osc["coincide"],
        constelaciones=[c["nombre"] for c in cielo["constelaciones"]][:20])
    return dict(ok=True, id=o.id, lat=o.lat, lon=o.lon)


@router.post("/tu-cielo", summary="Analiza una foto del cielo", auth=CABECERA)
def analizar_foto(request, foto: UploadedFile = File(...), fecha: str | None = Form(None),
                  lat: float | None = Form(None), lon: float | None = Form(None), lugar: str | None = Form(None),
                  rumbo: float | None = Form(None), altura: float | None = Form(None), guardar: bool = Form(False)):
    """Sube una foto (JPEG, PNG o WebP, máximo 5 MB). Si no trae fecha o lugar en sus metadatos, responde 422 con
    `faltan` y se vuelve a enviar con `fecha` (hora local, AAAA-MM-DDThh:mm) y `lugar` (de /tu-cielo/lugares) o
    `lat` y `lon`. `rumbo` (0–360°, opcional) es hacia dónde apuntaba la cámara según la brújula del celular y `altura` (−90 a 90°, opcional) qué tan arriba: 0° horizonte, 90° cenit; con ambos se calcula qué cae dentro de la foto. Con `guardar=true` (consentimiento) registra la observación sin la foto."""
    if foto.size is not None and foto.size > MAX_BYTES:
        raise HttpError(413, "La foto pesa más de 5 MB: redúcela o envía una más pequeña.")
    tipo = (foto.content_type or "").lower()
    if tipo in TIPOS_HEIC:
        raise HttpError(415, "Las fotos HEIC (iPhone) no se pueden leer aquí: convierte la foto a JPEG.")
    if tipo not in TIPOS and tipo not in {"", "application/octet-stream"}:
        raise HttpError(415, "Tipo de archivo no soportado: sube una foto JPEG, PNG o WebP.")
    contenido = foto.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise HttpError(413, "La foto pesa más de 5 MB: redúcela o envía una más pequeña.")

    zona, alt_m = None, None
    if lugar:
        lg = tu_cielo.lugar(lugar)
        if lg is None:
            return JsonResponse({"detail": f"No conozco el lugar «{lugar}».", "faltan": ["lugar"]}, status=422)
        lat, lon, alt_m, zona = lg["lat"], lg["lon"], lg["elev"], lg["zona"]
    if (lat is None) != (lon is None):
        return JsonResponse({"detail": "Envía latitud y longitud juntas.", "faltan": ["lugar"]}, status=422)
    if lat is not None and not (-90 <= lat <= 90 and -180 <= lon <= 180):
        return JsonResponse({"detail": "Latitud o longitud fuera de rango.", "faltan": ["lugar"]}, status=422)
    if rumbo is not None and not 0 <= rumbo <= 360:
        return JsonResponse({"detail": "El rumbo debe estar entre 0 y 360 grados.", "faltan": []}, status=422)
    if altura is not None and not -90 <= altura <= 90:
        return JsonResponse({"detail": "La altura debe estar entre −90 y 90 grados.", "faltan": []}, status=422)
    fecha_dt = None
    if fecha:
        try:
            fecha_dt = datetime.fromisoformat(fecha.strip())
        except ValueError:
            return JsonResponse({"detail": "La fecha debe tener el formato AAAA-MM-DDThh:mm.", "faltan": ["fecha"]},
                                status=422)

    objetos, aviso = _objetos(request)
    try:
        r = tu_cielo.analizar(contenido, fecha=fecha_dt, lat=lat, lon=lon, objetos=objetos, alt_m=alt_m, zona=zona,
                              rumbo=rumbo, altura=altura)
    except tu_cielo.FotoInvalida as e:
        raise HttpError(415, str(e)) from e
    except tu_cielo.NoEsCielo as e:
        return JsonResponse({"no_es_cielo": True, "detail": "Esto no parece el cielo: apunta tu cámara hacia arriba.",
                             "razones": e.razones, "medidas": e.medidas}, status=422)
    except tu_cielo.FaltanDatos as e:
        nombres = {"fecha": "la fecha y la hora", "lugar": "el lugar"}
        return JsonResponse({"detail": "La foto no trae " + " ni ".join(nombres[f] for f in e.faltan)
                             + " en sus metadatos. Escríbelos para continuar.", "faltan": e.faltan,
                             "metadatos": e.metadatos.como_dict() if e.metadatos else None}, status=422)
    r["aviso_objetos"] = aviso
    r["guardada"] = _guardar(r) if guardar else None
    return r


@router.get("/tu-cielo/lugares", summary="Lugares de México para cuando la foto no trae GPS")
def lugares(request):
    return tu_cielo.lugares()


@router.get("/tu-cielo/observaciones", summary="Cielos de México: observaciones ciudadanas guardadas")
def observaciones(request, n: int = 50):
    """Las últimas `n` observaciones (lugar redondeado a ~1 km, sin fotos) y cuántas hay de cada categoría."""
    from sothix_web.models import ObservacionCielo

    n = max(1, min(int(n), 200))
    qs = ObservacionCielo.objects.all()
    por_categoria = {f["categoria"]: f["n"] for f in qs.values("categoria").annotate(n=Count("id")).order_by()}
    ultimas = [dict(id=o.id, creada=o.creada.isoformat(), fecha_foto=o.fecha_foto.isoformat(), lat=o.lat, lon=o.lon,
                    fase=o.fase, estrellas=o.estrellas, brillo_fondo=o.brillo_fondo,
                    indice_oscuridad=o.indice_oscuridad, categoria=o.categoria, coincide=o.coincide,
                    constelaciones=o.constelaciones)
               for o in qs.order_by("-creada")[:n]]
    return dict(total=sum(por_categoria.values()), por_categoria=por_categoria, observaciones=ultimas)
