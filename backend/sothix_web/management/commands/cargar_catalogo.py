"""python manage.py cargar_catalogo — carga a Oracle las 5 044 estrellas, las 88 constelaciones y sus 741 líneas.

Lee los CSV de backend/sothix/setup/catalogo (hechos con scripts/construir_catalogo.py a partir del atlas abierto
d3-celestial, licencia BSD-3). Se puede repetir: crea lo que falta, actualiza lo que cambió y rehace las líneas."""
from __future__ import annotations

import csv

from django.core.management.base import BaseCommand
from django.db import transaction

from sothix.services.ia.catalogo import CARPETA
from sothix_web import models as m


def _filas(nombre: str) -> list[dict]:
    with (CARPETA / nombre).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _numero(v: str) -> float | None:
    return float(v) if v not in ("", None) else None


class Command(BaseCommand):
    help = "Carga el catálogo de estrellas, constelaciones y líneas a Oracle (se puede repetir)."

    @transaction.atomic
    def handle(self, *args, **opciones):
        constelaciones = [m.Constelacion(abreviatura=c["abreviatura"], nombre=c["nombre"], nombre_latin=c["nombre_latin"],
                                         ra_etiqueta=float(c["ra_etiqueta"]), dec_etiqueta=float(c["dec_etiqueta"]),
                                         rango=int(c["rango"])) for c in _filas("constelaciones.csv")]
        estrellas = [m.Estrella(hip=int(e["hip"]), ra=float(e["ra"]), dec=float(e["dec"]), magnitud=float(e["magnitud"]),
                                color_bv=_numero(e["color_bv"]), constelacion_id=e["constelacion"],
                                designacion=e["designacion"] or None, nombre=e["nombre"] or None)
                     for e in _filas("estrellas.csv")]
        for modelo, filas, campos in ((m.Constelacion, constelaciones,
                                       ["nombre", "nombre_latin", "ra_etiqueta", "dec_etiqueta", "rango"]),
                                      (m.Estrella, estrellas,
                                       ["ra", "dec", "magnitud", "color_bv", "constelacion", "designacion", "nombre"])):
            existentes = set(modelo.objects.values_list("pk", flat=True))
            nuevas = [f for f in filas if f.pk not in existentes]
            viejas = [f for f in filas if f.pk in existentes]
            modelo.objects.bulk_create(nuevas, batch_size=1000)
            modelo.objects.bulk_update(viejas, campos, batch_size=500)
            self.stdout.write(f"{modelo._meta.db_table}: {len(nuevas)} nuevas, {len(viejas)} actualizadas")
        m.LineaConstelacion.objects.all().delete()
        lineas = [m.LineaConstelacion(constelacion_id=x["constelacion"], estrella_inicio_id=int(x["hip_inicio"]),
                                      estrella_fin_id=int(x["hip_fin"])) for x in _filas("lineas.csv")]
        m.LineaConstelacion.objects.bulk_create(lineas, batch_size=1000)
        self.stdout.write(self.style.SUCCESS(
            f"Catálogo en Oracle: {m.Estrella.objects.count()} estrellas, {m.Constelacion.objects.count()} "
            f"constelaciones y {m.LineaConstelacion.objects.count()} líneas."))
