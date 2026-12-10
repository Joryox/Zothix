"""Datos iniciales: catálogos fijos de la base (seed.py) y los YAML de lugares, agujeros negros y vocabulario."""
from pathlib import Path


def ruta(nombre: str) -> Path:
    """Ruta de un catálogo de esta carpeta, por ejemplo ruta("lugares.yaml")."""
    return Path(__file__).with_name(nombre)
