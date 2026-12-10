"""¿La foto muestra el cielo? Filtro clásico (sin redes neuronales) para «Mira tu cielo».

Antes de contar estrellas hay que saber si la imagen es de verdad una foto del cielo: una captura de pantalla de
la propia app daba «374 estrellas». Se miden dos cosas fáciles de explicar:

1. Cielo arriba: en una foto del cielo, la mitad de arriba es cielo. Un píxel «parece cielo» si es liso (sin
   textura) y tiene color de cielo (oscuro, gris, azulado, o anaranjado de atardecer o de alumbrado). Además, el
   cielo es una sola zona que toca el borde de arriba: la pantalla de un monitor o una pared lisa en medio de la
   foto no cuentan. Un cuarto, una calle, un plato de comida o una cara llenan esa mitad de objetos y texturas.
2. Rectas perfectas: en una captura de pantalla el borde de una tarjeta o de un botón es una fila de píxeles
   idénticos, perfectamente horizontal o vertical. En una foto real el ruido de la cámara hace que nunca sean
   exactamente iguales, ni siquiera en un edificio.

Es cielo si pasa las dos. Funciones puras: solo numpy y scipy, sin red ni base de datos.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import ndimage

# Umbrales calibrados con 32 fotos reales de Wikimedia Commons y 42 capturas de la app (tests/fotos/CALIBRACION.md).
MIN_CIELO_ARRIBA = 0.60  # cielos: el más bajo da 0.63 (Luna entre nubes); el gato, 0.57; el resto de no cielos ≤ 0.51
MAX_RECTAS = 0.01        # las 32 fotos reales dan 0.000; la captura más baja, 0.033 (en JPEG); en PNG, 0.038
LADO_MINIMO = 32         # px; una imagen más pequeña no se puede juzgar

# Parámetros de las medidas (brillo de 0 a 1).
LADO_TEXTURA = 256       # la textura se mide siempre en una miniatura de este lado largo: misma escala en toda foto
GRADIENTE_LISO = 0.03    # cambio de brillo entre píxeles vecinos por debajo del cual un píxel es «liso»
BORDE_FUERTE = 0.04      # cambio por encima del cual hay un borde (un salto de unos 20 niveles de gris de 255)
TRAMO_RECTO = 15         # px seguidos que debe medir un borde perfecto para contar como recta
OSCURO = 0.25            # canal más brillante por debajo de esto: cielo de noche
GRIS = 0.15              # saturación por debajo de esto: nublado, nubes, neblina
CALIDO_TENUE = 0.50      # anaranjado más oscuro que esto: resplandor del alumbrado de noche
CALIDO_VIVO = 0.45       # anaranjado más saturado que esto: atardecer
CERO = 1e-6              # «exactamente cero» con números de punto flotante


@dataclass
class Veredicto:
    es_cielo: bool
    medidas: dict[str, float]  # {"cielo_arriba": 0.83, "rectas": 0.0}
    razones: list[str]         # por qué NO parece cielo (vacía si es cielo)


def _gris(rgb: np.ndarray) -> np.ndarray:
    """Brillo percibido (la misma fórmula que usa tu_cielo.mirar_foto)."""
    return 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]


def _gradiente(img: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Filtro de Sobel: cuánto cambia el brillo por píxel hacia la derecha (gx) y hacia abajo (gy)."""
    return ndimage.sobel(img, axis=1) / 8, ndimage.sobel(img, axis=0) / 8


