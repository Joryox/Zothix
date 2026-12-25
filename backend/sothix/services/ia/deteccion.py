"""Paso 3 · Encontrar las estrellas: los puntos de luz de la foto, con su posición exacta y su brillo.

Visión por computadora clásica, sin red neuronal:
1. Fondo. Se parte la imagen en cuadros de 32 × 32 píxeles y se toma la mediana de cada uno (la mediana ignora las
   pocas estrellas del cuadro). Así se estima el resplandor del cielo, que cambia de un lado a otro de la foto, y se
   resta. Queda el «residuo»: solo lo que sobresale del fondo. Es la idea del programa astronómico SExtractor.
2. Ruido. Se mide con la MAD (mediana de las desviaciones absolutas): σ ≈ 1.4826 · MAD. A diferencia de la
   desviación estándar, unas cuantas estrellas brillantes no la inflan.
3. Umbral. Todo píxel con residuo mayor que 5σ es candidato; los vecinos se agrupan en manchas (componentes
   conexas) y en cada mancha se cuentan sus máximos locales.
4. Filtro. Una estrella es una mancha pequeña, redonda y con un solo pico. Se descartan las grandes (la Luna, focos,
   ventanas), las alargadas (cables, orillas de techos, rastros de aviones), las de varios picos (nubes iluminadas)
   y las que caen fuera del cielo (lo dice el paso 2).
5. Medida. El centro de cada estrella es el centro de masa de su brillo (con precisión de una fracción de píxel) y su
   brillo total es la suma del residuo. Se ordenan de la más brillante a la más débil.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage


@dataclass
class Deteccion:
    xy: np.ndarray            # (N, 2) centro de cada estrella, de la más brillante a la más débil
    flujo: np.ndarray         # (N,) brillo total
    pico: np.ndarray          # (N,) brillo del píxel más alto (0–1)
    snr: np.ndarray           # (N,) cuántas veces el ruido mide el pico
    sigma: float              # ruido del fondo
    umbral: float
    brillo_fondo: float       # mediana del fondo del cielo (0 negro, 1 blanco)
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


def fondo_por_bloques(imagen: np.ndarray, cielo: np.ndarray | None = None, bloque: int = 32) -> np.ndarray:
    """Mapa del brillo del fondo: mediana por cuadros de 32 × 32 px, un filtro de mediana 3 × 3 sobre los cuadros (quita
    los que tapa una luz grande) y se interpola de vuelta al tamaño original. Con la máscara del cielo, cada mediana
    usa solo píxeles de cielo (si no, junto a un techo oscuro el fondo saldría más bajo de lo que es) y los cuadros
    sin cielo toman el valor del cuadro de cielo más cercano."""
    h, w = imagen.shape
    ph, pw = (-h) % bloque, (-w) % bloque
    ext = np.pad(imagen.astype(np.float64), ((0, ph), (0, pw)), mode="edge")
    H, W = ext.shape[0] // bloque, ext.shape[1] // bloque
    cuadros = ext.reshape(H, bloque, W, bloque)
    if cielo is None or not cielo.any():
        medianas = np.median(cuadros, axis=(1, 3))
    else:
        solo_cielo = np.where(np.pad(cielo, ((0, ph), (0, pw)), mode="edge").reshape(H, bloque, W, bloque),
                              cuadros, np.nan)
        bloques = np.transpose(solo_cielo, (0, 2, 1, 3)).reshape(H, W, bloque * bloque)  # (fila, columna, píxeles)
        hay = (~np.isnan(bloques)).sum(axis=2) >= bloque * bloque // 8   # al menos 1/8 del cuadro es cielo
        medianas = np.full((H, W), np.nan)
        medianas[hay] = np.nanmedian(bloques[hay], axis=1)
        if not hay.all():  # cuadros sin cielo: el valor del cuadro con cielo más cercano
            _, (fi, co) = ndimage.distance_transform_edt(~hay, return_indices=True)
            medianas = medianas[fi, co]
    medianas = ndimage.median_filter(medianas, size=3, mode="nearest")
    fondo = ndimage.zoom(medianas, bloque, order=1, mode="nearest")[:h, :w]
    return ndimage.gaussian_filter(fondo, sigma=bloque / 2)


def detectar(imagen: np.ndarray, cielo: np.ndarray | None = None, k_sigma: float = 5.0) -> Deteccion:
    """Encuentra las estrellas de una imagen en gris (0–1). `cielo` (opcional) es una máscara del mismo tamaño con
    True donde hay cielo: el fondo y el ruido se miden solo ahí y se descartan las manchas que caen fuera del cielo
    o pegadas a su orilla (a menos de 6 px), donde el fondo es menos confiable."""
    fondo = fondo_por_bloques(imagen, cielo)
    residuo = imagen - fondo
    interior = ndimage.binary_erosion(cielo, iterations=6) if cielo is not None and cielo.any() else None
    zona = residuo[cielo] if cielo is not None and cielo.any() else residuo
    mad = float(np.median(np.abs(zona - np.median(zona))))
    sigma = max(1.4826 * mad, 0.5 / 255)   # piso: medio nivel de gris, para imágenes sin ruido (sintéticas)
    umbral = k_sigma * sigma
    mascara = residuo > umbral
    etiquetas, n = ndimage.label(mascara)
    rechazadas = dict(grandes=0, alargadas=0, varios_picos=0, fuera_del_cielo=0)
    if not n:
        vacio = np.empty(0)
        return Deteccion(np.empty((0, 2)), vacio, vacio, vacio, sigma, umbral,
                         float(np.median(fondo[cielo] if cielo is not None and cielo.any() else fondo)), 0, rechazadas)
    picos = (residuo == ndimage.maximum_filter(residuo, size=5)) & mascara
    indices = np.arange(1, n + 1)
    areas = ndimage.sum_labels(mascara, etiquetas, indices)
    n_picos = ndimage.sum_labels(picos, etiquetas, indices)
    maximos = ndimage.maximum(residuo, etiquetas, indices)
    positivo = np.clip(residuo, 0, None)
    flujos = ndimage.sum_labels(positivo, etiquetas, indices)
    centros = np.array(ndimage.center_of_mass(positivo, etiquetas, indices)).reshape(-1, 2)
    cajas = ndimage.find_objects(etiquetas)
    area_max = max(60, int(imagen.size * 1.5e-4))   # ~120 px en una imagen de 1024 × 768
    elegidas = []
    for k in range(n):
        alto = cajas[k][0].stop - cajas[k][0].start
        ancho = cajas[k][1].stop - cajas[k][1].start
        if areas[k] > area_max:
            rechazadas["grandes"] += 1
        elif areas[k] >= 6 and max(alto, ancho) / max(1, min(alto, ancho)) > 3:
            rechazadas["alargadas"] += 1
        elif n_picos[k] > 2:
            rechazadas["varios_picos"] += 1
        elif interior is not None and not interior[min(int(round(centros[k, 0])), imagen.shape[0] - 1),
                                                   min(int(round(centros[k, 1])), imagen.shape[1] - 1)]:
            rechazadas["fuera_del_cielo"] += 1
        else:
            elegidas.append(k)
    elegidas = np.array(elegidas, dtype=int)
    orden = elegidas[np.argsort(-flujos[elegidas])] if len(elegidas) else elegidas
    xy = centros[orden][:, ::-1] if len(orden) else np.empty((0, 2))   # (fila, columna) → (x, y)
    return Deteccion(xy=xy, flujo=flujos[orden], pico=maximos[orden], snr=maximos[orden] / sigma, sigma=sigma,
                     umbral=umbral, brillo_fondo=float(np.median(fondo[cielo] if cielo is not None and cielo.any()
                                                                  else fondo)),
                     manchas=int(n), rechazadas=rechazadas)
