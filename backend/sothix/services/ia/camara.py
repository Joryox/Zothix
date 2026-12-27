"""Modelo de la cámara: cómo una dirección del cielo cae en un píxel de la foto, y al revés.

Se usa el modelo de cámara de agujero (pinhole), el mismo de la visión por computadora clásica:
  - Marco de la cámara: x hacia la derecha de la foto, y hacia abajo, z hacia adelante (hacia donde mira).
  - Una dirección d = (X, Y, Z) delante de la cámara (Z > 0) cae en el plano de la imagen en (X/Z, Y/Z).
  - En píxeles: u = cx + f·X/Z, v = cy + f·Y/Z, donde f es la distancia focal en píxeles y (cx, cy) el centro.
  - El lente de un celular deforma un poco la imagen (distorsión radial): un punto a distancia r del centro
    se ve en r·(1 + k1·r²). Con k1 < 0 la foto se «abomba» (barril), típico de los gran angulares.
  - En una foto recién tomada, el centro del lente cae en el centro de la imagen. Si alguien la recortó o la enderezó
    con un editor ya no es así: (dx, dy) dice cuántos píxeles se movió.

La orientación de la cámara es una matriz de rotación R (3×3) que pasa direcciones del marco de la cámara al
marco del cielo (coordenadas ecuatoriales): s = R·d. Con R y la cámara se puede dibujar cualquier cosa del cielo
(estrellas, líneas de constelaciones, planetas) en su píxel exacto.
"""
from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

import numpy as np


@dataclass(frozen=True)
class Camara:
    ancho: int
    alto: int
    f: float          # distancia focal en píxeles
    k1: float = 0.0   # distorsión radial del lente
    dx: float = 0.0   # cuánto se aparta el centro del lente del centro de la imagen (píxeles); 0 si no se recortó
    dy: float = 0.0

    @property
    def centro(self) -> tuple[float, float]:
        """El píxel por donde pasa el eje del lente."""
        return self.ancho / 2 + self.dx, self.alto / 2 + self.dy

    def mirada(self) -> np.ndarray:
        """Dirección (en el marco de la cámara) del punto que está justo en medio de la imagen."""
        return self.rayos([[self.ancho / 2, self.alto / 2]])[0]

    @classmethod
    def con_campo(cls, ancho: int, alto: int, campo_largo_deg: float, k1: float = 0.0) -> Camara:
        """La cámara cuyo lado largo abarca `campo_largo_deg` grados: f = (lado/2) / tan(campo/2)."""
        return cls(ancho, alto, (max(ancho, alto) / 2) / math.tan(math.radians(campo_largo_deg) / 2), k1)

    def campo(self) -> tuple[float, float]:
        """Ángulo que abarca la foto de ancho y de alto, en grados (sin contar la distorsión ni el recorte)."""
        return (math.degrees(2 * math.atan(self.ancho / 2 / self.f)),
                math.degrees(2 * math.atan(self.alto / 2 / self.f)))

    def con(self, f: float | None = None, k1: float | None = None, dx: float | None = None,
            dy: float | None = None) -> Camara:
        """La misma cámara con algún parámetro cambiado."""
        return Camara(self.ancho, self.alto, self.f if f is None else f, self.k1 if k1 is None else k1,
                      self.dx if dx is None else dx, self.dy if dy is None else dy)

    def rayos(self, xy) -> np.ndarray:
        """Píxeles (N, 2) → direcciones unitarias (N, 3) en el marco de la cámara. Quita la distorsión con unas
        cuantas iteraciones de punto fijo (r = r_d / (1 + k1·r²))."""
        xy = np.atleast_2d(np.asarray(xy, dtype=float))
        cx, cy = self.centro
        xd, yd = (xy[:, 0] - cx) / self.f, (xy[:, 1] - cy) / self.f
        x, y = xd.copy(), yd.copy()
        if self.k1:
            for _ in range(8):
                escala = 1 + self.k1 * (x * x + y * y)
                x, y = xd / escala, yd / escala
        d = np.stack([x, y, np.ones_like(x)], axis=1)
        return d / np.linalg.norm(d, axis=1, keepdims=True)

    def pixeles(self, d) -> tuple[np.ndarray, np.ndarray]:
        """Direcciones (N, 3) en el marco de la cámara → píxeles (N, 2) y si se pueden dibujar: delante de la cámara
        y, con distorsión de barril (k1 < 0), antes de r² = 1/(3·|k1|). Más allá de ese radio la fórmula
        r·(1 + k1·r²) deja de crecer y «dobla» hacia el centro puntos que están muy fuera de la foto."""
        d = np.atleast_2d(np.asarray(d, dtype=float))
        delante = d[:, 2] > 1e-9
        z = np.where(delante, d[:, 2], 1.0)
        x, y = d[:, 0] / z, d[:, 1] / z
        if self.k1:
            r2 = x * x + y * y
            if self.k1 < 0:
                delante = delante & (r2 < 1 / (3 * -self.k1))
            escala = 1 + self.k1 * r2
            x, y = x * escala, y * escala
        cx, cy = self.centro
        return np.stack([cx + self.f * x, cy + self.f * y], axis=1), delante

    def dentro(self, xy, margen: float = 0.0) -> np.ndarray:
        xy = np.atleast_2d(xy)
        return ((xy[:, 0] >= -margen) & (xy[:, 0] <= self.ancho + margen) &
                (xy[:, 1] >= -margen) & (xy[:, 1] <= self.alto + margen))


