"""python manage.py importar_fotos <carpeta> — agrega fotos al conjunto de entrenamiento.

La carpeta trae las fotos y, opcionalmente, fotos.json: una lista con, por foto, «archivo», «fuente» (propia o
wikimedia), «autor», «licencia», «url_origen», «escena», «conjunto» y «cielo» (las marcas de cada cuadrito: filas de
1 = cielo y 0 = no es cielo). Las fotos se guardan reducidas a 1024 px y sin metadatos (se borra el GPS). Si una foto
no trae marcas, el modelo activo las propone y la foto queda pendiente de revisar en «Fotos de entrenamiento».
Se puede repetir: una foto que ya existe solo actualiza sus datos y sus marcas."""
from __future__ import annotations

import json
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from sothix.core.config import get_settings
from sothix.routers.entrenamiento import CADA_CUANTAS_PRUEBA, proponer
from sothix.services.ia import metadatos, segmentacion
from sothix_web import models as m

EXTENSIONES = {".jpg", ".jpeg", ".png", ".webp"}


class Command(BaseCommand):
    help = "Importa una carpeta de fotos (con fotos.json opcional) al conjunto de entrenamiento."

    def add_arguments(self, parser):
        parser.add_argument("carpeta")
        parser.add_argument("--fuente", default="propia", choices=["propia", "wikimedia"])
        parser.add_argument("--escena", default="otra")

    def handle(self, *args, carpeta: str, fuente: str, escena: str, **opciones):
        origen = Path(carpeta)
        if not origen.is_dir():
            raise CommandError(f"No existe la carpeta {origen}")
        info = {}
        if (origen / "fotos.json").exists():
            info = {d["archivo"]: d for d in json.loads((origen / "fotos.json").read_text(encoding="utf-8"))}
        destino = get_settings().entrenamiento_dir
        nuevas = actualizadas = con_marcas = 0
        for ruta in sorted(p for p in origen.iterdir() if p.suffix.lower() in EXTENSIONES):
            d = info.get(ruta.name, {})
            fuente_foto = d.get("fuente", fuente)
            archivo = f"{fuente_foto}/{ruta.stem}.jpg"
            foto = metadatos.preparar(ruta.read_bytes())
            md = metadatos.leer_metadatos(ruta.read_bytes())
            (destino / archivo).parent.mkdir(parents=True, exist_ok=True)
            foto.imagen.save(destino / archivo, "JPEG", quality=92)   # sin EXIF
            escena_foto = d.get("escena", escena)
            with transaction.atomic():
                f = m.FotoEntrenamiento.objects.filter(archivo=archivo).first()
                if f is None:
                    n = m.FotoEntrenamiento.objects.filter(escena=escena_foto).count()
                    f = m.FotoEntrenamiento(archivo=archivo, conjunto="prueba" if n % CADA_CUANTAS_PRUEBA ==
                                            CADA_CUANTAS_PRUEBA - 1 else "entrenamiento")
                    nuevas += 1
                else:
                    actualizadas += 1
                f.fuente, f.escena = fuente_foto, escena_foto
                f.autor, f.licencia = d.get("autor", f.autor or ""), d.get("licencia", f.licencia or "")
                f.url_origen = d.get("url_origen", f.url_origen or "")
                f.conjunto = d.get("conjunto", f.conjunto)
                f.ancho, f.alto, f.fecha_foto = foto.ancho, foto.alto, f.fecha_foto or md.fecha
                cielo = d.get("cielo")
                filas, cols = segmentacion.rejilla(foto.alto, foto.ancho)
                if cielo is not None and (len(cielo) != filas or any(len(r) != cols for r in cielo)):
                    raise CommandError(f"{ruta.name}: las marcas no miden {filas} × {cols}")
                f.revisada = timezone.now() if cielo is not None else None
                f.save()
                if cielo is None:
                    proponer(f, foto.rgb)
                else:
                    m.BloqueEtiquetado.objects.filter(foto=f).delete()
                    m.BloqueEtiquetado.objects.bulk_create([
                        m.BloqueEtiquetado(foto=f, fila=i, columna=j, clase=int(v))
                        for i, r in enumerate(cielo) for j, v in enumerate(r)])
                    con_marcas += 1
        self.stdout.write(self.style.SUCCESS(f"{nuevas} fotos nuevas, {actualizadas} actualizadas; {con_marcas} con "
                                             f"marcas revisadas y {nuevas + actualizadas - con_marcas} por revisar."))
