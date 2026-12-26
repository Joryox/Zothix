"""python manage.py evaluar — mide el reconocimiento de estrellas (paso 4) con respuesta conocida.

1. Cielos simulados «a ciegas»: el simulador elige una orientación al azar, así que se sabe qué estrella es cada
   punto. Se cuenta cuántos se reconocen, cuántos se aceptan con la orientación equivocada (más de 1° de error),
   el error en píxeles y el tiempo, según cuántas estrellas se ven.
2. Los mismos cielos con una «brújula» que se equivoca de 5 a 20°, como la de un celular.
3. Cielos simulados dibujados como imagen, con un techo oscuro y un foco encendido: pasan por los pasos 2, 3 y 4
   (separar el cielo con el modelo activo, encontrar las estrellas y reconocerlas).
4. Fotos reales: las de tests/fotos/cielo y las fotos de entrenamiento de Wikimedia. Cuando el título de la foto
   nombra una constelación («Orion over…», «Big Dipper…»), se comprueba que esté entre las reconocidas.

Escribe docs/generado/reconocimiento.json y frontend/public/metricas/reconocimiento.json (lo muestra «Cómo
funciona»). Con la misma semilla da las mismas cifras."""
from __future__ import annotations

import json
import math
import re
import time
from datetime import date
from urllib.parse import unquote

import numpy as np
from django.core.management.base import BaseCommand

from sothix.core.config import RAIZ, get_settings
from sothix.services.ia import analisis, deteccion, reconocimiento, segmentacion, simulador
from sothix.services.ia.camara import angulo_entre
from sothix_web import datos
from sothix_web import models as m

SALIDAS = [RAIZ / "docs" / "generado" / "reconocimiento.json", RAIZ / "frontend" / "public" / "metricas" / "reconocimiento.json"]
GRUPOS_ESTRELLAS = [(0, 4), (5, 9), (10, 19), (20, 39), (40, 10_000)]
ERROR_MAXIMO = 1.0   # grados: más que esto es un reconocimiento equivocado
# Constelaciones que se pueden adivinar por el título de una foto de Wikimedia.
POR_TITULO = [(r"orion|sirius|betelgeuse|rigel", "Ori"), (r"big dipper|ursa major|plough", "UMa"),
              (r"cassiopeia", "Cas"), (r"scorpi|antares", "Sco"), (r"cygnus|deneb", "Cyg"), (r"pleiades|taurus", "Tau")]


def _girar(R: np.ndarray, grados: float, rng: np.random.Generator) -> np.ndarray:
    """R girada `grados` alrededor de un eje al azar (fórmula de Rodrigues): una brújula que se equivoca."""
    eje = rng.normal(size=3)
    eje /= np.linalg.norm(eje)
    K = np.array([[0, -eje[2], eje[1]], [eje[2], 0, -eje[0]], [-eje[1], eje[0], 0]])
    t = math.radians(grados)
    return (np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * K @ K) @ R


def _resumen(casos: list[dict]) -> dict:
    n = len(casos)
    ok = [c for c in casos if c["reconocida"]]
    mal = [c for c in ok if c["error_grados"] > ERROR_MAXIMO]
    errores = [c["error_px"] for c in ok if c["error_px"] is not None and c not in mal]
    con10 = [c for c in casos if c["estrellas"] >= 10]
    return dict(casos=n, reconocidos=len(ok), tasa=round(len(ok) / n, 4) if n else 0.0, equivocados=len(mal),
                tasa_10=round(sum(c["reconocida"] for c in con10) / len(con10), 4) if con10 else None,
                casos_10=len(con10), error_px_medio=round(float(np.mean(errores)), 3) if errores else None,
                segundos_medio=round(float(np.mean([c["segundos"] for c in casos])), 3) if n else 0.0,
                segundos_max=round(float(np.max([c["segundos"] for c in casos])), 3) if n else 0.0)


def _caso(sol, sim) -> dict:
    return dict(reconocida=bool(sol.exito), estrellas=sim.n_estrellas,
                error_grados=angulo_entre(sol.R, sim.R) if sol.exito else None,
                error_px=sol.error_px if sol.exito else None, segundos=sol.segundos)


