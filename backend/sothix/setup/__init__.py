"""Datos iniciales: el catálogo de estrellas y constelaciones (catalogo/*.csv) y las ciudades de México (lugares.yaml)."""
from pathlib import Path


def ruta(nombre: str) -> Path:
    """Ruta de un catálogo de esta carpeta, por ejemplo ruta("lugares.yaml")."""
    return Path(__file__).with_name(nombre)
