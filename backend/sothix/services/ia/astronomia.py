"""Astronomía de posición con astropy, sin conexión: dónde están el Sol, la Luna y los planetas en un instante y
lugar dados. Se usa para dibujar planetas, Luna y horizonte sobre la foto y para el planetario."""
from __future__ import annotations


def sin_red() -> None:
    """astropy, sin internet: no descarga tablas de rotación de la Tierra (IERS) y acepta las que trae el paquete
    (la precisión que se pierde es de fracciones de segundo de arco, mucho menos de lo que se ve en una foto)."""
    from astropy.utils import iers

    iers.conf.auto_download = False
    iers.conf.iers_degraded_accuracy = "ignore"
    iers.conf.auto_max_age = None
