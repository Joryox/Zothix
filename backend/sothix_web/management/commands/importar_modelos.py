"""python manage.py importar_modelos <archivo.zip | -> — carga a Oracle los modelos que guardó `exportar_modelos` y
activa el mismo que estaba activo. Con «-» lee el archivo de la entrada estándar (así lo manda
«scripts/desplegar.sh modelos» por ssh, sin dejar copias en el servidor).

Se puede repetir: un modelo con el mismo tipo y la misma versión se actualiza en lugar de duplicarse, y conserva su
fecha de entrenamiento original."""
from __future__ import annotations

import io
import json
import sys
import zipfile
from datetime import datetime
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from sothix_web import models as m

from .exportar_modelos import CAMPOS


class Command(BaseCommand):
    help = "Importa los modelos de un archivo de exportar_modelos y activa el que estaba activo."

    def add_arguments(self, parser):
        parser.add_argument("archivo", help="el .zip de exportar_modelos, o - para leerlo de la entrada estándar")

    def handle(self, *args, archivo: str, **opciones):
        contenido = sys.stdin.buffer.read() if archivo == "-" else Path(archivo).read_bytes()
        try:
            z = zipfile.ZipFile(io.BytesIO(contenido))
            lista = json.loads(z.read("modelos.json"))
        except (zipfile.BadZipFile, KeyError, ValueError) as e:
            raise CommandError(f"No es un archivo de exportar_modelos: {e}") from e
        tipos = {t for t, _ in m.Modelo.TIPOS}
        activo = None
        with transaction.atomic():
            for d in lista:
                if d.get("tipo") not in tipos:
                    raise CommandError(f"Tipo de modelo desconocido: {d.get('tipo')!r}")
                datos = {c: d[c] for c in CAMPOS if c not in ("tipo", "version", "activo")}
                datos["parametros"] = z.read(d["parametros"]) if d.get("parametros") else None
                x, _ = m.Modelo.objects.update_or_create(tipo=d["tipo"], version=d["version"],
                                                         defaults=datos | {"activo": False})
                m.Modelo.objects.filter(pk=x.pk).update(creado=datetime.fromisoformat(d["creado"]))
                if d.get("activo"):
                    activo = x
                self.stdout.write(f"  {x}")
            if activo is not None:
                m.Modelo.objects.filter(activo=True).exclude(pk=activo.pk).update(activo=False)
                m.Modelo.objects.filter(pk=activo.pk).update(activo=True)
        self.stdout.write(self.style.SUCCESS(
            f"{len(lista)} modelos importados" + (f"; activo: {activo}" if activo else "; ninguno venía activo")))
