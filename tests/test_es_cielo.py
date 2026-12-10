"""Filtro «¿es cielo?» (sothix.services.ia.es_cielo): fotos reales de tests/fotos, ejemplos de la demo e imágenes sintéticas.

Pruebas puras: no usan base de datos ni red. Ver tests/fotos/CALIBRACION.md.
"""
import io
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageOps

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
import ejemplos_tu_cielo as ej  # noqa: E402

from sothix.services.ia import es_cielo as ec  # noqa: E402

FOTOS = Path(__file__).with_name("fotos")
EJEMPLOS = RAIZ / "frontend" / "public" / "ejemplos"
# No se pueden separar con medidas tan simples: la mitad de arriba es lisa y de color de cielo (fondo oscuro de
# estudio; pared blanca). Están documentadas en CALIBRACION.md.
LIMITES = {
    "retrato_estudio.jpg": "fondo de estudio oscuro y liso: arriba parece un cielo de noche",
    "monitores_escritorio.jpg": "pared blanca y lisa arriba: parece un cielo nublado",
}


def preparar(origen) -> np.ndarray:
    """Los mismos pasos que tu_cielo.mirar_foto: lado largo ≤ 1024 px, orientación EXIF, RGB en float32 [0, 1]."""
    img = Image.open(origen)
    if img.format == "JPEG":
        img.draft("RGB", (1024, 1024))
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((1024, 1024), Image.Resampling.BILINEAR)
    return np.asarray(img, dtype=np.float32) / 255.0


def _png(arr: np.ndarray) -> io.BytesIO:
    buf = io.BytesIO()
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB").save(buf, "PNG")
    buf.seek(0)
    return buf


def _jpeg(img: Image.Image) -> io.BytesIO:
    return io.BytesIO(ej.jpeg(img))


@pytest.mark.parametrize("ruta", sorted((FOTOS / "cielo").iterdir()), ids=lambda p: p.name)
def test_fotos_de_cielo_se_aceptan(ruta):
    v = ec.revisar(preparar(ruta))
    assert v.es_cielo, (v.medidas, v.razones)
    assert v.razones == []


@pytest.mark.parametrize("ruta", [
    pytest.param(p, marks=pytest.mark.xfail(reason=LIMITES[p.name], strict=True)) if p.name in LIMITES else p
    for p in sorted((FOTOS / "no_cielo").iterdir())], ids=lambda p: p.name)
def test_lo_que_no_es_cielo_se_rechaza(ruta):
    v = ec.revisar(preparar(ruta))
    assert not v.es_cielo, v.medidas
    assert v.razones


@pytest.mark.parametrize("nombre", ["dia_cdmx.jpg", "noche_tesh.jpg", "sin_datos.jpg"])
def test_ejemplos_de_la_demo_se_aceptan(nombre):
    assert ec.revisar(preparar(EJEMPLOS / nombre)).es_cielo


def test_sinteticas_de_tu_cielo_se_aceptan():
    """Las mismas imágenes que dibujan scripts/ejemplos_tu_cielo.py y tests/test_tu_cielo.py."""
    luna = np.asarray(ej.cielo_nocturno(n=25), dtype=np.float32) / 255
    y, x = np.mgrid[0:luna.shape[0], 0:luna.shape[1]]
    luna[(x - 1300) ** 2 + (y - 250) ** 2 < 90 ** 2] = 0.95  # la Luna
    luna[1000:1012, 100:700] = 0.9                             # un foco alargado (edificio, cable)
    ciudad = np.zeros((600, 800, 3)) + np.array([0.42, 0.30, 0.18])
    imagenes = [_jpeg(ej.cielo_nocturno(n=40)), _jpeg(ej.cielo_de_dia()),
                _jpeg(ej.cielo_nocturno(n=60, ancho=4000, alto=3000)), _png(luna), _png(ciudad)]
    for buf in imagenes:
        v = ec.revisar(preparar(buf))
        assert v.es_cielo, (v.medidas, v.razones)


def test_captura_de_la_app_trae_razon_de_rectas():
    v = ec.revisar(preparar(FOTOS / "no_cielo" / "captura_tucielo_oscuro.png"))
    assert not v.es_cielo and v.medidas["rectas"] > ec.MAX_RECTAS
    assert any("rectas perfectas" in r for r in v.razones)


def test_imagen_diminuta_se_rechaza_sin_fallar():
    v = ec.revisar(np.zeros((10, 10, 3), dtype=np.float32))
    assert not v.es_cielo and "pequeña" in v.razones[0]
