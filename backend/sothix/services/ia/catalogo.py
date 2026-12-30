"""Catálogo de estrellas y constelaciones: lo que el sistema «sabe» del cielo.

Son 5 044 estrellas (todas las que el ojo humano alcanza a ver en un cielo oscuro, hasta magnitud 6) y las 88
constelaciones oficiales con las líneas de sus figuras. Los datos vienen del atlas abierto d3-celestial (licencia
BSD-3; ver scripts/construir_catalogo.py). En el sistema viven en Oracle (tablas estrella, constelacion y
linea_constelacion) y se cargan a memoria una sola vez; en las pruebas se leen los CSV de setup/catalogo.

Una estrella del catálogo se guarda como un vector unitario (x, y, z): la dirección en la que se ve desde la
Tierra. Así, el ángulo entre dos estrellas es simplemente acos(u · v), y girar el cielo es multiplicar por una
matriz de rotación.
"""
from __future__ import annotations

import csv
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

from sothix.setup import ruta

CARPETA = ruta("catalogo")
# Las constelaciones que se llaman como una cosa o un animal llevan artículo («el Cisne»); las demás no («Orión»).
CON_EL = set("Aps Aql Ara Aur Boo CMa CMi Cae Cen Cha Cir Crv Cyg Del Dor Dra Equ For Hor Ind LMi Lac Lup Lyn Mic Mon Oct Pav "
             "Phe PsA Ret Scl Sct Sex Tel TrA Tri Tuc Vol Vul".split())
CON_LA = set("Ant Cam Cet Col Com CrA CrB Crt Cru Gru Hya Hyi Lep Lyr Men Mus Nor Pic Pup Pyx Ser Sge UMa UMi Vel".split())


def vector(ra, dec) -> np.ndarray:
    """Ascensión recta y declinación (grados) → vector unitario. Acepta números o arreglos."""
    a, d = np.radians(np.asarray(ra, dtype=float)), np.radians(np.asarray(dec, dtype=float))
    return np.stack([np.cos(d) * np.cos(a), np.cos(d) * np.sin(a), np.sin(d)], axis=-1)


def ra_dec(v) -> tuple[np.ndarray, np.ndarray]:
    """Vector (o vectores) → ascensión recta (0–360°) y declinación (grados)."""
    v = np.asarray(v, dtype=float)
    v = v / np.linalg.norm(v, axis=-1, keepdims=True)
    return np.degrees(np.arctan2(v[..., 1], v[..., 0])) % 360, np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))


