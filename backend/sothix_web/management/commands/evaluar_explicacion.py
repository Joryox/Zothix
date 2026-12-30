"""python manage.py evaluar_explicacion — mide el paso 6 y escribe docs/generado/explicacion.json.

Con las fotos de desarrollo (nunca con las del examen), cada una dos veces: sola, y con una fecha y un lugar de prueba:
1. Cuántos nombres y números dicen las explicaciones y las recomendaciones, y cuántos no tienen de dónde salir (revisar.py).
2. Qué tan fáciles son de leer: el índice INFLESZ y cuántas palabras tienen.
3. Cuánto tarda el paso 6, con una foto a la vez."""
from __future__ import annotations

import json
import os
from datetime import date

from django.core.management.base import BaseCommand

from sothix.core.config import RAIZ
from sothix.services.ia import analisis, evaluacion, explicacion
from sothix_web import datos
from sothix_web.management.commands.evaluar import LUNA, _con_lista, _de_desarrollo

SALIDA = RAIZ / "docs" / "generado" / "explicacion.json"
PARA_EL_TIEMPO = 12


def fotos() -> list:
    sin_cielo = sorted((RAIZ / "tests" / "fotos" / "no_cielo").glob("*.jpg"))
    luna = [f["ruta"] for f in _con_lista(LUNA / "luna.json") if f["grupo"] == "ajuste"]
    return [*(f["ruta"] for f in _de_desarrollo()), *sin_cielo, *luna]


class Command(BaseCommand):
    help = "Mide que las explicaciones no inventen, que se lean fácil y cuánto tardan."

    def add_arguments(self, parser):
        parser.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) // 2))
        parser.add_argument("--cada", type=int, default=1, help="usa una de cada tantas fotos (más rápido)")

    def handle(self, *args, procesos: int, cada: int, **opciones):
        cat, modelo, rutas = datos.catalogo(), datos.modelo_activo(), fotos()[::cada]
        with evaluacion.procesos(procesos, cat, modelo) as grupo:
            casos = [x for par in grupo.map(evaluacion.explicacion, rutas, chunksize=2) for x in par]
        analisis.analizar(rutas[0].read_bytes(), cat, modelo)       # la primera carga las tablas de astropy: no se cuenta
        paso6 = [analisis.analizar(ruta.read_bytes(), cat, modelo).respuesta["pasos"][-1]["segundos"]
                 for ruta in rutas[::max(1, len(rutas) // PARA_EL_TIEMPO)]]
        fallas = sorted({f for c in casos for f in c["sin_respaldo"]})
        faciles = [c["facilidad"] for c in casos]
        salida = dict(
            fecha=date.today().isoformat(), fotos=len(rutas), explicaciones=len(casos), datos=sum(c["datos"] for c in casos),
            sin_respaldo=sum(len(c["sin_respaldo"]) for c in casos), fallas=fallas,
            reglas=len(explicacion.recomendacion.REGLAS), con_recomendacion=sum(c["recomendaciones"] > 0 for c in casos),
            facilidad=dict(minima=min(faciles), media=round(sum(faciles) / len(faciles), 1)),
            palabras=dict(resultado=max(c["palabras_resultado"] for c in casos), noche=max(c["palabras_noche"] for c in casos)),
            segundos=dict(fotos=len(paso6), medio=round(sum(paso6) / len(paso6), 2), maximo=max(paso6)))
        SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
        self.stdout.write(f"{salida['datos']} nombres y números en {len(casos)} explicaciones de {len(rutas)} fotos: "
                          f"{salida['sin_respaldo']} sin respaldo")
        for falla in fallas:
            self.stdout.write(self.style.ERROR(f"  {falla}"))
        self.stdout.write(f"INFLESZ {salida['facilidad']}; palabras {salida['palabras']}; paso 6 {salida['segundos']} s")
        self.stdout.write(self.style.SUCCESS(f"Listo: {SALIDA.relative_to(RAIZ)}"))
