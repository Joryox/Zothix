"""python manage.py evaluar — mide el reconocimiento de las estrellas, de la Luna y del Sol, y escribe las cifras del
documento.

Con cielos simulados se sabe la respuesta exacta, porque el simulador eligió hacia dónde apuntaba la cámara:
1. A ciegas: cuántos se reconocen, cuántos con la orientación equivocada (más de 1° de error) y el error en píxeles.
2. Los mismos cielos con una brújula que se equivoca de 5 a 20°, como la de un celular.
3. Dibujados como imagen, con un techo oscuro y un foco encendido: pasan por los pasos 2, 3 y 4.
4. En espejo: ese cielo no existe, así que ninguno se debe reconocer.

Con fotos reales:
5. Las de desarrollo (tests/fotos/cielo y las de entrenamiento de Wikimedia). Con ellas se corrigió el programa: dicen
   cómo va, pero no sirven de examen.
6. Las de examen (tests/fotos/examen). Se eligieron y se clasificaron antes de correr el programa y no se usaron para
   entrenar ni para corregir nada: su resultado es el que se puede esperar con una foto nueva.
7. Todas ellas en espejo: tampoco se debe reconocer ninguna.
8. El tiempo del análisis completo, una foto a la vez.
9. Las de la Luna (tests/fotos/luna): 30 con la Luna y 30 con focos. Con 20 se ajustaron las reglas; las otras 40 solo
   califican, y se marcó a ojo dónde está la Luna antes de correr el programa.
10. Las del Sol (tests/fotos/sol/examen.json): 20 con el Sol y 20 sin él. Solo califican: las redes aprendieron con otras
   (aprendizaje.json).

Escribe docs/generado/reconocimiento.json y frontend/public/metricas/reconocimiento.json (lo muestra «Cómo
funciona»). Con la misma semilla da las mismas cifras, salvo los tiempos, que dependen de la computadora."""
from __future__ import annotations

import json
import multiprocessing
import os
import re
import time
from concurrent.futures import ProcessPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import unquote

from django.core.management.base import BaseCommand

from sothix.core.config import RAIZ, get_settings
from sothix.services.ia import analisis, evaluacion
from sothix_web import datos
from sothix_web import models as m

SALIDAS = [RAIZ / "docs" / "generado" / "reconocimiento.json", RAIZ / "frontend" / "public" / "metricas" / "reconocimiento.json"]
EXAMEN = RAIZ / "tests" / "fotos" / "examen"
LUNA = RAIZ / "tests" / "fotos" / "luna"
SOL = RAIZ / "tests" / "fotos" / "sol"
GRUPOS_ESTRELLAS = [(0, 4), (5, 9), (10, 19), (20, 39), (40, None)]
VERIFICADA = 3.0   # grados: a esta distancia o menos del centro que se comprobó a ojo, la respuesta es la misma
# Constelaciones que se pueden adivinar por el título de una foto de Wikimedia.
POR_TITULO = [(r"orion|orión|sirius|betelgeuse|rigel", "Ori"), (r"big dipper|ursa major|plough|북두칠성", "UMa"),
              (r"cassiopeia", "Cas"), (r"scorpi|antares", "Sco"), (r"cygnus|deneb", "Cyg"), (r"pleiades|taurus", "Tau")]


def _esperada(titulo: str) -> str | None:
    titulo = titulo.lower().replace("_", " ")
    return next((ab for patron, ab in POR_TITULO if re.search(patron, titulo)), None)


def _de_desarrollo() -> list[dict]:
    fotos = [dict(ruta=f, archivo=f.name, titulo="") for f in sorted((RAIZ / "tests" / "fotos" / "cielo").glob("*.jpg"))]
    base = get_settings().entrenamiento_dir
    for f in m.FotoEntrenamiento.objects.filter(fuente="wikimedia").order_by("archivo"):
        if (base / f.archivo).is_file():
            fotos.append(dict(ruta=base / f.archivo, archivo=Path(f.archivo).name,
                              titulo=unquote(f.url_origen).rsplit("File:", 1)[-1]))
    return fotos


