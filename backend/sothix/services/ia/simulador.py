"""Simulador de cielos: fotos del cielo dibujadas por computadora, como lo hace un planetario (Stellarium).

Como se elige a propósito hacia dónde apunta la cámara, se sabe la respuesta correcta: qué estrella es cada
punto. Con eso se prueba y se mide el reconocimiento con miles de cielos, no solo con unas cuantas fotos reales.
Cada cielo simulado imita lo que pasa con un celular: el lente deforma un poco, las estrellas débiles se pierden,
la posición medida tiene error y aparecen puntos que no son estrellas (ruido, focos lejanos, aviones).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from sothix.services.ia.camara import Camara, proyectar
from sothix.services.ia.catalogo import Catalogo


def rotacion_aleatoria(rng: np.random.Generator) -> np.ndarray:
    """Una orientación al azar, todas igual de probables (cuaternión aleatorio uniforme, método de Shoemake)."""
    u1, u2, u3 = rng.random(3)
    a, b = np.sqrt(1 - u1), np.sqrt(u1)
    w, x, y, z = a * np.sin(2 * np.pi * u2), a * np.cos(2 * np.pi * u2), b * np.sin(2 * np.pi * u3), b * np.cos(2 * np.pi * u3)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


@dataclass
class Simulacion:
    R: np.ndarray          # orientación verdadera (cámara → cielo)
    camara: Camara         # cámara verdadera (distancia focal y distorsión)
    xy: np.ndarray         # (N, 2) puntos «detectados», del más brillante al más débil
    flujo: np.ndarray      # (N,) brillo de cada punto
    estrella: np.ndarray   # (N,) índice del catálogo de cada punto; −1 si no es una estrella
    m_lim: float           # magnitud de la estrella más débil que alcanza a ver esta «cámara»

    @property
    def n_estrellas(self) -> int:
        return int((self.estrella >= 0).sum())


def simular(cat: Catalogo, rng: np.random.Generator, ancho: int = 1024, alto: int = 768,
            campo: float | None = None, m_lim: float | None = None, k1: float | None = None,
            R: np.ndarray | None = None, ruido_px: float = 0.35, perdidas: float = 0.08,
            falsas: int | None = None) -> Simulacion:
    """Un cielo al azar: orientación, campo del lente (45–85°), distorsión y magnitud límite (2.8–5.5, de ciudad a
    campo). Devuelve los puntos tal como los entregaría el detector de estrellas."""
    R = rotacion_aleatoria(rng) if R is None else R
    campo = float(rng.uniform(45, 85)) if campo is None else campo
    k1 = float(rng.uniform(-0.06, 0.02)) if k1 is None else k1
    m_lim = float(rng.uniform(2.8, 5.5)) if m_lim is None else m_lim
    cam = Camara.con_campo(ancho, alto, campo, k1)
    idx = cat.hasta_magnitud(m_lim)
    xy, dentro = proyectar(R, cam, cat.vec[idx])
    sel, xy = idx[dentro], xy[dentro]
    quedan = rng.random(len(sel)) > perdidas           # algunas estrellas se pierden (nubes, ramas, ruido)
    sel, xy = sel[quedan], xy[quedan]
    xy = xy + rng.normal(0, ruido_px, xy.shape)        # error al medir el centro de cada estrella
    # El brillo sigue a la magnitud (cada 5 magnitudes, 100 veces menos), con algo de dispersión por el color.
    flujo = 10 ** (-0.4 * (cat.magnitud[sel] - m_lim)) * rng.lognormal(0, 0.2, len(sel))
    nf = int(rng.integers(0, 6)) if falsas is None else falsas
    xy_f = rng.uniform([0, 0], [ancho, alto], (nf, 2))
    flujo_f = rng.uniform(1, 8, nf)                    # tan brillantes como las estrellas débiles
    xy = np.vstack([xy, xy_f])
    flujo = np.concatenate([flujo, flujo_f])
    estrella = np.concatenate([sel, -np.ones(nf, dtype=int)])
    orden = np.argsort(-flujo)
    return Simulacion(R=R, camara=cam, xy=xy[orden], flujo=flujo[orden], estrella=estrella[orden], m_lim=m_lim)


def dibujar(sim: Simulacion, rng: np.random.Generator, fondo: float = 0.08, resplandor: float = 0.08,
            ruido: float = 0.012, sigma_psf: float = 1.1, primer_plano: bool = False) -> tuple[np.ndarray, np.ndarray]:
    """La imagen en gris (0–1) de un cielo simulado: fondo con resplandor de ciudad hacia abajo, cada punto como
    una mancha gaussiana (así se ve una estrella en una foto) y ruido del sensor. Con `primer_plano` agrega un
    techo oscuro con un foco encendido en la parte de abajo, que tapa el cielo y sus estrellas.
    Devuelve la imagen y la máscara del cielo verdadera (True donde hay cielo)."""
    ancho, alto = sim.camara.ancho, sim.camara.alto
    yy, xx = np.mgrid[0:alto, 0:ancho]
    img = fondo + resplandor * (yy / alto) ** 2
    r = int(np.ceil(4 * sigma_psf))
    for (x, y), fl in zip(sim.xy, sim.flujo, strict=True):
        x0, y0 = int(round(x)), int(round(y))
        if not (-r <= x0 < ancho + r and -r <= y0 < alto + r):
            continue
        ys, xs = slice(max(0, y0 - r), min(alto, y0 + r + 1)), slice(max(0, x0 - r), min(ancho, x0 + r + 1))
        g = np.exp(-((xx[ys, xs] - x) ** 2 + (yy[ys, xs] - y) ** 2) / (2 * sigma_psf ** 2))
        img[ys, xs] += min(1.0, 0.09 * fl) * g
    techo = np.zeros((alto, ancho), dtype=bool)
    if primer_plano:
        borde = alto * (0.72 + 0.08 * np.sin(xx[0] / ancho * 3 * np.pi))  # techo con caída irregular
        techo = yy > borde[None, :]
        img[techo] = 0.03 + 0.02 * (yy[techo] / alto)
        fx, fy = int(ancho * 0.7), int(alto * 0.9)
        img[max(0, fy - 6):fy + 6, max(0, fx - 6):fx + 6] = 1.0  # un foco encendido
    img = img + rng.normal(0, ruido, img.shape)
    return np.clip(img, 0, 1).astype(np.float32), ~techo