class Command(BaseCommand):
    help = "Mide el reconocimiento de estrellas con cielos simulados y fotos reales."

    def add_arguments(self, parser):
        parser.add_argument("--casos", type=int, default=300, help="cielos simulados (y la mitad con techo)")
        parser.add_argument("--semilla", type=int, default=7)
        parser.add_argument("--sin-fotos", action="store_true", help="solo cielos simulados (más rápido)")

    def handle(self, *args, casos: int, semilla: int, sin_fotos: bool, **opciones):
        cat = datos.catalogo()
        modelo = datos.modelo_activo()
        rng = np.random.default_rng(semilla)
        inicio = time.perf_counter()

        ciegas, brujula = [], []
        for k in range(casos):
            sim = simulador.simular(cat, rng)
            ciegas.append(_caso(reconocimiento.reconocer(sim.xy, sim.flujo, 1024, 768, cat), sim))
            pista = _girar(sim.R, float(rng.uniform(5, 20)), rng)
            brujula.append(_caso(reconocimiento.reconocer(sim.xy, sim.flujo, 1024, 768, cat, pista=pista), sim))
            if (k + 1) % 50 == 0:
                self.stdout.write(f"  {k + 1}/{casos} cielos simulados")
        simulados = _resumen(ciegas)
        simulados["por_estrellas"] = []
        for a, b in GRUPOS_ESTRELLAS:
            g = [c for c in ciegas if a <= c["estrellas"] <= b]
            if g:
                simulados["por_estrellas"].append(dict(desde=a, hasta=b if b < 10_000 else None, casos=len(g),
                                                       tasa=round(sum(c["reconocida"] for c in g) / len(g), 4)))
        self.stdout.write(f"A ciegas: {simulados['tasa']:.1%} ({simulados['equivocados']} equivocados); con 10 o más "
                          f"estrellas: {simulados['tasa_10']:.1%}")
        con_brujula = _resumen(brujula)
        self.stdout.write(f"Con brújula: {con_brujula['tasa']:.1%} ({con_brujula['equivocados']} equivocados)")

        techos, iou = [], []
        for _ in range(max(1, casos // 2)):
            sim = simulador.simular(cat, rng, m_lim=float(rng.uniform(3.5, 5.5)))
            img, cielo_real = simulador.dibujar(sim, rng, primer_plano=True)
            sep = segmentacion.separar(np.repeat(img[..., None], 3, axis=2), modelo)
            det = deteccion.detectar(img, sep.mascara)
            sol = reconocimiento.reconocer(det.xy, det.flujo, 1024, 768, cat)
            techos.append(_caso(sol, sim))
            union = (sep.mascara | cielo_real).sum()
            iou.append(float((sep.mascara & cielo_real).sum() / union) if union else 1.0)
        con_techos = _resumen(techos)
        con_techos["iou_cielo"] = round(float(np.mean(iou)), 3)
        self.stdout.write(f"Con techo (pasos 2 a 4): {con_techos['tasa']:.1%}; IoU del cielo {con_techos['iou_cielo']:.3f}")

        reales = dict(fotos=0, reconocidas=0, con_constelacion_esperada=0, constelacion_correcta=0, lista=[])
        if not sin_fotos:
            fotos = [(f.name, f.read_bytes(), "") for f in sorted((RAIZ / "tests" / "fotos" / "cielo").glob("*.jpg"))]
            base = get_settings().entrenamiento_dir
            for f in m.FotoEntrenamiento.objects.filter(fuente="wikimedia").order_by("archivo"):
                ruta = base / f.archivo
                if ruta.is_file():
                    fotos.append((f.archivo, ruta.read_bytes(), unquote(f.url_origen)))
            for nombre, contenido, url in fotos:
                r = analisis.analizar(contenido, cat, modelo).respuesta
                titulo = url.rsplit("File:", 1)[-1].lower().replace("_", " ")
                esperada = next((ab for patron, ab in POR_TITULO if re.search(patron, titulo)), None)
                vistas = [c["abreviatura"] for c in r["constelaciones"]]
                fila = dict(archivo=nombre, reconocida=r["reconocida"], estrellas=len(r["estrellas"]),
                            constelaciones=[c["nombre"] for c in r["constelaciones"][:4]], segundos=r["segundos"],
                            esperada=esperada, correcta=(esperada in vistas) if esperada and r["reconocida"] else None)
                reales["lista"].append(fila)
                reales["fotos"] += 1
                reales["reconocidas"] += bool(r["reconocida"])
                if esperada:
                    reales["con_constelacion_esperada"] += 1
                    reales["constelacion_correcta"] += bool(fila["correcta"])
                self.stdout.write(f"  {nombre}: {'sí' if r['reconocida'] else 'no'} {', '.join(fila['constelaciones'])}")
            self.stdout.write(f"Fotos reales: {reales['reconocidas']} de {reales['fotos']} reconocidas; "
                              f"{reales['constelacion_correcta']} de {reales['con_constelacion_esperada']} con la "
                              f"constelación del título")

        salida = dict(fecha=date.today().isoformat(), semilla=semilla, modelo_segmentacion=modelo.tipo,
                      error_maximo_grados=ERROR_MAXIMO, simulados=simulados, con_brujula=con_brujula,
                      con_techos=con_techos, reales=reales, minutos=round((time.perf_counter() - inicio) / 60, 1))
        texto = json.dumps(salida, ensure_ascii=False, indent=1)
        for ruta in SALIDAS:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(texto, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Listo en {salida['minutos']} min: {SALIDAS[0].relative_to(RAIZ)}"))
