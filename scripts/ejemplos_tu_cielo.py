"""Fotos de ejemplo para «Mira tu cielo» (sintéticas, con metadatos EXIF conocidos).

No son fotos reales: se dibujan con numpy para que la demostración funcione sin internet y sin publicar fotos de
nadie. Genera en frontend/public/ejemplos/:
  - noche_tesh.jpg   cielo oscuro con 40 estrellas, 7 de diciembre de 2026 a las 23:00 en Huixquilucan (con GPS)
  - dia_cdmx.jpg     cielo azul de día, mismo día a las 13:00 en la Ciudad de México (con GPS)
  - sin_datos.jpg    la misma noche pero sin metadatos (como llega una foto por WhatsApp)

Uso (desde backend/):  .venv/bin/python ../scripts/ejemplos_tu_cielo.py
"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image

SALIDA = Path(__file__).resolve().parents[1] / "frontend" / "public" / "ejemplos"


def _dms(valor: float) -> tuple[float, float, float]:
    v = abs(valor)
    g = int(v)
    m = int((v - g) * 60)
    s = round((v - g - m / 60) * 3600, 2)
    return (float(g), float(m), s)


def exif(fecha: str, desfase: str, lat: float, lon: float, alt: float, rumbo: float | None = None,
         focal: int = 26) -> bytes:
    """EXIF como lo escribe un celular: fecha original + zona horaria, GPS y focal equivalente a 35 mm."""
    ex = Image.Exif()
    ex[271], ex[272] = "SothiX", "Foto sintetica"
    foto = ex.get_ifd(0x8769)
    foto[36867] = fecha            # DateTimeOriginal «AAAA:MM:DD hh:mm:ss»
    foto[36881] = desfase          # OffsetTimeOriginal «-06:00»
    foto[41989] = focal            # FocalLengthIn35mmFilm
    gps = ex.get_ifd(0x8825)
    gps[1], gps[2] = ("N" if lat >= 0 else "S"), _dms(lat)
    gps[3], gps[4] = ("E" if lon >= 0 else "W"), _dms(lon)
    gps[5], gps[6] = 0, float(alt)
    if rumbo is not None:
        gps[16], gps[17] = "T", float(rumbo)  # GPSImgDirectionRef (T = norte verdadero), GPSImgDirection
    return ex.tobytes()


def cielo_nocturno(n: int = 40, ancho: int = 1600, alto: int = 1200, fondo: float = 0.06, semilla: int = 7) -> Image.Image:
    """Fondo oscuro con un leve degradado y ruido, más `n` estrellas gaussianas separadas entre sí."""
    rng = np.random.default_rng(semilla)
    y, x = np.mgrid[0:alto, 0:ancho].astype(np.float32)
    img = fondo + 0.02 * (y / alto) + rng.normal(0, 0.008, (alto, ancho))
    puestas: list[tuple[float, float]] = []
    while len(puestas) < n:
        cx, cy = rng.uniform(40, ancho - 40), rng.uniform(40, alto - 40)
        if all((cx - a) ** 2 + (cy - b) ** 2 > 60 ** 2 for a, b in puestas):
            puestas.append((cx, cy))
    for cx, cy in puestas:
        s, amp = rng.uniform(1.6, 2.6), rng.uniform(0.25, 0.9)
        x0, x1, y0, y1 = int(cx - 12), int(cx + 13), int(cy - 12), int(cy + 13)
        img[y0:y1, x0:x1] += amp * np.exp(-((x[y0:y1, x0:x1] - cx) ** 2 + (y[y0:y1, x0:x1] - cy) ** 2) / (2 * s * s))
    gris = np.clip(img, 0, 1)
    rgb = np.stack([gris * 0.95, gris, gris * 1.08], axis=-1)  # un toque azulado, como un cielo oscuro real
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB")


def cielo_de_dia(ancho: int = 1600, alto: int = 1200, semilla: int = 3) -> Image.Image:
    """Azul de día: más claro hacia el horizonte (abajo), con ruido suave."""
    rng = np.random.default_rng(semilla)
    t = np.linspace(0, 1, alto, dtype=np.float32)[:, None, None]
    arriba, abajo = np.array([0.25, 0.50, 0.92]), np.array([0.62, 0.78, 0.97])
    rgb = arriba * (1 - t) + abajo * t + rng.normal(0, 0.01, (alto, ancho, 3))
    return Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB")


def jpeg(img: Image.Image, exif_bytes: bytes | None = None) -> bytes:
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=92, **({"exif": exif_bytes} if exif_bytes else {}))
    return buf.getvalue()


def main() -> None:
    SALIDA.mkdir(parents=True, exist_ok=True)
    noche = cielo_nocturno()
    (SALIDA / "noche_tesh.jpg").write_bytes(
        jpeg(noche, exif("2026:12:07 23:00:00", "-06:00", 19.36, -99.35, 2700, rumbo=90)))
    (SALIDA / "dia_cdmx.jpg").write_bytes(
        jpeg(cielo_de_dia(), exif("2026:12:07 13:00:00", "-06:00", 19.4326, -99.1332, 2240)))
    (SALIDA / "sin_datos.jpg").write_bytes(jpeg(noche))
    for f in sorted(SALIDA.glob("*.jpg")):
        print(f"{f.relative_to(SALIDA.parents[2])}: {f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
