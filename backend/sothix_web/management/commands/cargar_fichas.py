"""python manage.py cargar_fichas — lleva a Oracle las fichas de backend/sothix/setup/fichas.yaml (se puede repetir).

Crea las que faltan. De las que ya están, gana la revisión más nueva: lo que una persona corrigió o aprobó en /api/admin/ nunca
se pierde. No borra ninguna y no marca ninguna como revisada."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import yaml
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

import sothix
from sothix.services.ia.astronomia import PLANETAS
from sothix_web import models as m

ARCHIVO = Path(sothix.__file__).parent / "setup" / "fichas.yaml"
CAMPOS = ("clave", "nombre", *m.Ficha.TEXTOS, "fuente", "fuente_url", "aprobada", "revisada_por", "revisada")
SE_MUEVEN = {"moon", "sun", *(clave for clave, _, _ in PLANETAS)}   # no están en el catálogo: su lugar se calcula


def leer() -> list[m.Ficha]:
    """Las fichas del archivo, todavía sin guardar."""
    filas = yaml.safe_load(ARCHIVO.read_text(encoding="utf-8"))["fichas"]
    return [m.Ficha(**dict(f, constelacion_id=None if f["clave"] in SE_MUEVEN else f["clave"],
                           revisada_por=f["revisada_por"] or "",
                           revisada=datetime.fromisoformat(f["revisada"]) if f["revisada"] else None)) for f in filas]


def mas_nueva(a: m.Ficha, b: m.Ficha) -> bool:
    """Si a la ficha `a` la revisó una persona después que a la `b`."""
    return a.revisada is not None and (b.revisada is None or a.revisada > b.revisada)


class Command(BaseCommand):
    help = "Carga a Oracle las fichas que explican cada cosa del cielo (se puede repetir)."

    @transaction.atomic
    def handle(self, *args, **opciones):
        if not m.Constelacion.objects.exists():
            raise CommandError("Primero carga el catálogo: python manage.py cargar_catalogo")
        guardadas, nuevas, cambiadas = m.Ficha.objects.in_bulk(), 0, 0
        for f in leer():
            ya = guardadas.get(f.clave)
            if ya is None:
                nuevas += 1
            elif (ya.revisada and not mas_nueva(f, ya)) or all(getattr(ya, c) == getattr(f, c) for c in CAMPOS):
                continue
            else:
                cambiadas += 1
            f.save()
        total, aprobadas = m.Ficha.objects.count(), m.Ficha.objects.filter(aprobada=True).count()
        self.stdout.write(self.style.SUCCESS(f"Fichas en Oracle: {total} ({nuevas} nuevas y {cambiadas} cambiadas)."))
        if aprobadas < total:
            self.stdout.write(f"Falta que una persona lea y apruebe {total - aprobadas} en /api/admin/.")
