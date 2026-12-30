"""Cómo se miden el reconocimiento de las estrellas, de la Luna y del Sol (`python manage.py evaluar`) y lo que explica el
paso 6 (`python manage.py evaluar_explicacion`).

Cada función mide un solo caso y no depende de los demás: así se reparten entre varios procesos y, con la misma
semilla, siempre dan lo mismo. Todas usan el catálogo y el modelo que `iniciar` deja listos en cada proceso."""
from __future__ import annotations

import io
import math
import multiprocessing
import os
from collections.abc import Iterator
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path

import numpy as np
from PIL import Image

from sothix.services.ia import (
    analisis,
    cuerpos,
    deteccion,
    metadatos,
    reconocimiento,
    revisar,
    segmentacion,
    simulador,
)
from sothix.services.ia.camara import angulo_entre, rotacion
from sothix.services.ia.catalogo import Catalogo

ANCHO, ALTO = 1024, 768
ERROR_MAXIMO = 1.0        # grados: más que esto es un reconocimiento equivocado
# Una noche en que la Luna estaba arriba. Darle estos datos a la foto de un foco es lo más difícil: podría ser la Luna.
NOCHE_CON_LUNA = dict(fecha="2026-12-27T00:10", lat=19.36, lon=-99.35)
# Y un día con el Sol arriba: con estos datos el sistema se arriesga más, porque ya puede decir «Casi seguro es el Sol».
DIA_CON_SOL = dict(fecha="2026-12-27T13:00", lat=19.36, lon=-99.35)
SEGURAS = (cuerpos.ES, cuerpos.CASI)
_cat: Catalogo | None = None
_modelo: segmentacion.Modelo | None = None


def iniciar(cat: Catalogo, tipo: str, parametros: bytes | None) -> None:
    """Prepara un proceso: guarda el catálogo y el modelo, y usa un solo hilo para que los procesos no se estorben."""
    global _cat, _modelo
    import torch
    torch.set_num_threads(1)
    _cat, _modelo = cat, segmentacion.Modelo.desde_bytes(tipo, parametros)


