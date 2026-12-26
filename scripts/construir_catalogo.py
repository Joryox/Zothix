"""Arma el catálogo de estrellas y constelaciones de SothiX a partir de los datos abiertos de d3-celestial.

Fuente: https://github.com/ofrohn/d3-celestial (Olaf Frohn, licencia BSD-3-Clause), carpeta data/:
  - stars.6.json                 estrellas hasta magnitud 6 (número Hipparcos, posición, magnitud, color B-V)
  - starnames.json               nombres y designaciones (α, β…) por número Hipparcos
  - constellations.json          nombre de cada constelación y dónde se escribe su etiqueta
  - constellations.lines.json    las líneas de las figuras (cada vértice es una estrella)

Salida en backend/sothix/setup/catalogo/:
  - estrellas.csv        hip, ra, dec, magnitud, color_bv, constelacion, designacion, nombre
  - constelaciones.csv   abreviatura, nombre, nombre_latin, ra_etiqueta, dec_etiqueta, rango
  - lineas.csv           constelacion, hip_inicio, hip_fin

Uso (una sola vez; el resultado se guarda en git):
    python scripts/construir_catalogo.py [carpeta_con_los_json]
Sin carpeta, descarga los cuatro archivos a una carpeta temporal.
"""
from __future__ import annotations

import csv
import json
import math
import sys
import tempfile
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "backend" / "sothix" / "setup" / "catalogo"
URL = "https://raw.githubusercontent.com/ofrohn/d3-celestial/master/data/"
ARCHIVOS = ("stars.6.json", "starnames.json", "constellations.json", "constellations.lines.json")

# Forma en español de los nombres propios que tienen una de uso común; los demás se quedan con el nombre oficial
# de la Unión Astronómica Internacional (IAU), que en español se escribe igual (Betelgeuse, Rigel, Vega…).
NOMBRES_ES = {
    32349: "Sirio", 69673: "Arturo", 37279: "Proción", 21421: "Aldebarán", 65474: "Espiga", 37826: "Pólux",
    36850: "Cástor", 49669: "Régulo", 11767: "Estrella Polar", 57632: "Denébola", 46390: "Alfard",
    105199: "Alderamín", 60718: "Ácrux", 71683: "Alfa Centauri", 17702: "Alcíone",
}
# Las constelaciones que el atlas traduce de otra forma («Toro», «Peces», «Perro Mayor», «Conejo»…), con su nombre
# común en español: las del zodiaco y seis más.
CONSTELACIONES_ES = {"Psc": "Piscis", "Tau": "Tauro", "Ari": "Aries", "Sco": "Escorpio", "Vir": "Virgo",
                     "Gem": "Géminis", "Cnc": "Cáncer", "Lib": "Libra",
                     "CMa": "Can Mayor", "CMi": "Can Menor", "Lep": "Liebre", "Com": "Cabellera de Berenice",
                     "Dor": "Dorado", "Oct": "Octante"}


def _vector(ra: float, dec: float) -> tuple[float, float, float]:
    a, d = math.radians(ra), math.radians(dec)
    return math.cos(d) * math.cos(a), math.cos(d) * math.sin(a), math.sin(d)


def _leer(carpeta: Path) -> dict:
    return {f: json.loads((carpeta / f).read_text(encoding="utf-8")) for f in ARCHIVOS}


def _descargar(destino: Path) -> None:
    for f in ARCHIVOS:
        with urllib.request.urlopen(URL + f, timeout=60) as r:  # noqa: S310 (URL fija de GitHub)
            (destino / f).write_bytes(r.read())


