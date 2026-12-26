"""python manage.py exportar_fotos <carpeta> — copia las fotos de entrenamiento y sus marcas a una carpeta (con
fotos.json), lista para `importar_fotos` en otra computadora o en el servidor.

Con --solo-marcas no copia ninguna foto: en el fotos.json que ya tiene la carpeta pone las marcas de la base. Así, lo que
el equipo corrige en la pantalla «Fotos de entrenamiento» llega a fotos_entrenamiento/wikimedia (que sí está en git) sin
mezclar ahí las fotos propias."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from sothix.core.config import get_settings
from sothix.services.ia import segmentacion
from sothix_web import models as m


def _marcas(f: m.FotoEntrenamiento) -> dict:
    """Lo que puede cambiar al revisar una foto: su escena, su grupo, su conjunto y sus cuadritos."""
    filas, cols = segmentacion.rejilla(f.alto, f.ancho)
    cielo = [[0] * cols for _ in range(filas)]
    for i, j, c in f.bloques.values_list("fila", "columna", "clase"):
        cielo[i][j] = c
    return dict(escena=f.escena, grupo=f.grupo, conjunto=f.conjunto, cielo=cielo if f.revisada else None)


class Command(BaseCommand):
    help = "Exporta las fotos de entrenamiento y sus marcas a una carpeta (con fotos.json)."

    def add_arguments(self, parser):
        parser.add_argument("carpeta")
        parser.add_argument("--solo-marcas", action="store_true",
                            help="no copia fotos: actualiza las marcas del fotos.json que ya está en la carpeta")

    def handle(self, *args, carpeta: str, solo_marcas: bool, **opciones):
        destino = Path(carpeta)
        ruta = destino / "fotos.json"
        fotos = m.FotoEntrenamiento.objects.order_by("archivo")
        if solo_marcas:
            if not ruta.is_file():
                raise CommandError(f"No existe {ruta}")
            lista = json.loads(ruta.read_text(encoding="utf-8"))
            en_base = {(f.fuente, Path(f.archivo).name): f for f in fotos}
            cambiadas = 0
            for x in lista:
                if f := en_base.get((x["fuente"], x["archivo"])):
                    antes = dict(x)
                    x.update(_marcas(f))
                    cambiadas += x != antes
            mensaje = f"{cambiadas} de {len(lista)} fotos cambiaron en {ruta}"
        else:
            destino.mkdir(parents=True, exist_ok=True)
            origen, lista = get_settings().entrenamiento_dir, []
            for f in fotos:
                nombre = Path(f.archivo).name
                shutil.copyfile(origen / f.archivo, destino / nombre)
                lista.append(dict(archivo=nombre, fuente=f.fuente, autor=f.autor, licencia=f.licencia,
                                  url_origen=f.url_origen, **_marcas(f)))
            mensaje = f"{len(lista)} fotos exportadas a {destino}"
        ruta.write_text(json.dumps(lista, ensure_ascii=False, indent=1), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(mensaje))