@dataclass(frozen=True, eq=False)
class Catalogo:
    """Las estrellas en arreglos paralelos (posición k = la misma estrella) y las constelaciones."""
    hip: np.ndarray             # número del catálogo Hipparcos
    magnitud: np.ndarray        # brillo: más pequeño = más brillante (Sirio −1.44; las más débiles, 6)
    color_bv: np.ndarray        # índice de color B−V: negativo azul, positivo rojo
    constelacion: np.ndarray    # abreviatura oficial (Ori, UMa…)
    designacion: tuple[str, ...]  # «α Ori»
    nombre: tuple[str, ...]     # «Betelgeuse» o vacío
    vec: np.ndarray             # (N, 3) direcciones
    constelaciones: dict[str, dict]  # abreviatura → nombre, nombre_latin, ra_etiqueta, dec_etiqueta, rango
    lineas: np.ndarray          # (L, 2) índices de las dos estrellas que une cada línea
    linea_constelacion: np.ndarray  # (L,) abreviatura de la constelación de cada línea

    @classmethod
    def desde_filas(cls, estrellas: Iterable[dict], constelaciones: Iterable[dict], lineas: Iterable[dict]) -> Catalogo:
        """Arma el catálogo con filas tipo diccionario (de los CSV o de Oracle). Las estrellas quedan de la más
        brillante a la más débil; las de igual brillo, por su número Hipparcos, para que el orden (y con él los
        triángulos que se forman) sea el mismo en cualquier computadora."""
        filas = sorted(estrellas, key=lambda e: (float(e["magnitud"]), int(e["hip"])))
        hip = np.array([int(e["hip"]) for e in filas])
        pos = {h: k for k, h in enumerate(hip)}
        ls = [(pos[int(x["hip_inicio"])], pos[int(x["hip_fin"])], x["constelacion"]) for x in lineas
              if int(x["hip_inicio"]) in pos and int(x["hip_fin"]) in pos]
        return cls(
            hip=hip, magnitud=np.array([float(e["magnitud"]) for e in filas]),
            color_bv=np.array([float(e["color_bv"] or 0) for e in filas]),
            constelacion=np.array([e["constelacion"] for e in filas]),
            designacion=tuple(e["designacion"] or "" for e in filas), nombre=tuple(e["nombre"] or "" for e in filas),
            vec=vector([float(e["ra"]) for e in filas], [float(e["dec"]) for e in filas]),
            constelaciones={c["abreviatura"]: dict(nombre=c["nombre"], nombre_latin=c["nombre_latin"],
                                                    ra_etiqueta=float(c["ra_etiqueta"]),
                                                    dec_etiqueta=float(c["dec_etiqueta"]), rango=int(c["rango"]))
                            for c in constelaciones},
            lineas=np.array([(a, b) for a, b, _ in ls], dtype=int).reshape(-1, 2),
            linea_constelacion=np.array([c for _, _, c in ls]),
        )

    def __len__(self) -> int:
        return len(self.hip)

    def etiqueta(self, k: int) -> str:
        """Cómo se llama la estrella k: su nombre propio o, si no tiene, su designación («ε Cen»)."""
        return self.nombre[k] or self.designacion[k] or f"HIP {self.hip[k]}"

    def constelacion_con_articulo(self, abreviatura: str) -> str:
        """«el Cisne», «la Osa Mayor», «Orión»."""
        nombre = self.constelaciones.get(abreviatura, {}).get("nombre", abreviatura)
        articulo = "el " if abreviatura in CON_EL else "la " if abreviatura in CON_LA else "los " if abreviatura == "CVn" else ""
        return articulo + nombre

    def de_la_constelacion(self, abreviatura: str) -> str:
        """«del Cisne», «de la Osa Mayor», «de Orión»."""
        nombre = self.constelacion_con_articulo(abreviatura)
        return "del " + nombre[3:] if nombre.startswith("el ") else "de " + nombre

    def figura(self, abreviatura: str) -> np.ndarray:
        """Las estrellas que une su dibujo, de la más brillante a la más débil."""
        return np.unique(self.lineas[self.linea_constelacion == abreviatura])

    def hasta_magnitud(self, m: float) -> np.ndarray:
        """Índices de las estrellas con magnitud ≤ m (como están ordenadas, es un prefijo)."""
        return np.arange(int(np.searchsorted(self.magnitud, m, side="right")))


def constelacion_de(ra: float, dec: float) -> str:
    """Abreviatura de la constelación que contiene esa posición, con los límites oficiales de la Unión Astronómica
    Internacional (astropy los trae; no hace falta internet)."""
    from astropy import units as u
    from astropy.coordinates import SkyCoord, get_constellation

    return str(get_constellation(SkyCoord(ra=ra * u.deg, dec=dec * u.deg, frame="icrs"), short_name=True))


def _leer_csv(archivo: Path) -> list[dict]:
    with archivo.open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


@lru_cache(maxsize=1)
def desde_csv(carpeta: str | None = None) -> Catalogo:
    """El catálogo desde los CSV de setup/catalogo (los mismos datos que se cargan a Oracle)."""
    c = Path(carpeta) if carpeta else CARPETA
    return Catalogo.desde_filas(_leer_csv(c / "estrellas.csv"), _leer_csv(c / "constelaciones.csv"),
                                _leer_csv(c / "lineas.csv"))