def _con_lista(lista: Path) -> list[dict]:
    """Las fotos de una carpeta de prueba, con lo que se anotó de cada una antes de correr el programa."""
    if not lista.is_file():
        return []
    return [dict(f, ruta=lista.parent / f["archivo"]) for f in json.loads(lista.read_text(encoding="utf-8"))]


class Command(BaseCommand):
    help = "Mide el reconocimiento de las estrellas, de la Luna y del Sol con cielos simulados y fotos reales."

    def add_arguments(self, parser):
        parser.add_argument("--casos", type=int, default=300, help="cielos simulados (y la mitad con techo y en espejo)")
        parser.add_argument("--semilla", type=int, default=7)
        parser.add_argument("--procesos", type=int, default=max(1, (os.cpu_count() or 2) // 2))
        parser.add_argument("--sin-fotos", action="store_true", help="solo cielos simulados (más rápido)")

    def handle(self, *args, casos: int, semilla: int, procesos: int, sin_fotos: bool, **opciones):
        inicio = time.perf_counter()
        cat, modelo = datos.catalogo(), datos.modelo_activo()
        desarrollo, examen, luna, sol = ([], [], [], []) if sin_fotos else (
            _de_desarrollo(), _con_lista(EXAMEN / "examen.json"), _con_lista(LUNA / "luna.json"), _con_lista(SOL / "examen.json"))
        mitad = max(1, casos // 2)
        # Cada proceso empieza limpio («spawn») y con un solo hilo: así no se estorban.
        hilos = {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS")}
        os.environ.update(dict.fromkeys(hilos, "1"))
        with ProcessPoolExecutor(procesos, multiprocessing.get_context("spawn"), evaluacion.iniciar,
                                 (cat, modelo.tipo, modelo.a_bytes() or None)) as grupo:
            def simulados(funcion, n):
                return grupo.map(funcion, [semilla] * n, range(n), chunksize=4)

            def fotos(funcion, lista):
                return grupo.map(funcion, [f["ruta"] for f in lista], [f.get("campo") for f in lista])

            # Se reparte todo de una vez y se van recogiendo los resultados en orden.
            tareas = dict(ciegas=simulados(evaluacion.a_ciegas, casos), brujula=simulados(evaluacion.con_brujula, casos),
                          techos=simulados(evaluacion.con_techo, mitad), espejo=simulados(evaluacion.en_espejo, mitad),
                          desarrollo=fotos(evaluacion.foto, desarrollo), examen=fotos(evaluacion.foto, examen),
                          espejo_fotos=fotos(evaluacion.foto_en_espejo, desarrollo + examen),
                          luna=grupo.map(evaluacion.luna, [f["ruta"] for f in luna], [f.get("luna") for f in luna]),
                          sol=grupo.map(evaluacion.sol, [f["ruta"] for f in sol], [f.get("sol") for f in sol],
                                        [f["exposicion"] for f in sol]))
            r = {}
            for nombre, resultados in tareas.items():
                r[nombre] = list(resultados)
                self.stdout.write(f"  {nombre}: {len(r[nombre])} casos ({time.perf_counter() - inicio:.0f} s)")
        for v, antes in hilos.items():
            os.environ.pop(v) if antes is None else os.environ.update({v: antes})

        salida = dict(fecha=date.today().isoformat(), semilla=semilla, modelo_segmentacion=modelo.tipo,
                      error_maximo_grados=evaluacion.ERROR_MAXIMO, simulados=evaluacion.resumen(r["ciegas"]),
                      con_brujula=evaluacion.resumen(r["brujula"]), con_techos=evaluacion.resumen(r["techos"]),
                      espejo=dict(simulados=evaluacion.resumen_espejo(r["espejo"])))
        salida["con_techos"]["iou_cielo"] = round(sum(c["iou"] for c in r["techos"]) / len(r["techos"]), 3)
        salida["simulados"]["por_estrellas"] = [
            dict(desde=a, hasta=b, casos=len(g), tasa=round(sum(c["reconocida"] for c in g) / len(g), 4))
            for a, b in GRUPOS_ESTRELLAS
            if (g := [c for c in r["ciegas"] if a <= c["estrellas"] and (b is None or c["estrellas"] <= b)])]
        if desarrollo:
            salida["reales"] = self._reales(desarrollo, r["desarrollo"])
            salida["espejo"]["fotos"] = evaluacion.resumen_espejo(r["espejo_fotos"])
            salida["tiempos"] = self._tiempos((desarrollo + examen)[::5], cat, modelo)
        if examen:
            salida["examen"] = self._examen(examen, r["examen"])
        if luna:
            salida["luna"] = self._luna(luna, r["luna"])
        if sol:
            salida["sol"] = dict(evaluacion.resumen_sol(sol, r["sol"]),
                                 lista=[dict(archivo=f["archivo"], clase=f["clase"], **x) for f, x in zip(sol, r["sol"], strict=True)])
        salida["minutos"] = round((time.perf_counter() - inicio) / 60, 1)
        texto = json.dumps(salida, ensure_ascii=False, indent=1)
        for ruta in SALIDAS:
            ruta.parent.mkdir(parents=True, exist_ok=True)
            ruta.write_text(texto, encoding="utf-8")
        self._contar(salida)

    @staticmethod
    def _reales(fotos: list[dict], resultados: list[dict]) -> dict:
        """Cuando el título nombra una constelación («Orion over…»), se comprueba que esté entre las reconocidas."""
        lista = []
        for f, r in zip(fotos, resultados, strict=True):
            esperada = _esperada(f["titulo"])
            lista.append(dict(archivo=f["archivo"], reconocida=r["reconocida"], evidencia=r["evidencia"],
                              hipotesis=r["hipotesis"], estrellas=r["estrellas"], constelaciones=r["constelaciones"], esperada=esperada,
                              correcta=esperada in r["abreviaturas"] if esperada and r["reconocida"] else None))
        return dict(fotos=len(lista), reconocidas=sum(x["reconocida"] for x in lista),
                    con_constelacion_esperada=sum(bool(x["esperada"]) for x in lista),
                    constelacion_correcta=sum(bool(x["correcta"]) for x in lista), lista=lista)

    @staticmethod
    def _examen(fotos: list[dict], resultados: list[dict]) -> dict:
        """`apta` se decidió a ojo antes de correr el programa: una foto normal en la que se distinguen al menos 10
        estrellas. `verificado` es el centro de la foto que se comprobó mirando el dibujo encima de las estrellas."""
        lista = []
        for f, r in zip(fotos, resultados, strict=True):
            correcta = None
            if r["reconocida"] and f.get("verificado"):
                correcta = evaluacion.separacion(r["centro"], f["verificado"]) <= VERIFICADA
            lista.append(dict(archivo=f["archivo"], titulo=f["titulo"], equipo=f["equipo"], apta=f["apta"], nota=f["nota"],
                              reconocida=r["reconocida"], correcta=correcta, evidencia=r["evidencia"], hipotesis=r["hipotesis"],
                              estrellas=r["estrellas"], constelaciones=r["constelaciones"], centro=r["centro"]))

        def contar(grupo):
            return dict(fotos=len(grupo), reconocidas=sum(x["reconocida"] for x in grupo),
                        correctas=sum(bool(x["correcta"]) for x in grupo),
                        equivocadas=sum(x["correcta"] is False for x in grupo))

        aptas = [x for x in lista if x["apta"]]
        return dict(contar(lista), aptas=contar(aptas), no_aptas=contar([x for x in lista if not x["apta"]]),
                    celular=contar([x for x in aptas if x["equipo"] == "celular"]),
                    camara=contar([x for x in aptas if x["equipo"] == "cámara"]), lista=lista)

    @staticmethod
    def _luna(fotos: list[dict], resultados: list[dict]) -> dict:
        """Las cifras de las fotos de ajuste y las de examen, por separado."""
        def grupo(cual):
            juntos = [(f, r) for f, r in zip(fotos, resultados, strict=True) if f["grupo"] == cual]
            return evaluacion.resumen_luna(*map(list, zip(*juntos, strict=True)))

        return dict(ajuste=grupo("ajuste"), examen=grupo("examen"),
                    lista=[dict(archivo=f["archivo"], grupo=f["grupo"], **r) for f, r in zip(fotos, resultados, strict=True)])

    @staticmethod
    def _tiempos(fotos: list[dict], cat, modelo) -> dict:
        """El análisis completo de una foto a la vez, como lo vive un usuario (sin contar la subida de la foto)."""
        segundos = [analisis.analizar(f["ruta"].read_bytes(), cat, modelo, campo=f.get("campo")).respuesta["segundos"]
                    for f in fotos[:1] + fotos][1:]   # la primera se repite: arma el índice de triángulos
        return dict(fotos=len(segundos), medio=round(sum(segundos) / len(segundos), 2), maximo=round(max(segundos), 2))

    def _contar(self, s: dict) -> None:
        a, b, t, e = s["simulados"], s["con_brujula"], s["con_techos"], s["espejo"]
        self.stdout.write(f"A ciegas: {a['tasa']:.1%}; con 10 o más estrellas {a['tasa_10']:.1%} de {a['casos_10']}; "
                          f"{a['equivocados']} equivocados; error {a['error_px_medio']} px")
        self.stdout.write(f"Con brújula: {b['tasa']:.1%} ({b['equivocados']} equivocados). Con techo: {t['tasa']:.1%} "
                          f"({t['equivocados']} equivocados; IoU {t['iou_cielo']:.3f})")
        self.stdout.write("En espejo: " + "; ".join(f"{k} {v['aceptados']} de {v['casos']} (mayor evidencia "
                                                    f"10^{v['mayor_evidencia']})" for k, v in e.items()))
        if s.get("reales"):
            x = s["reales"]
            self.stdout.write(f"Fotos de desarrollo: {x['reconocidas']} de {x['fotos']}; con la constelación del título "
                              f"{x['constelacion_correcta']} de {x['con_constelacion_esperada']}")
            self.stdout.write(f"Tiempo: {s['tiempos']['medio']} s en promedio, {s['tiempos']['maximo']} s la más lenta")
        if s.get("examen"):
            x = s["examen"]
            for clave in ("aptas", "celular", "camara", "no_aptas"):
                self.stdout.write(f"Examen, {clave}: {x[clave]['reconocidas']} de {x[clave]['fotos']} "
                                  f"({x[clave]['correctas']} comprobadas, {x[clave]['equivocadas']} equivocadas)")
        for clave in ("ajuste", "examen") if s.get("luna") else ():
            x = s["luna"][clave]
            for dato, g in (("solo la foto", x["solo_foto"]), ("con fecha y lugar", x["con_fecha"])):
                self.stdout.write(f"Luna, {clave}, {dato}: {g['reconocidas']} de {x['lunas']} ({g['otra_luz']} en otra luz). "
                                  f"De {x['focos']} focos, {g['focos_parece']} «parece» y {g['focos_seguro']} «es» o «casi seguro». "
                                  f"En {g['por_el_sol']} fotos dice que es el Sol")
        if s.get("sol"):
            x = s["sol"]
            for dato, g in (("como la guardó la cámara", x["solo_foto"]), ("sin datos", x["sin_datos"]),
                            ("con fecha y lugar", x["con_fecha"])):
                self.stdout.write(f"Sol, examen, {dato}: {g['reconocidos']} de {x['soles']} ({g['otra_luz']} en otra luz). De "
                                  f"{x['otras']} sin Sol, {g['otras_parece']} «parece» y {g['otras_seguro']} «es» o «casi seguro». "
                                  f"En {g['por_la_luna']} fotos dice que es la Luna")
        self.stdout.write(self.style.SUCCESS(f"Listo en {s['minutos']} min: {SALIDAS[0].relative_to(RAIZ)}"))
