"""Rutas de imágenes PNG de un objeto: sus recortes del telescopio y el mapa de atención de la red (Grad-CAM)."""
from __future__ import annotations

import io

import numpy as np
from django.http import HttpRequest, HttpResponse
from ninja.errors import HttpError
from PIL import Image
from sqlalchemy import select

from sothix.models import AstroObject, Detection, Stamp
from sothix.services.ia.datos import KINDS, leer_fits, normalizar, tripleta
from sothix.utils.hilos import RouterEnHilos
from sothix_web.middleware import bd

router = RouterEnHilos()


def _png(arr: np.ndarray, lado: int = 252) -> HttpResponse:
    img = Image.fromarray(arr).resize((lado, lado), Image.NEAREST)
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return HttpResponse(buf.getvalue(), content_type="image/png", headers={"Cache-Control": "max-age=3600"})


def _red():
    from sothix.services.ia.vision import cargar_red
    return cargar_red()


@router.get("/objetos/{oid}/recorte/{tipo}.png", tags=["imágenes"])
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


@router.get("/objetos/{oid}/gradcam.png", tags=["imágenes"])
def gradcam_objeto(request: HttpRequest, oid: str):
    """Dónde se fijó la red neuronal (más claro = más atención) sobre la imagen de diferencia."""
    s = bd(request)
    import matplotlib

    from sothix.services.ia.vision import gradcam
    o = s.scalar(select(AstroObject).where(AstroObject.oid == oid))
    x = tripleta(s, o.id, o.survey_id) if o else None
    if x is None:
        raise HttpError(404, "Sin recortes")
    if o.survey_id == 2:
        from sothix.services.ia import vision_rubin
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
