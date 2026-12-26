"""python manage.py exportar_modelos <archivo.zip> — guarda en un archivo los modelos que separan el cielo (el más
reciente de cada tipo, con sus métricas y sus parámetros), listo para `importar_modelos` en el servidor.

Así el servidor usa exactamente el modelo que se midió en la computadora, y las cifras del documento coinciden con
las de «Cómo funciona» en línea sin volver a entrenar. El archivo trae modelos.json (los datos de cada uno) y un .bin
por modelo con sus parámetros, los mismos bytes de la columna modelo.parametros."""
from __future__ import annotations

import json
import zipfile

from django.core.management.base import BaseCommand, CommandError

from sothix_web import models as m

CAMPOS = ("tipo", "version", "exactitud", "iou", "precision", "sensibilidad", "fotos_entrenamiento", "fotos_prueba",
          "metricas", "activo")


def mas_recientes() -> list[m.Modelo]:
    """Los mismos que muestra GET /api/v1/modelos: el activo y, de cada otro tipo, el más reciente."""
    vistos, salida = set(), []
    for x in m.Modelo.objects.order_by("-activo", "-creado"):
        if x.tipo not in vistos:
            vistos.add(x.tipo)
            salida.append(x)
    return salida


class Command(BaseCommand):
    help = "Exporta los modelos entrenados a un archivo .zip (para importar_modelos en el servidor)."

    def add_arguments(self, parser):
        parser.add_argument("archivo")

    def handle(self, *args, archivo: str, **opciones):
        modelos = mas_recientes()
        if not modelos:
            raise CommandError("No hay modelos entrenados (python manage.py entrenar_segmentacion).")
        lista = []
        with zipfile.ZipFile(archivo, "w", zipfile.ZIP_DEFLATED) as z:
            for x in modelos:
                fila = {c: getattr(x, c) for c in CAMPOS} | {"creado": x.creado.isoformat(), "parametros": None}
                if x.parametros:
                    fila["parametros"] = f"{x.tipo}_v{x.version}.bin"
                    z.writestr(fila["parametros"], bytes(x.parametros))
                lista.append(fila)
            z.writestr("modelos.json", json.dumps(lista, ensure_ascii=False, indent=1))
        for x in modelos:
            self.stdout.write(f"  {x}{'  ← activo' if x.activo else ''}")
        self.stdout.write(self.style.SUCCESS(f"{len(modelos)} modelos exportados a {archivo}"))
