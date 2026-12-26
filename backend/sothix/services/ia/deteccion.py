"""Paso 3 · Encontrar las estrellas: los puntos de luz de la foto, con su posición exacta y su brillo.

Visión por computadora clásica, sin red neuronal:
1. Resaltar los puntos. Se hacen dos copias borrosas de la foto: una apenas desenfocada (filtro gaussiano de 1 píxel) y
   otra más (3 píxeles). Al restarlas, lo que cambia despacio —el resplandor de la ciudad, una nube, la Vía Láctea— sale
   casi igual en las dos y se cancela; un punto de luz no. Es la «diferencia de gaussianas», la misma idea con la que el
   algoritmo SIFT encuentra puntos de interés. Cerca de un techo, la copia más borrosa promedia solo píxeles de cielo.
2. Ruido. Se mide con la MAD (mediana de las desviaciones absolutas): σ ≈ 1.4826 · MAD. A diferencia de la
   desviación estándar, unas cuantas estrellas brillantes no la inflan.
3. Umbral. Todo píxel que sobresale más de 5σ es candidato; los vecinos se agrupan en manchas (componentes conexas).
4. Filtro. Una estrella es una mancha pequeña, redonda y con un solo pico. Se descartan las alargadas (cables, orillas de
   techos, rastros de aviones), las de varios picos (nubes iluminadas) y las que caen fuera del cielo (lo dice el paso
   2). A una mancha grande se le mira el núcleo: si es pequeño y redondo es una estrella muy brillante con su
   resplandor (Sirio, Júpiter); si no, es la Luna o un foco y se descarta.
5. Medida. El centro de cada estrella es el centro de masa de su brillo (con precisión de una fracción de píxel) y su
   brillo es la suma de lo que sobresale. Se ordenan de la más brillante a la más débil.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage

SIGMA_FINA, SIGMA_ANCHA = 1.0, 3.0   # píxeles: los dos desenfoques que se restan
ORILLA = 6                           # píxeles: no se aceptan puntos tan cerca de un techo o un árbol
ALARGADA = 3.0                       # largo entre ancho a partir del cual una mancha no es una estrella


@dataclass
class Deteccion:
    xy: np.ndarray            # (N, 2) centro de cada estrella, de la más brillante a la más débil
    flujo: np.ndarray         # (N,) brillo total
    pico: np.ndarray          # (N,) cuánto sobresale su píxel más alto (0–1)
    snr: np.ndarray           # (N,) cuántas veces el ruido mide el pico
    sigma: float              # ruido, después de restar los dos desenfoques
    umbral: float
    brillo_fondo: float       # mediana del brillo del cielo (0 negro, 1 blanco)
    manchas: int              # manchas que pasaron el umbral (antes del filtro)
    rechazadas: dict[str, int] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.flujo)

    def como_lista(self, maximo: int = 300) -> list[dict]:
        return [dict(x=round(float(x), 2), y=round(float(y), 2), flujo=round(float(f), 4), snr=round(float(s), 1))
                for (x, y), f, s in zip(self.xy[:maximo], self.flujo[:maximo], self.snr[:maximo], strict=True)]


def gris(rgb: np.ndarray) -> np.ndarray:
    """Luminancia (fórmula de la televisión, ITU-R BT.601): 0.299·R + 0.587·G + 0.114·B."""
    return (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.float32)


def resaltar_puntos(imagen: np.ndarray, cielo: np.ndarray) -> np.ndarray:
    """Diferencia de gaussianas: la foto poco desenfocada menos la foto más desenfocada. Fuera del cielo vale 0, y el
    promedio ancho usa solo píxeles de cielo (se divide entre cuánto cielo hay bajo el filtro) para que un techo oscuro
    no haga parecer brillante al cielo que tiene pegado."""
    cuanto = ndimage.gaussian_filter(cielo.astype(np.float32), SIGMA_ANCHA)
    ancha = ndimage.gaussian_filter(np.where(cielo, imagen, 0).astype(np.float32), SIGMA_ANCHA)
    fina = ndimage.gaussian_filter(imagen.astype(np.float32), SIGMA_FINA)
    return np.where(cielo, fina - ancha / np.maximum(cuanto, 1e-3), 0.0)


def _nucleo(mancha: np.ndarray, realce: np.ndarray, area_max: int) -> tuple[float, float] | None:
    """El centro del núcleo de una mancha grande (los píxeles que pasan de la mitad de su pico) si es uno solo, pequeño
    y redondo, como el de una estrella muy brillante; None si no lo es."""
    partes, n = ndimage.label(mancha & (realce > 0.5 * realce[mancha].max()))
    areas = ndimage.sum_labels(partes > 0, partes, np.arange(1, n + 1))
    k = int(np.argmax(areas))
    caja = ndimage.find_objects(partes)[k]
    alto, ancho = caja[0].stop - caja[0].start, caja[1].stop - caja[1].start
    unico = areas.sum() <= 1.35 * areas[k]
    redondo = max(alto, ancho) <= 1.8 * min(alto, ancho) and areas[k] >= 0.55 * alto * ancho
    return ndimage.center_of_mass(partes == k + 1) if unico and redondo and areas[k] <= 2 * area_max else None


def detectar(imagen: np.ndarray, cielo: np.ndarray | None = None, k_sigma: float = 5.0) -> Deteccion:
    """Encuentra las estrellas de una imagen en gris (0–1). `cielo` (opcional) es una máscara del mismo tamaño con
    True donde hay cielo: el fondo y el ruido se miden solo ahí, y se descarta lo que cae fuera del cielo o pegado a su
    orilla."""
    if cielo is None or not cielo.any():
        cielo = np.ones(imagen.shape, dtype=bool)
    realce = resaltar_puntos(imagen, cielo)
    zona = realce[cielo]
    mad = float(np.median(np.abs(zona - np.median(zona))))
    sigma = max(1.4826 * mad, 0.15 / 255)   # piso: una fracción de nivel de gris, para imágenes sin ruido (sintéticas)
    umbral = k_sigma * sigma
    mascara = realce > umbral
    etiquetas, n = ndimage.label(mascara)
    rechazadas = dict(grandes=0, alargadas=0, varios_picos=0, fuera_del_cielo=0)
    brillo_fondo = float(np.median(imagen[cielo]))
    if not n:
        vacio = np.empty(0)
        return Deteccion(np.empty((0, 2)), vacio, vacio, vacio, sigma, umbral, brillo_fondo, 0, rechazadas)
    interior = ndimage.binary_erosion(cielo, iterations=ORILLA)   # tampoco a la orilla de la foto
    indices = np.arange(1, n + 1)
    picos = (realce == ndimage.maximum_filter(realce, size=5)) & mascara
    areas = ndimage.sum_labels(mascara, etiquetas, indices)
    n_picos = ndimage.sum_labels(picos, etiquetas, indices)
    maximos = ndimage.maximum(realce, etiquetas, indices)
    flujos = ndimage.sum_labels(realce, etiquetas, indices)
    centros = np.array(ndimage.center_of_mass(realce, etiquetas, indices)).reshape(-1, 2)
    area_max = max(60, int(imagen.size * 1.5e-4))   # unos 120 px en una imagen de 1024 × 768
    elegidas = []
    for k, caja in enumerate(ndimage.find_objects(etiquetas)):
        alto, ancho = caja[0].stop - caja[0].start, caja[1].stop - caja[1].start
        if areas[k] > area_max or n_picos[k] > 2:
            nucleo = _nucleo(etiquetas[caja] == k + 1, realce[caja], area_max) if areas[k] <= 12 * area_max else None
            if nucleo is None or maximos[k] < 0.1:
                rechazadas["grandes" if areas[k] > area_max else "varios_picos"] += 1
                continue
            centros[k] = nucleo[0] + caja[0].start, nucleo[1] + caja[1].start
        elif areas[k] >= 6 and max(alto, ancho) > ALARGADA * min(alto, ancho):
            rechazadas["alargadas"] += 1
            continue
        fila, columna = (min(int(round(c)), lado - 1) for c, lado in zip(centros[k], imagen.shape, strict=True))
        if interior[fila, columna]:
            elegidas.append(k)
        else:
            rechazadas["fuera_del_cielo"] += 1
    elegidas = np.array(elegidas, dtype=int)
    orden = elegidas[np.argsort(-flujos[elegidas], kind="stable")] if len(elegidas) else elegidas
    xy = centros[orden][:, ::-1] if len(orden) else np.empty((0, 2))   # (fila, columna) → (x, y)
    return Deteccion(xy=xy, flujo=flujos[orden], pico=maximos[orden], snr=maximos[orden] / sigma, sigma=sigma,
                     umbral=umbral, brillo_fondo=brillo_fondo, manchas=int(n), rechazadas=rechazadas)
