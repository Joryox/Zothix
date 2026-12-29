"""Paso 3 en una foto de día · Buscar el Sol.

No basta con buscar «lo más claro»: una nube, el horizonte al atardecer o un foco también lo son. Y el Sol cambia mucho:
blanco a mediodía, rojo entre la bruma, con rayos entre las ramas, a la mitad detrás de un cerro. Se hace en tres partes:
1. Proponer. En toda la foto se buscan los puntos que brillan más que lo que tienen alrededor, de cinco tamaños distintos.
2. Medir. De cada uno se saca su mancha clara, para saber dónde está su centro y qué tan grande es.
3. Decidir. Tres redes neuronales pequeñas miran cada luz dos veces: de cerca (ella y su orilla) y de lejos (lo que la
   rodea). Cada red dice de 0 a 1 qué tanto se parece al Sol y se promedian. Se queda la luz que más se parece.

Las redes aprendieron con fotos de Wikimedia Commons en las que ya está marcado dónde sale el Sol, y con otras sin él:
nubes, focos, la Luna y atardeceres con el Sol ya escondido. La lista está en tests/fotos/sol/aprendizaje.json. Cómo
aprenden está en sol_entrenar.py; sus pesos se guardan en sol.npz.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np
from scipy import ndimage

from sothix.services.ia.deteccion import LuzGrande, gris

PESOS = Path(__file__).with_name("sol.npz")
# Los cinco tamaños que se buscan, en partes del lado largo de la foto, y cuántas veces se reduce la foto para cada uno.
TAMANOS = {1: (0.005, 0.01), 4: (0.02, 0.04, 0.08)}
RESALTA = 0.015            # cuánto más brilla el punto que lo que tiene alrededor
PROPUESTAS = 20            # se miden las 20 luces que más resaltan
CORTES = (0.5, 0.7, 0.85)  # la orilla de la mancha: a la mitad del camino entre el brillo de afuera y el de adentro, o más
LADO = 32                  # cada mirada es un cuadro de 32 × 32 puntos
CERCA, LEJOS = 6.0, 0.6    # la de cerca mide 6 radios de la luz; la de lejos, el 60 % del lado largo de la foto
REDES = 3
# Los dos cortes salen de la validación cruzada (docs/generado/sol.json). Desde el primero se dice «Parece»: es el que deja
# menos errores, contando los soles perdidos y las falsas alarmas. Desde el segundo se puede decir «Casi seguro»: solo se
# equivocó en 3 de las 546 fotos de día sin el Sol.
SE_PARECE, SE_PARECE_MUCHO = 0.65, 0.95


@dataclass(frozen=True)
class Propuesta:
    """Una luz que podría ser el Sol, medida en la foto reducida a la mitad."""
    fila: float
    columna: float
    radio: float


# ---------------------------------------------------------------- proponer y medir


def _reducir(imagen: np.ndarray, veces: int) -> np.ndarray:
    """La foto más chica: cada punto es el promedio de un cuadro de veces × veces píxeles."""
    alto, ancho = (lado // veces for lado in imagen.shape[:2])
    recorte = imagen[:alto * veces, :ancho * veces]
    return recorte.reshape(alto, veces, ancho, veces, *imagen.shape[2:]).mean(axis=(1, 3), dtype=np.float32)


def _con_su_luz(brillo: np.ndarray, cielo: np.ndarray) -> np.ndarray:
    """El cielo del paso 2 más lo que lo toca y brilla igual o más que él. Hace falta porque el paso 2 aprendió con fotos de
    noche, y de día suele dejar fuera al Sol."""
    zonas, n = ndimage.label(cielo | (brillo >= np.median(brillo[cielo])))
    tocan = np.zeros(n + 1, dtype=bool)
    tocan[np.unique(zonas[cielo])] = True
    tocan[0] = False
    return ndimage.binary_fill_holes(tocan[zonas])


def _puntos(canales: dict[str, np.ndarray], cielo: np.ndarray) -> list[tuple]:
    """Los puntos que resaltan, del que más al que menos: cuánto, en qué canal, su tamaño, su fila y su columna.
    La foto se desenfoca cada vez el doble; un punto resalta de cierto tamaño si brilla más en una versión que en la
    siguiente. Se hace dos veces: mirando solo el cielo, para que un techo negro no haga resaltar su orilla, y mirando toda
    la foto, por si el Sol quedó fuera del cielo."""
    largo, puntos = max(cielo.shape), []
    for veces, tamanos in TAMANOS.items():      # las luces grandes se buscan en una foto más chica: es más rápido
        claro = _reducir(cielo, veces)
        anchos = [t * largo / veces for t in (*tamanos, 2 * tamanos[-1])]
        lejos_del_cielo = ndimage.maximum_filter(claro, 2 * max(1, 3 // veces) + 1) <= 0.3
        divisores = [np.maximum(ndimage.gaussian_filter(claro, a, truncate=2.5), 0.05) for a in anchos]
        for solo_cielo in (True, False):
            for nombre in canales if solo_cielo else ("gris", "rojo"):
                canal = _reducir(canales[nombre], veces)
                niveles = [ndimage.gaussian_filter(canal * claro, a, truncate=2.5) / d for a, d in
                           zip(anchos, divisores, strict=True)] if solo_cielo else \
                    [ndimage.gaussian_filter(canal, a, truncate=2.5) for a in anchos]
                for tamano, ancho, fina, gruesa in zip(tamanos, anchos, niveles, niveles[1:], strict=False):
                    resalta = fina - gruesa
                    if solo_cielo:
                        resalta[lejos_del_cielo] = -1
                    vecinos = 2 * max(1, int(1.2 * ancho)) + 1
                    filas, columnas = np.nonzero((resalta > RESALTA) &
                                                 (resalta == ndimage.maximum_filter(resalta, vecinos)))
                    for k in np.argsort(-resalta[filas, columnas])[:3]:
                        puntos.append((float(resalta[filas[k], columnas[k]]) * (1.0 if solo_cielo else 0.6), nombre, tamano,
                                       veces * filas[k] + (veces - 1) / 2, veces * columnas[k] + (veces - 1) / 2))
    return sorted(puntos, key=lambda p: -p[0])


def _mancha(canal: np.ndarray, fila: float, columna: float, corte: float, tope: float):
    """La mancha clara que rodea al punto: lo que pasa el corte y está unido a él, sin buscar más lejos que el tope.
    Devuelve su centro, su radio y si llegó al tope."""
    f0, c0 = max(0, int(fila - tope)), max(0, int(columna - tope))
    zonas, _ = ndimage.label(canal[f0:int(fila + tope) + 1, c0:int(columna + tope) + 1] >= corte)
    suya = zonas[min(int(fila) - f0, zonas.shape[0] - 1), min(int(columna) - c0, zonas.shape[1] - 1)]
    if not suya:
        return None
    filas, columnas = np.nonzero(zonas == suya)
    lado = max(np.ptp(filas), np.ptp(columnas)) + 1
    return filas.mean() + f0, columnas.mean() + c0, math.sqrt(len(filas) / math.pi), lado >= 1.9 * tope


def proponer(foto: np.ndarray) -> list[Propuesta]:
    """Las luces que podrían ser el Sol. Recibe la foto como la deja `preparar`: rojo, verde, azul y cielo."""
    canales = dict(gris=gris(foto[..., :3]), rojo=foto[..., 0], blanco=foto[..., :3].min(axis=2))
    cielo, largo, salida = foto[..., 3], max(foto.shape), []
    for _, nombre, tamano, fila, columna in _puntos(canales, cielo):
        if len(salida) == PROPUESTAS:
            break
        canal, radio = canales[nombre], 1.2 * tamano * largo
        ventana = tuple(slice(max(0, int(c - 3 * radio - 4)), int(c + 3 * radio + 5)) for c in (fila, columna))
        pedazo = canal[ventana]
        y, x = np.ogrid[tuple(slice(v.start, v.start + n) for v, n in zip(ventana, pedazo.shape, strict=True))]
        lejos = np.hypot(y - fila, x - columna)
        alrededor = (lejos > 1.8 * radio) & (lejos <= 3 * radio + 4) & ((cielo[ventana] > 0.5) | (y < fila))
        if alrededor.sum() < 8:
            continue
        dentro = float(np.quantile(pedazo[lejos <= max(1.5, radio / 2)], 0.75))
        fuera = float(np.median(pedazo[alrededor]))
        mancha = None
        for parte in CORTES if dentro - fuera >= 0.01 else ():
            otra = _mancha(canal, fila, columna, fuera + parte * (dentro - fuera), 5 * radio + 4)
            if otra is None:
                break
            mancha = otra       # si se junta con otra luz (su reflejo en el agua), el corte sube hasta separarlas
            if math.hypot(mancha[0] - fila, mancha[1] - columna) < max(0.8 * radio, 3) and mancha[2] < 2.2 * radio and \
                    not mancha[3]:
                break
        if mancha and not any(math.hypot(mancha[0] - o.fila, mancha[1] - o.columna) < max(0.3 * mancha[2], 1.5) and
                              0.75 < mancha[2] / o.radio < 1.33 for o in salida):
            salida.append(Propuesta(*mancha[:3]))
    return salida


# ---------------------------------------------------------------- mirar y decidir


def _mirada(fotos: dict[int, np.ndarray], p: Propuesta, lado: float) -> np.ndarray:
    """(4, 32, 32): un cuadro de la foto con la luz al centro, reducido o ampliado a 32 × 32 puntos. `fotos` guarda la foto
    ya reducida tantas veces, para no repetir ese trabajo con cada luz."""
    paso = lado / LADO
    veces = max(1, int(paso))
    if veces not in fotos:
        fotos[veces] = _reducir(fotos[1], veces)
    chica = fotos[veces]
    filas, columnas = (((np.arange(LADO) + 0.5) * paso + centro - lado / 2 - (veces - 1) / 2) / veces
                       for centro in (p.fila, p.columna))
    donde = np.meshgrid(filas, columnas, indexing="ij")
    return np.stack([ndimage.map_coordinates(chica[..., k], donde, order=1, mode="nearest") for k in range(4)])


def mirar(foto: np.ndarray, propuestas: list[Propuesta]) -> tuple[np.ndarray, np.ndarray]:
    """Lo que ven las redes: las dos miradas de cada luz y qué tan grande es."""
    largo, fotos = max(foto.shape), {1: foto}
    miradas = np.stack([[_mirada(fotos, p, CERCA * max(p.radio, 2)), _mirada(fotos, p, LEJOS * largo)] for p in propuestas])
    return miradas.astype(np.float32), np.array([[math.log(100 * p.radio / largo)] for p in propuestas], np.float32)


def crear_red():
    """Red pequeña (90 000 pesos). Cada mirada pasa por tres capas que buscan formas cada vez más grandes; al final se juntan
    las dos con el tamaño de la luz y sale un número: qué tanto se parece al Sol."""
    import torch
    from torch import nn

    def ojo() -> nn.Sequential:
        capas = []
        for entrada, salida in ((4, 16), (16, 32), (32, 48)):
            capas += [nn.Conv2d(entrada, salida, 3, padding=1), nn.BatchNorm2d(salida), nn.ReLU(), nn.MaxPool2d(2)]
        return nn.Sequential(*capas, nn.Flatten(), nn.Dropout(0.3), nn.Linear(48 * 4 * 4, 32), nn.ReLU())

    class Red(nn.Module):
        def __init__(self):
            super().__init__()
            self.cerca, self.lejos = ojo(), ojo()
            self.juntar = nn.Sequential(nn.Dropout(0.3), nn.Linear(65, 32), nn.ReLU(), nn.Linear(32, 1))

        def forward(self, miradas, tamano):
            return self.juntar(torch.cat([self.cerca(miradas[:, 0]), self.lejos(miradas[:, 1]), tamano], dim=1))[:, 0]

    return Red()


def parecido(redes: list, miradas: np.ndarray, tamano: np.ndarray) -> np.ndarray:
    """De 0 a 1, qué tanto se parece cada luz al Sol. Cada red la mira al derecho y como en un espejo, y se promedia."""
    import torch

    with torch.no_grad():
        x = torch.from_numpy(miradas.astype(np.float32) / 255 if miradas.dtype == np.uint8 else miradas)
        t = torch.from_numpy(tamano)
        return torch.sigmoid(sum(red(v, t) for red in redes for v in (x, x.flip(-1))) / (2 * len(redes))).numpy()


def armar(pesos: dict[str, np.ndarray]):
    """Una red lista para usarse, con esos pesos."""
    import torch

    red = crear_red()
    red.load_state_dict({n: torch.from_numpy(np.asarray(pesos[n], dtype=v.numpy().dtype)) for n, v in red.state_dict().items()})
    return red.eval()


def guardar_redes(redes: list[dict[str, np.ndarray]]) -> None:
    """Los pesos de las tres redes en un archivo, con la mitad de decimales: no cambia la respuesta y pesa la mitad."""
    np.savez_compressed(PESOS, **{f"{k}.{n}": v.astype(np.float16) if v.dtype == np.float32 else v
                                  for k, red in enumerate(redes) for n, v in red.items()})


@lru_cache(maxsize=1)
def cargar_redes() -> list:
    with np.load(PESOS) as pesos:
        return [armar({n.partition(".")[2]: pesos[n] for n in pesos.files if n.startswith(f"{k}.")}) for k in range(REDES)]


def preparar(rgb: np.ndarray, cielo: np.ndarray) -> np.ndarray:
    """La foto reducida a la mitad, con cuatro capas: rojo, verde, azul y cielo."""
    chica = _reducir(rgb, 2)
    return np.dstack([chica, _con_su_luz(gris(chica), _reducir(cielo, 2) > 0.5).astype(np.float32)])


def luz_del_sol(rgb: np.ndarray, cielo: np.ndarray) -> LuzGrande | None:
    """La luz de la foto que más se parece al Sol, con su parecido de 0 a 1, o None si ninguna resalta."""
    if not cielo.any():
        return None
    foto = preparar(rgb, cielo)
    propuestas = proponer(foto)
    if not propuestas:
        return None
    puntos = parecido(cargar_redes(), *mirar(foto, propuestas))
    p = propuestas[int(np.argmax(puntos))]
    brillo = foto[int(p.fila), int(p.columna), :3].mean()
    x, y, diametro = (round(float(v), 1) for v in (2 * p.columna + 0.5, 2 * p.fila + 0.5, 4 * p.radio))
    return LuzGrande(x=x, y=y, diametro=diametro, brillo=round(float(brillo), 2), parecido=round(float(puntos.max()), 2))