def _miniatura(rgb: np.ndarray, lado: int) -> np.ndarray:
    """Reduce a `lado` px de lado largo: promedia bloques de k×k px y ajusta el resto con interpolación bilineal."""
    k = max(1, max(rgb.shape[:2]) // lado)
    alto, ancho = rgb.shape[0] // k * k, rgb.shape[1] // k * k
    promedio = rgb[:alto, :ancho].reshape(alto // k, k, ancho // k, k, 3).mean(axis=(1, 3))
    f = lado / max(promedio.shape[:2])
    return ndimage.zoom(promedio, (f, f, 1), order=1, grid_mode=True, mode="nearest")


def color_de_cielo(rgb: np.ndarray) -> np.ndarray:
    """Máscara de píxeles con color de cielo, según qué canal manda y cuánta saturación hay."""
    maximo, minimo = rgb.max(axis=-1), rgb.min(axis=-1)
    saturacion = maximo - minimo  # comparada con el máximo: 0 = gris, 1 = color puro
    oscuro = maximo < OSCURO
    gris = saturacion < GRIS * maximo
    azulado = rgb[..., 2] >= maximo  # manda el azul: cielo de día, crepúsculo, violeta
    calido = (rgb[..., 0] >= maximo) & ((maximo < CALIDO_TENUE) | (saturacion > CALIDO_VIVO * maximo))
    return oscuro | gris | azulado | calido  # fuera quedan verdes, amarillos y tonos piel, madera o papel


def cielo_arriba(rgb: np.ndarray) -> float:
    """Fracción de la mitad de arriba que es cielo liso, de color de cielo y unido al borde superior."""
    peq = _miniatura(rgb, LADO_TEXTURA)
    peq = peq[: peq.shape[0] // 2]
    sin_estrellas = ndimage.median_filter(_gris(peq), size=3)  # la mediana borra puntos (estrellas) y cables finos
    gx, gy = _gradiente(sin_estrellas)
    cielo = (np.hypot(gx, gy) < GRADIENTE_LISO) & color_de_cielo(peq)
    manchas, _ = ndimage.label(cielo)  # numera las zonas de cielo conectadas entre sí
    tocan_arriba = np.unique(manchas[0][manchas[0] > 0])
    return float(np.isin(manchas, tocan_arriba).mean())


def rectas_perfectas(rgb: np.ndarray) -> float:
    """Entre los bordes fuertes, fracción que es perfectamente horizontal o vertical en tramos de 15 px o más."""
    gx, gy = _gradiente(_gris(rgb))  # a resolución completa: reducir la imagen borraría la exactitud
    fuertes = np.hypot(gx, gy) > BORDE_FUERTE
    horizontales = (fuertes & (np.abs(gx) < CERO)).astype(np.uint8)  # a lo largo del borde no cambia nada
    verticales = (fuertes & (np.abs(gy) < CERO)).astype(np.uint8)
    # Apertura morfológica con una línea de 15 px: el mínimo de 15 vecinos en fila solo es 1 si los 15 son borde
    # (erosión); el máximo devuelve el tramo completo (dilatación). Quedan solo los tramos rectos de 15 px o más.
    horizontales = ndimage.maximum_filter1d(ndimage.minimum_filter1d(horizontales, TRAMO_RECTO, axis=1),
                                            TRAMO_RECTO, axis=1)
    verticales = ndimage.maximum_filter1d(ndimage.minimum_filter1d(verticales, TRAMO_RECTO, axis=0),
                                          TRAMO_RECTO, axis=0)
    return float((horizontales | verticales).sum() / max(int(fuertes.sum()), 1))


def revisar(rgb: np.ndarray) -> Veredicto:
    """rgb: float32 de forma (alto, ancho, 3) con valores en [0, 1]."""
    if min(rgb.shape[:2]) < LADO_MINIMO:
        return Veredicto(False, {"cielo_arriba": 0.0, "rectas": 0.0},
                         [f"la imagen es demasiado pequeña (menos de {LADO_MINIMO} px de lado)"])
    medidas = {"cielo_arriba": round(cielo_arriba(rgb), 3), "rectas": round(rectas_perfectas(rgb), 3)}
    razones = []
    if medidas["cielo_arriba"] < MIN_CIELO_ARRIBA:
        razones.append(f"solo el {medidas['cielo_arriba']:.0%} de la mitad de arriba parece cielo (liso y con color "
                       f"de cielo); en una foto del cielo es al menos el {MIN_CIELO_ARRIBA:.0%}")
    if medidas["rectas"] > MAX_RECTAS:
        razones.append("hay demasiadas líneas rectas perfectas, como en una captura de pantalla o un documento")
    return Veredicto(not razones, medidas, razones)