def proyectar(R: np.ndarray, camara: Camara, vec_cielo) -> tuple[np.ndarray, np.ndarray]:
    """Direcciones del cielo (N, 3) → píxeles (N, 2) y cuáles caen dentro de la foto. Como R pasa de la cámara
    al cielo (s = R·d), el camino inverso es d = Rᵀ·s; en filas, d = s·R."""
    d = np.atleast_2d(np.asarray(vec_cielo, dtype=float)) @ R
    xy, delante = camara.pixeles(d)
    return xy, delante & camara.dentro(xy)


def rotacion(eje, angulo_rad: float) -> np.ndarray:
    """Matriz de rotación alrededor de un eje (fórmula de Rodrigues)."""
    k = np.asarray(eje, dtype=float)
    k = k / np.linalg.norm(k)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(angulo_rad) * K + (1 - math.cos(angulo_rad)) * (K @ K)


def ejes_locales(rumbo: float, altura: float, giro: float = 0.0) -> np.ndarray:
    """Orientación de la cámara en el marco local del lugar (este, norte, arriba), a partir de los sensores:
    `rumbo` (azimut, 0° norte, 90° este), `altura` (0° horizonte, 90° cenit) y `giro` (cuánto está girado el
    celular sobre su propio eje; 0° = el borde de arriba de la foto apunta hacia el cielo).
    Devuelve la matriz cuyas columnas son los ejes de la cámara (derecha, abajo, adelante) en (este, norte, arriba)."""
    z, a, g = math.radians(rumbo), math.radians(altura), math.radians(giro)
    adelante = np.array([math.cos(a) * math.sin(z), math.cos(a) * math.cos(z), math.sin(a)])
    derecha0 = np.array([math.cos(z), -math.sin(z), 0.0])
    arriba0 = np.cross(derecha0, adelante)
    derecha = derecha0 * math.cos(g) + arriba0 * math.sin(g)
    abajo = np.cross(adelante, derecha)
    return np.stack([derecha, abajo, adelante], axis=1)


def local_a_cielo(fecha, lat: float, lon: float, alt_m: float = 0.0) -> np.ndarray:
    """Matriz que pasa direcciones del marco local (este, norte, arriba) al marco del cielo en ese instante y
    lugar. Se calcula con astropy (sin red) convirtiendo los tres ejes locales a coordenadas ecuatoriales."""
    from astropy import units as u
    from astropy.coordinates import AltAz, EarthLocation, SkyCoord
    from astropy.time import Time

    from sothix.services.ia.astronomia import sin_red
    from sothix.services.ia.catalogo import vector

    sin_red()
    marco = AltAz(obstime=Time(fecha), location=EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=alt_m * u.m))
    ejes = SkyCoord(az=[90, 0, 0] * u.deg, alt=[0, 0, 90] * u.deg, frame=marco).icrs
    M = vector(ejes.ra.deg, ejes.dec.deg).T  # columnas: este, norte, arriba en el marco del cielo
    # astropy corrige la aberración de la luz (unos 20″, distinta en cada dirección) y los tres ejes dejan de ser
    # exactamente perpendiculares; se toma la rotación más cercana (SVD).
    U, _, Vt = np.linalg.svd(M)
    return U @ Vt


def declinacion_magnetica(lat: float, lon: float) -> float:
    """Cuántos grados se aparta hoy la brújula del norte verdadero en ese lugar (positivos hacia el este): 4° cerca de la
    Ciudad de México y 11° en Tijuana. Sale del Modelo Magnético Mundial, que viene dentro de pygeomag y no necesita
    internet. El modelo se renueva cada cinco años; pasado 2029 sigue respondiendo, con un error que crece muy despacio."""
    from pygeomag import GeoMag, calculate_decimal_year

    hoy = calculate_decimal_year(datetime.now())
    return round(GeoMag().calculate(glat=lat, glon=lon, alt=0, time=hoy, allow_date_outside_lifespan=True).d, 2)


def orientacion_desde_sensores(rumbo: float, altura: float, giro: float, fecha, lat: float, lon: float,
                               alt_m: float = 0.0) -> np.ndarray:
    """La rotación R (cámara → cielo) que dicen los sensores del celular. Es solo una pista: la brújula se
    equivoca de 10 a 20°; el reconocimiento de estrellas la corrige."""
    return local_a_cielo(fecha, lat, lon, alt_m) @ ejes_locales(rumbo, altura, giro)


def angulo_entre(R1: np.ndarray, R2: np.ndarray) -> float:
    """Cuántos grados hay entre hacia dónde miran dos orientaciones (el eje z de cada cámara)."""
    return math.degrees(math.acos(float(np.clip(R1[:, 2] @ R2[:, 2], -1, 1))))