@contextmanager
def procesos(n: int, cat: Catalogo, modelo: segmentacion.Modelo) -> Iterator[ProcessPoolExecutor]:
    """Un grupo de `n` procesos para medir varios casos a la vez. Cada uno empieza limpio («spawn») y con un solo hilo: así
    no se estorban."""
    hilos = {v: os.environ.get(v) for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS")}
    os.environ.update(dict.fromkeys(hilos, "1"))
    try:
        with ProcessPoolExecutor(n, multiprocessing.get_context("spawn"), iniciar,
                                 (cat, modelo.tipo, modelo.a_bytes() or None)) as grupo:
            yield grupo
    finally:
        for v, antes in hilos.items():
            os.environ.pop(v) if antes is None else os.environ.update({v: antes})


def _cielo(semilla: int, k: int) -> tuple[simulador.Simulacion, np.random.Generator]:
    rng = np.random.default_rng([semilla, k])
    return simulador.simular(_cat, rng), rng


def _caso(sol: reconocimiento.Solucion, sim: simulador.Simulacion) -> dict:
    return dict(estrellas=sim.n_estrellas, reconocida=sol.exito, error_px=sol.error_px,
                error_grados=angulo_entre(sol.R, sim.R) if sol.exito else None)


def a_ciegas(semilla: int, k: int) -> dict:
    """Un cielo simulado del que solo se conocen los puntos: ni el lente ni hacia dónde apuntaba la cámara."""
    sim, _ = _cielo(semilla, k)
    return _caso(reconocimiento.reconocer(sim.xy, sim.flujo, ANCHO, ALTO, _cat), sim)


def con_brujula(semilla: int, k: int) -> dict:
    """El mismo cielo, con una brújula que se equivoca de 5 a 20° hacia cualquier lado, como la de un celular."""
    sim, rng = _cielo(semilla, k)
    pista = rotacion(rng.normal(size=3), math.radians(rng.uniform(5, 20))) @ sim.R
    return _caso(reconocimiento.reconocer(sim.xy, sim.flujo, ANCHO, ALTO, _cat, pista=pista), sim)


def en_espejo(semilla: int, k: int) -> dict:
    """El mismo cielo, volteado de izquierda a derecha. Tiene los mismos puntos, igual de brillantes y separados, pero
    ese cielo no existe: si el sistema lo «reconoce», se equivocó."""
    sim, _ = _cielo(semilla, k)
    sol = reconocimiento.reconocer(sim.xy * [-1, 1] + [ANCHO, 0], sim.flujo, ANCHO, ALTO, _cat)
    return dict(aceptada=sol.exito, evidencia=sol.log_posibilidades / math.log(10))


def con_techo(semilla: int, k: int) -> dict:
    """Un cielo dibujado como imagen, con un techo oscuro y un foco encendido: pasa por los pasos 2, 3 y 4."""
    rng = np.random.default_rng([semilla, k, 1])
    sim = simulador.simular(_cat, rng, m_lim=float(rng.uniform(3.5, 5.5)))
    img, cielo = simulador.dibujar(sim, rng, primer_plano=True)
    sep = segmentacion.separar(np.repeat(img[..., None], 3, axis=2), _modelo)
    det = deteccion.detectar(img, sep.mascara)
    union = np.count_nonzero(sep.mascara | cielo)
    return dict(_caso(reconocimiento.reconocer(det.xy, det.flujo, ANCHO, ALTO, _cat), sim),
                iou=np.count_nonzero(sep.mascara & cielo) / union if union else 1.0)


def _paso4(respuesta: dict) -> dict:
    """La evidencia (los ceros de «cuántas veces más probable que la casualidad») y cuántas orientaciones se probaron.
    Las dos valen 0 si el análisis no llegó al paso 4."""
    datos = next((p["datos"] for p in respuesta["pasos"] if p["n"] == 4), {})
    return dict(evidencia=datos.get("confianza_log10") or 0.0, hipotesis=datos.get("hipotesis") or 0)


def foto(ruta: Path, campo: float | None = None) -> dict:
    """Una foto real por todos los pasos, igual que cuando se sube desde la pantalla Analizar."""
    r = analisis.analizar(ruta.read_bytes(), _cat, _modelo, campo=campo).respuesta
    centro = r.get("centro") or {}
    return dict(reconocida=r["reconocida"], estrellas=len(r["estrellas"]), segundos=r["segundos"], **_paso4(r),
                abreviaturas=[c["abreviatura"] for c in r["constelaciones"]],
                constelaciones=[c["nombre"] for c in r["constelaciones"][:4]],
                centro=[centro["ra"], centro["dec"]] if r["reconocida"] else None)


def foto_en_espejo(ruta: Path, campo: float | None = None) -> dict:
    """La misma foto volteada de izquierda a derecha, también por todos los pasos: ninguna se debe reconocer."""
    imagen = metadatos.preparar(ruta.read_bytes()).imagen.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    buf = io.BytesIO()
    imagen.save(buf, "PNG")
    r = analisis.analizar(buf.getvalue(), _cat, _modelo, campo=campo).respuesta
    return dict(aceptada=r["reconocida"], **_paso4(r))


def _en_su_lugar(respuesta: dict, clave: str, marca: list[float] | None) -> bool | None:
    """¿El sistema marcó la Luna o el Sol donde de verdad está? None si no marcó nada o si en la foto no sale."""
    vista = next((a for a in respuesta["astros"] if a["clave"] == clave and a["visto"]), None)
    if vista is None or not marca:
        return None
    return math.hypot(vista["x"] - marca[0], vista["y"] - marca[1]) <= max(1.5 * marca[2], 15)


def _dice(respuesta: dict | None) -> str | None:
    return respuesta["respuesta"] if respuesta else None


def luna(ruta: Path, marca: list[float] | None = None) -> dict:
    """Una foto de noche, con la Luna o con focos, por todos los pasos y dos veces: sin saber nada más, y con la fecha y el
    lugar de NOCHE_CON_LUNA. `marca` es dónde está la Luna (x, y, radio), marcado a ojo; en un foco no hay."""
    salida = {}
    for nombre, datos in (("solo_foto", {}), ("con_fecha", NOCHE_CON_LUNA)):
        r = analisis.analizar(ruta.read_bytes(), _cat, _modelo, **datos).respuesta
        salida[nombre] = dict(respuesta=_dice(r["luna"]), en_su_lugar=_en_su_lugar(r, "moon", marca), sol=_dice(r["sol"]))
    return salida


def sol(ruta: Path, marca: list[float] | None = None, exposicion: float | None = None) -> dict:
    """Una foto de día, con el Sol o sin él, por todos los pasos y tres veces: como la guardó la cámara (con cuánta luz había),
    sin ese dato, como la deja WhatsApp, y con la fecha y el lugar de DIA_CON_SOL. `marca` es dónde está el Sol."""
    salida = {}
    for nombre, datos in (("solo_foto", dict(exposicion=exposicion)), ("sin_datos", {}),
                          ("con_fecha", dict(DIA_CON_SOL, exposicion=exposicion))):
        r = analisis.analizar(ruta.read_bytes(), _cat, _modelo, **datos).respuesta
        salida[nombre] = dict(respuesta=_dice(r["sol"]), en_su_lugar=_en_su_lugar(r, "sun", marca), luna=_dice(r["luna"]))
    return salida


def explicacion(ruta: Path) -> list[dict]:
    """Lo que dice el paso 6 de una foto, dos veces: sin saber nada más, y con la fecha y el lugar de NOCHE_CON_LUNA, que casi
    nunca son los de la foto. `ahora` es siempre la misma noche, para que las cifras no cambien de un día a otro."""
    ahora = metadatos.fecha_con_zona(NOCHE_CON_LUNA["fecha"])
    salida = []
    for datos in ({}, NOCHE_CON_LUNA):
        r = analisis.analizar(ruta.read_bytes(), _cat, _modelo, ahora=ahora, **datos).respuesta
        noche = r["recomendacion"]
        salida.append(dict(
            datos=len(revisar.datos(r, _cat)), sin_respaldo=revisar.sin_respaldo(r, _cat),
            facilidad=revisar.facilidad(" ".join(revisar.textos(r))), recomendaciones=len(noche["lista"]),
            palabras_resultado=len(" ".join([*revisar.de_la_foto(r), *revisar.de_la_noche(noche, 1)]).split()),
            palabras_noche=len(" ".join(revisar.de_la_noche(noche)).split())))
    return salida


def separacion(a: list[float], b: list[float]) -> float:
    """Grados entre dos direcciones del cielo dadas como [ascensión recta, declinación]."""
    (ra1, de1), (ra2, de2) = np.radians(a), np.radians(b)
    cos = math.sin(de1) * math.sin(de2) + math.cos(de1) * math.cos(de2) * math.cos(ra1 - ra2)
    return math.degrees(math.acos(max(-1.0, min(1.0, cos))))


def resumen(casos: list[dict]) -> dict:
    """Las cifras de un grupo de cielos simulados."""
    ok = [c for c in casos if c["reconocida"]]
    mal = [c for c in ok if c["error_grados"] > ERROR_MAXIMO]
    con10 = [c for c in casos if c["estrellas"] >= 10]
    errores = [c["error_px"] for c in ok if c["error_grados"] <= ERROR_MAXIMO]
    return dict(casos=len(casos), reconocidos=len(ok), tasa=round(len(ok) / len(casos), 4), equivocados=len(mal),
                tasa_10=round(sum(c["reconocida"] for c in con10) / len(con10), 4) if con10 else None,
                casos_10=len(con10), error_px_medio=round(float(np.mean(errores)), 3) if errores else None)


def resumen_espejo(casos: list[dict]) -> dict:
    return dict(casos=len(casos), aceptados=sum(c["aceptada"] for c in casos),
                mayor_evidencia=round(max(c["evidencia"] for c in casos), 1),
                evidencias=[round(c["evidencia"], 1) for c in casos])


def resumen_luna(fotos: list[dict], casos: list[dict]) -> dict:
    """En cuántas fotos con la Luna la encontró, y a cuántos focos los confundió con ella y qué tan seguro estaba."""
    lunas = [c for f, c in zip(fotos, casos, strict=True) if f["clase"] == "luna"]
    focos = [c for f, c in zip(fotos, casos, strict=True) if f["clase"] == "foco"]
    salida = dict(lunas=len(lunas), focos=len(focos))
    for dato in ("solo_foto", "con_fecha"):
        salida[dato] = dict(reconocidas=sum(c[dato]["en_su_lugar"] is True for c in lunas),
                            otra_luz=sum(c[dato]["en_su_lugar"] is False for c in lunas),
                            focos_parece=sum(c[dato]["respuesta"] == cuerpos.PARECE for c in focos),
                            focos_seguro=sum(c[dato]["respuesta"] in SEGURAS for c in focos),
                            por_el_sol=sum(bool(c[dato]["sol"]) for c in casos))
    return salida


def resumen_sol(fotos: list[dict], casos: list[dict]) -> dict:
    """En cuántas fotos con el Sol lo encontró, y en cuántas sin él dijo que estaba y qué tan seguro."""
    soles = [c for f, c in zip(fotos, casos, strict=True) if f["clase"] == "sol"]
    otras = [c for f, c in zip(fotos, casos, strict=True) if f["clase"] == "otra"]
    salida = dict(soles=len(soles), otras=len(otras))
    for dato in ("solo_foto", "sin_datos", "con_fecha"):
        salida[dato] = dict(reconocidos=sum(c[dato]["en_su_lugar"] is True for c in soles),
                            otra_luz=sum(c[dato]["en_su_lugar"] is False for c in soles),
                            otras_parece=sum(c[dato]["respuesta"] == cuerpos.PARECE for c in otras),
                            otras_seguro=sum(c[dato]["respuesta"] in SEGURAS for c in otras),
                            por_la_luna=sum(c[dato]["luna"] in (*SEGURAS, cuerpos.PARECE) for c in casos))
    return salida