def construir(carpeta: Path) -> dict[str, int]:
    import numpy as np
    from astropy import units as u
    from astropy.coordinates import SkyCoord, get_constellation

    datos = _leer(carpeta)
    nombres = datos["starnames.json"]
    estrellas = []
    for f in datos["stars.6.json"]["features"]:
        lon, lat = f["geometry"]["coordinates"]
        hip = int(f["id"])
        n = nombres.get(str(hip), {})
        nombre = NOMBRES_ES.get(hip) or n.get("name") or ""
        desig = (n.get("desig") or "").strip()
        estrellas.append(dict(hip=hip, ra=round(lon % 360, 5), dec=round(lat, 5),
                              magnitud=round(float(f["properties"]["mag"]), 2),
                              color_bv=round(float(f["properties"].get("bv") or 0), 3),
                              designacion=desig, nombre=nombre))
    # A qué constelación pertenece cada estrella: límites oficiales de la IAU (astropy, sin red).
    coords = SkyCoord([e["ra"] for e in estrellas] * u.deg, [e["dec"] for e in estrellas] * u.deg)
    for e, c in zip(estrellas, get_constellation(coords, short_name=True), strict=True):
        e["constelacion"] = str(c)
    for e in estrellas:
        if e["designacion"]:
            e["designacion"] = f"{e['designacion']} {e['constelacion']}"

    # La IAU reconoce 88 constelaciones; el atlas parte la Serpiente en dos (cabeza y cola) y aquí es una sola.
    constelaciones = {}
    for f in datos["constellations.json"]["features"]:
        if f["id"] in constelaciones:
            continue
        p = f["properties"]
        lon, lat = f["geometry"]["coordinates"]
        nombre = CONSTELACIONES_ES.get(f["id"]) or p["es"].replace(" ", " ")
        latin = "Serpens" if f["id"] == "Ser" else p["name"]
        constelaciones[f["id"]] = dict(abreviatura=f["id"], nombre=nombre, nombre_latin=latin,
                                       ra_etiqueta=round(lon % 360, 3), dec_etiqueta=round(lat, 3),
                                       rango=int(p.get("rank") or 3))
    constelaciones = list(constelaciones.values())

    # Cada vértice de una línea es una estrella: se busca la del catálogo a menos de 0.02°.
    vec = np.array([_vector(e["ra"], e["dec"]) for e in estrellas])
    hips = [e["hip"] for e in estrellas]
    lineas, sin_estrella = set(), 0
    for f in datos["constellations.lines.json"]["features"]:
        for trazo in f["geometry"]["coordinates"]:
            ids = []
            for lon, lat in trazo:
                w = np.array(_vector(lon % 360, lat))
                k = int(np.argmax(vec @ w))
                ids.append(hips[k] if math.degrees(math.acos(min(1.0, float(vec[k] @ w)))) < 0.02 else None)
            for a, b in zip(ids, ids[1:], strict=False):
                if a is None or b is None:
                    sin_estrella += 1
                    continue
                lineas.add((f["id"], min(a, b), max(a, b)))

    SALIDA.mkdir(parents=True, exist_ok=True)
    _escribir(SALIDA / "estrellas.csv", ["hip", "ra", "dec", "magnitud", "color_bv", "constelacion", "designacion",
                                        "nombre"], sorted(estrellas, key=lambda e: e["magnitud"]))
    _escribir(SALIDA / "constelaciones.csv", ["abreviatura", "nombre", "nombre_latin", "ra_etiqueta", "dec_etiqueta",
                                             "rango"], sorted(constelaciones, key=lambda c: c["abreviatura"]))
    _escribir(SALIDA / "lineas.csv", ["constelacion", "hip_inicio", "hip_fin"],
              [dict(constelacion=c, hip_inicio=a, hip_fin=b) for c, a, b in sorted(lineas)])
    return dict(estrellas=len(estrellas), constelaciones=len(constelaciones), lineas=len(lineas),
                segmentos_sin_estrella=sin_estrella)


def _escribir(ruta: Path, campos: list[str], filas: list[dict]) -> None:
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=campos)
        w.writeheader()
        w.writerows(filas)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print(construir(Path(sys.argv[1])))
    else:
        with tempfile.TemporaryDirectory() as tmp:
            _descargar(Path(tmp))
            print(construir(Path(tmp)))
