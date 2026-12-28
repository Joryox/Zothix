"""python manage.py entrenar_sol <carpeta> — entrena las tres redes que reconocen el Sol (sothix/services/ia/sol.py).

1. Lee la lista de fotos (tests/fotos/sol/aprendizaje.json): de dónde salió cada una, su autor, su licencia y, si sale el
   Sol, en qué lugar; se marcó a ojo. Las fotos pesan 280 MB y no van en el repositorio: se leen de la carpeta indicada.
2. De cada foto saca las luces que podrían ser el Sol.
3. Validación cruzada: reparte las fotos en 6 partes, entrena con 5 y mide con la que quedó fuera, hasta que todas quedaron
   fuera una vez. Así cada foto se califica con redes que no la vieron. De esa tabla salen los cortes SE_PARECE y SE_PARECE_MUCHO.
   Las fotos de noche (focos y la Luna) se cuentan aparte.
4. Entrena las tres redes con todas las fotos y guarda sus pesos en sothix/services/ia/sol.npz.

Escribe la tabla en docs/generado/sol.json. Tarda unos 15 minutos. Las 40 fotos del examen no están en la lista: esas solo
las mide `python manage.py evaluar`."""
from __future__ import annotations

import json
import multiprocessing
import os
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path

import numpy as np
from django.core.management.base import BaseCommand

from sothix.core.config import RAIZ
from sothix.services.ia import analisis, sol, sol_entrenar
from sothix.services.ia.sol_entrenar import PARTES
from sothix_web import datos

LISTA = RAIZ / "tests" / "fotos" / "sol" / "aprendizaje.json"
SALIDA = RAIZ / "docs" / "generado" / "sol.json"
HILOS = 3   # por red: con 12 hilos caben cuatro a la vez


class Command(BaseCommand):
    help = "Entrena las redes que reconocen el Sol en una foto de día."

    def add_arguments(self, parser):
        parser.add_argument("carpeta", type=Path, help="dónde están las fotos de la lista")
        parser.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) // HILOS))
        parser.add_argument("--detalle", type=Path, help="archivo donde escribir los puntos de cada foto, para revisar las fallas")
        parser.add_argument("--solo-medir", action="store_true", help="hace la validación cruzada y no guarda las redes")

    def handle(self, *args, carpeta: Path, procesos: int, solo_medir: bool, detalle: Path | None, **opciones):
        inicio, limpio = time.perf_counter(), multiprocessing.get_context("spawn")
        lista = json.loads(LISTA.read_text(encoding="utf-8"))
        modelo = datos.modelo_activo()
        with ProcessPoolExecutor(2 * procesos, limpio, sol_entrenar.iniciar,
                                 (1, dict(modelo=(modelo.tipo, modelo.a_bytes())))) as grupo:
            leidas = [(f, e) for f, e in zip(lista, grupo.map(sol_entrenar.leer, [carpeta] * len(lista), lista, chunksize=4),
                                             strict=True) if e]
        fotos, ejemplos = [f for f, _ in leidas], [e for _, e in leidas]
        con_sol = np.array([e.con_sol for e in ejemplos])
        parte = sol_entrenar.repartir(con_sol)
        self.stdout.write(f"{len(ejemplos)} fotos, {con_sol.sum()} con el Sol, {sum(len(e.es_sol) for e in ejemplos)} luces "
                          f"({time.perf_counter() - inicio:.0f} s)")
        vueltas = [(k, p) for p in [*range(PARTES), *([] if solo_medir else [None])] for k in range(sol.REDES)]
        with ProcessPoolExecutor(procesos, limpio, sol_entrenar.iniciar,
                                 (HILOS, dict(ejemplos=ejemplos, parte=parte))) as grupo:
            pesos = dict(zip(vueltas, grupo.map(sol_entrenar.una_red, *zip(*vueltas, strict=True)), strict=True))
        puntos, bien = np.zeros(len(ejemplos)), np.zeros(len(ejemplos), bool)
        for p in range(PARTES):
            redes = [sol.armar(pesos[k, p]) for k in range(sol.REDES)]
            for i in np.flatnonzero(parte == p):
                luces = sol.parecido(redes, ejemplos[i].miradas, ejemplos[i].tamano)
                puntos[i], bien[i] = luces.max(), ejemplos[i].es_sol[luces.argmax()] == 1
        # Los cortes se escogen con las de día. Las de noche se cuentan aparte: en ellas el sistema casi nunca busca el Sol.
        noche = np.array([f.get("noche", False) for f in fotos])
        de_dia = ~noche & [f["exposicion"] is None or analisis.claridad(f["exposicion"], e.fondo) >= analisis.LUZ_DE_DIA
                           for f, e in leidas]
        soles, otras = con_sol & de_dia, ~con_sol & de_dia
        tabla = [dict(corte=round(float(c), 2), encontrados=int((soles & bien & (puntos >= c)).sum()),
                      falsas=int((otras & (puntos >= c)).sum()), falsas_de_noche=int((noche & (puntos >= c)).sum()))
                 for c in np.arange(0.1, 1.0, 0.05)]
        self.stdout.write(f"De día: {soles.sum()} con el Sol y {otras.sum()} sin él. De noche: {noche.sum()} "
                          f"({time.perf_counter() - inicio:.0f} s)")
        for t in tabla:
            self.stdout.write(f"  corte {t['corte']:.2f}: encuentra {t['encontrados']} soles y se equivoca en {t['falsas']} "
                              f"de día y {t['falsas_de_noche']} de noche")
        if detalle:
            detalle.write_text(json.dumps([dict(archivo=f["archivo"], puntos=round(float(p), 3), bien=bool(b)) for f, p, b in
                                           zip(fotos, puntos, bien, strict=True)]), encoding="utf-8")
        if solo_medir:
            return
        sol.guardar_redes([pesos[k, None] for k in range(sol.REDES)])
        SALIDA.write_text(json.dumps(dict(
            fecha=date.today().isoformat(), fotos=len(ejemplos), con_sol=int(con_sol.sum()), sin_sol=int((~con_sol).sum()),
            luces=sum(len(e.es_sol) for e in ejemplos), partes=PARTES, redes=sol.REDES, soles_de_dia=int(soles.sum()),
            otras_de_dia=int(otras.sum()), de_noche=int(noche.sum()), tabla=tabla,
            minutos=round((time.perf_counter() - inicio) / 60, 1)), ensure_ascii=False, indent=1), encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Redes guardadas en {sol.PESOS.relative_to(RAIZ)}"))
