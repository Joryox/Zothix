"""Rutas del catálogo: las estrellas, las constelaciones y sus líneas, leídas de Oracle (para el planetario y la
pantalla «Cómo funciona»)."""
from __future__ import annotations

from functools import lru_cache

from django.http import HttpRequest

from sothix.utils.hilos import RouterEnHilos
from sothix_web import models as m

router = RouterEnHilos(tags=["catálogo"])


@lru_cache(maxsize=4)
def _catalogo(magnitud: float) -> dict:
    estrellas = [dict(hip=e["hip"], ra=round(e["ra"], 4), dec=round(e["dec"], 4), magnitud=e["magnitud"],
                      color_bv=e["color_bv"], nombre=e["nombre"], constelacion=e["constelacion_id"])
                 for e in m.Estrella.objects.filter(magnitud__lte=magnitud).values(
                     "hip", "ra", "dec", "magnitud", "color_bv", "nombre", "constelacion_id")]
    constelaciones = list(m.Constelacion.objects.values("abreviatura", "nombre", "nombre_latin", "ra_etiqueta",
                                                         "dec_etiqueta", "rango"))
    lineas = [[c, a, b] for c, a, b in m.LineaConstelacion.objects.values_list(
        "constelacion_id", "estrella_inicio_id", "estrella_fin_id")]
    return dict(estrellas=estrellas, constelaciones=constelaciones, lineas=lineas)


@router.get("/catalogo", summary="Estrellas hasta una magnitud, constelaciones y líneas")
def catalogo(request: HttpRequest, magnitud: float = 5.0):
    """Las líneas van como [constelación, HIP de inicio, HIP de fin]; las estrellas de las líneas siempre vienen,
    aunque sean más débiles que `magnitud` (de 2 a 6.5)."""
    datos = _catalogo(round(max(2.0, min(6.5, magnitud)), 1))
    hips = {e["hip"] for e in datos["estrellas"]}
    faltan = {h for _, a, b in datos["lineas"] for h in (a, b)} - hips
    extra = [dict(hip=e["hip"], ra=round(e["ra"], 4), dec=round(e["dec"], 4), magnitud=e["magnitud"],
                  color_bv=e["color_bv"], nombre=e["nombre"], constelacion=e["constelacion_id"])
             for e in m.Estrella.objects.filter(hip__in=faltan).values(
                 "hip", "ra", "dec", "magnitud", "color_bv", "nombre", "constelacion_id")] if faltan else []
    return dict(datos, estrellas=datos["estrellas"] + extra)


@router.get("/catalogo/resumen", summary="Cuántas estrellas, constelaciones y líneas hay en Oracle")
def resumen(request: HttpRequest):
    return dict(estrellas=m.Estrella.objects.count(), constelaciones=m.Constelacion.objects.count(),
                lineas=m.LineaConstelacion.objects.count(),
                con_nombre=m.Estrella.objects.exclude(nombre__isnull=True).exclude(nombre="").count())
