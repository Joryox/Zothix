"""python manage.py exportar_fotos <carpeta> — copia las fotos de entrenamiento y sus marcas a una carpeta (con
fotos.json), lista para `importar_fotos` en otra computadora o en el servidor."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from django.core.management.base import BaseCommand

from sothix.core.config import get_settings
from sothix.services.ia import segmentacion
from sothix_web import models as m


class Command(BaseCommand):
    help = "Exporta las fotos de entrenamiento y sus marcas a una carpeta (con fotos.json)."

    def add_arguments(self, parser):
        parser.add_argument("carpeta")

    def handle(self, *args, carpeta: str, **opciones):
        destino = Path(carpeta)
        destino.mkdir(parents=True, exist_ok=True)
        origen = get_settings().entrenamiento_dir
        lista = []
        for f in m.FotoEntrenamiento.objects.order_by("archivo"):
            nombre = Path(f.archivo).name
            shutil.copyfile(origen / f.archivo, destino / nombre)
            filas, cols = segmentacion.rejilla(f.alto, f.ancho)
            cielo = [[0] * cols for _ in range(filas)]
            for i, j, c in f.bloques.values_list("fila", "columna", "clase"):
                cielo[i][j] = c
            lista.append(dict(archivo=nombre, fuente=f.fuente, autor=f.autor, licencia=f.licencia,
                              url_origen=f.url_origen, escena=f.escena, conjunto=f.conjunto,
                              cielo=cielo if f.revisada else None))
        (destino / "fotos.json").write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"{len(lista)} fotos exportadas a {destino}"))
