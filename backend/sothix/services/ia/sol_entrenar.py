"""Cómo aprenden las redes que reconocen el Sol (sol.py). Lo usa `python manage.py entrenar_sol`.

Cada foto de la lista se convierte en ejemplos: las luces que podrían ser el Sol, y cuál lo es. La red ve muchas veces cada
luz y corrige un poco sus pesos cada vez que se equivoca. Se entrenan tres redes, que empiezan con pesos distintos y ven las
luces en otro orden: se equivocan en fotos distintas, y al promediarlas fallan menos que una sola.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from sothix.services.ia import metadatos, segmentacion
from sothix.services.ia.deteccion import gris
from sothix.services.ia.sol import crear_red, mirar, preparar, proponer

PARTES = 6         # de la validación cruzada
_datos: dict = {}  # lo que necesita cada proceso (`iniciar`)


@dataclass
class Ejemplo:
    """Una foto de la lista, con las luces que se propusieron en ella."""
    archivo: str
    con_sol: bool
    fondo: float           # qué tan claro salió el cielo (0 negro, 1 blanco)
    miradas: np.ndarray    # (luces, 2, 4, 32, 32), de 0 a 255
    tamano: np.ndarray     # (luces, 1)
    es_sol: np.ndarray     # (luces,) 1 = es el Sol, 0 = no lo es


def ejemplo(archivo: str, rgb: np.ndarray, cielo: np.ndarray, marca: list[float] | None) -> Ejemplo | None:
    """Prepara una foto para aprender. `marca` es el Sol señalado a mano: su centro y su radio, en partes del ancho y del alto.
    Las luces que apenas lo tocan se quitan: no son buen ejemplo de nada."""
    foto = preparar(rgb, cielo)
    propuestas, respuestas = proponer(foto), []
    for p in propuestas:
        if marca is None:
            respuestas.append(0)
            continue
        alto, ancho = foto.shape[:2]
        radio = marca[2] * ancho
        lejos = math.hypot(p.columna - marca[0] * ancho, p.fila - marca[1] * alto)
        es = lejos <= max(0.7 * radio, 4) and max(p.radio, 3) < 2.6 * max(radio, 3)
        respuestas.append(1 if es else 0 if lejos > max(3 * radio, 15) else -1)
    sirven = [k for k, r in enumerate(respuestas) if r >= 0]
    if not sirven:
        return None
    miradas, tamano = mirar(foto, [propuestas[k] for k in sirven])
    fondo = float(np.median(gris(rgb)[cielo])) if cielo.any() else 0.0
    return Ejemplo(archivo, marca is not None, fondo, np.round(miradas * 255).clip(0, 255).astype(np.uint8), tamano,
                   np.array([respuestas[k] for k in sirven]))


def entrenar(ejemplos: list[Ejemplo], semilla: int, pasos: int = 500):
    """Enseña a una red a separar el Sol de las demás luces. En cada paso ve 40 luces que son el Sol y 120 que no, y corrige
    un poco sus pesos. Cada luz se le muestra distinta cada vez (en espejo, más clara o más oscura, con otro tono, un poco
    movida) para que no se aprenda las fotos de memoria."""
    import torch

    torch.manual_seed(semilla)
    azar = np.random.default_rng(semilla)
    miradas, tamano = np.concatenate([e.miradas for e in ejemplos]), np.concatenate([e.tamano for e in ejemplos])
    es_sol = np.concatenate([e.es_sol for e in ejemplos])
    # Todas las fotos cuentan casi igual, aunque en unas haya 3 luces y en otras 20.
    de = np.repeat(np.arange(len(ejemplos)), [len(e.es_sol) for e in ejemplos])
    grupos = []
    for clase, cuantas, exponente in ((1, 40, 1.0), (0, 120, 0.5)):
        cuales = np.flatnonzero(es_sol == clase)
        peso = np.bincount(de[cuales], minlength=len(ejemplos))[de[cuales]] ** -exponente
        grupos.append((cuales, cuantas, peso / peso.sum()))
    red = crear_red().train()
    paso = torch.optim.AdamW(red.parameters(), lr=2e-3, weight_decay=1e-2)
    ritmo = torch.optim.lr_scheduler.OneCycleLR(paso, 4e-3, total_steps=pasos)
    for _ in range(pasos):
        k = np.concatenate([azar.choice(c, n, p=p) for c, n, p in grupos])
        x = miradas[k].astype(np.float32) / 255
        espejo = azar.random(len(k)) < 0.5
        x[espejo] = x[espejo][..., ::-1]
        luz = azar.uniform(0.85, 1.15, (len(k), 1, 1, 1, 1)) * azar.uniform(0.93, 1.07, (len(k), 1, 3, 1, 1))
        x[:, :, :3] = np.clip(x[:, :, :3] * luz, 0, 1)
        x[:, 0] = np.roll(x[:, 0], azar.integers(-2, 3, 2), axis=(2, 3))
        dice = red(torch.from_numpy(x), torch.from_numpy(tamano[k]))
        verdad = torch.from_numpy(es_sol[k].astype(np.float32)) * 0.97 + 0.01
        paso.zero_grad()
        torch.nn.functional.binary_cross_entropy_with_logits(dice, verdad).backward()
        paso.step()
        ritmo.step()
    return red.eval()


# ---------------------------------------------------------------- en varios procesos a la vez


def repartir(con_sol: np.ndarray) -> np.ndarray:
    """En qué parte de la validación cruzada va cada foto. En todas hay la misma proporción de fotos con el Sol, y como cada
    foto es de un autor distinto, no hay fotos parecidas en dos partes."""
    parte, azar = np.empty(len(con_sol), int), np.random.default_rng(0)
    for clase in (True, False):
        cuales = azar.permutation(np.flatnonzero(con_sol == clase))
        parte[cuales] = np.arange(len(cuales)) % PARTES
    return parte


def iniciar(hilos: int, cosas: dict) -> None:
    """Prepara cada proceso: cuántos hilos usa y los datos que va a necesitar."""
    import torch

    torch.set_num_threads(hilos)
    _datos.update(cosas)
    if "modelo" in cosas:
        _datos["modelo"] = segmentacion.Modelo.desde_bytes(*cosas["modelo"])


def leer(carpeta: Path, f: dict) -> Ejemplo | None:
    foto = metadatos.preparar((carpeta / f["archivo"]).read_bytes())
    return ejemplo(f["archivo"], foto.rgb, segmentacion.separar(foto.rgb, _datos["modelo"]).mascara, f["sol"])


def una_red(semilla: int, fuera: int | None) -> dict[str, np.ndarray]:
    """Los pesos de una red entrenada sin las fotos de la parte `fuera` (None = con todas)."""
    red = entrenar([e for e, p in zip(_datos["ejemplos"], _datos["parte"], strict=True) if p != fuera], semilla)
    return {n: v.numpy() for n, v in red.state_dict().items()}
