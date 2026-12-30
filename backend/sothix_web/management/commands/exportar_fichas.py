"""python manage.py exportar_fichas — pasa a backend/sothix/setup/fichas.yaml (que va a git) lo que se corrigió y se aprobó en
/api/admin/, con quién lo revisó y cuándo. Así, una instalación nueva ya trae las fichas aprobadas.

Con --pantalla las escribe en la pantalla y no toca el archivo: con eso, «scripts/desplegar.sh fichas» las trae del servidor."""
from __future__ import annotations

import yaml
from django.core.management.base import BaseCommand

from sothix_web import models as m
from sothix_web.management.commands.cargar_fichas import ARCHIVO, CAMPOS, leer, mas_nueva


def _fila(f: m.Ficha) -> dict:
    fila = {c: getattr(f, c) for c in CAMPOS}
    return fila | dict(revisada_por=f.revisada_por or None, revisada=f.revisada.isoformat() if f.revisada else None)


class Command(BaseCommand):
    help = "Guarda en fichas.yaml las fichas que ya revisó una persona."

    def add_arguments(self, parser):
        parser.add_argument("--pantalla", action="store_true", help="las escribe en la pantalla y no toca el archivo")

    def handle(self, *args, pantalla: bool = False, **opciones):
        guardadas, fichas = m.Ficha.objects.in_bulk(), leer()
        elegidas = [ya if (ya := guardadas.get(f.clave)) and mas_nueva(ya, f) else f for f in fichas]
        texto = ARCHIVO.read_text(encoding="utf-8")
        encabezado = texto[:texto.index("\nfichas:\n") + 1]
        texto = encabezado + yaml.safe_dump({"fichas": [_fila(f) for f in elegidas]}, allow_unicode=True, sort_keys=False,
                                            width=10**6)
        if pantalla:
            self.stdout.write(texto, ending="")
            return
        ARCHIVO.write_text(texto, encoding="utf-8")
        cambiadas = sum(a is not b for a, b in zip(elegidas, fichas, strict=True))
        self.stdout.write(self.style.SUCCESS(
            f"{ARCHIVO.name}: {cambiadas} fichas con una revisión más nueva. Aprobadas: "
            f"{sum(f.aprobada for f in elegidas)} de {len(elegidas)}."))
