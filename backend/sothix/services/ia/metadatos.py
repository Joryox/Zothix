"""Paso 1 · Leer la foto: cuándo, dónde y hacia dónde se tomó, y la imagen lista para analizar.

El celular guarda dentro de cada foto unos datos llamados EXIF: la fecha y la hora, la ubicación del GPS, la marca de
la cámara, la distancia focal del lente (de ella sale cuánto cielo abarca la foto) y cuánta luz dejó entrar la cámara
(de ahí se sabe si era de día). Cuando la foto se toma desde la
página del sistema, el navegador agrega lo que miden los sensores del celular: hacia dónde apuntaba (brújula), qué tan
arriba (inclinación) y qué tan girado estaba (giro). Lo que se escribe en el formulario manda sobre el EXIF.

La foto nunca se guarda: se lee en memoria, se endereza, se reduce a 1024 píxeles de lado largo y se analiza.
"""
from __future__ import annotations

import io
import math
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone, tzinfo
from functools import lru_cache
from zoneinfo import ZoneInfo

import numpy as np
import yaml
from PIL import Image, ImageOps, UnidentifiedImageError

from sothix.setup import ruta

LADO_ANALISIS = 1024        # lado largo de la imagen que se analiza: rápido y suficiente para las estrellas
MAX_PIXELES = 60_000_000    # más que esto sería una «bomba de descompresión» (un archivo chico que ocupa gigas)
Image.MAX_IMAGE_PIXELS = MAX_PIXELES
# MPO es un JPEG con varias imágenes, como el que guardan los iPhone y muchos Android con HDR: se usa la primera, que es
# la foto normal.
FORMATOS = {"JPEG", "MPO", "PNG", "WEBP"}
ZONA_POR_OMISION = "America/Mexico_City"
LEJOS = 6.0                 # grados (unos 660 km) desde los que una ciudad de la lista ya no dice qué hora se usa
LADO_35MM = 36.0            # mm: lado largo de una foto de 35 mm, la referencia de la «focal equivalente»

# Etiquetas EXIF (estándar EXIF 2.32): la foto guarda pares número → valor.
EXIF_IFD, GPS_IFD = 0x8769, 0x8825
MARCA, MODELO, FECHA_MODIFICADA = 271, 272, 306
FECHA_ORIGINAL, DESFASE_ORIGINAL, FOCAL_35MM = 36867, 36881, 41989
TIEMPO, DIAFRAGMA, ISO = 33434, 33437, 34855     # los tres ajustes que deciden cuánta luz entra
GPS_LAT_REF, GPS_LAT, GPS_LON_REF, GPS_LON, GPS_ALT_REF, GPS_ALT, GPS_RUMBO = 1, 2, 3, 4, 5, 6, 17


class FotoInvalida(ValueError):
    """El archivo no se puede leer como foto: formato no soportado (HEIC, por ejemplo), dañado o demasiado grande."""


@dataclass
class Metadatos:
    """Lo que se sabe de la foto, venga del EXIF, de los sensores del celular o del formulario."""
    fecha: datetime | None = None     # con zona horaria
    lat: float | None = None
    lon: float | None = None
    alt_m: float | None = None
    rumbo: float | None = None        # hacia dónde apuntaba la cámara: 0° norte, 90° este
    altura: float | None = None       # qué tan arriba: 0° horizonte, 90° cenit
    giro: float | None = None         # qué tan girado sobre su eje: 0° = foto derecha
    focal_35mm: float | None = None   # distancia focal equivalente a 35 mm
    camara: str | None = None
    exposicion: float | None = None   # cuánta luz había, según la cámara: menos de 0 bajo las estrellas, 15 a pleno sol
    origen: str = "ninguno"           # de dónde salieron la fecha y el lugar: exif, formulario, sensores, mixto, ninguno

    def campo_deg(self) -> float | None:
        """Ángulo que abarca el lado largo de la foto. Con una lente de focal f (equivalente a 35 mm), el lado largo
        de 36 mm abarca 2·atan(36 / 2f). Ejemplo: f = 26 mm (celular típico) → unos 69°. Sin focal: None."""
        if self.focal_35mm and self.focal_35mm > 0:
            return round(math.degrees(2 * math.atan(LADO_35MM / (2 * self.focal_35mm))), 1)
        return None

    def tiene_sensores(self) -> bool:
        return self.rumbo is not None and self.altura is not None

    def como_dict(self) -> dict:
        d = asdict(self)
        d["fecha"] = self.fecha.isoformat() if self.fecha else None
        d["campo_deg"] = self.campo_deg()
        return d


@dataclass
class Foto:
    """La foto lista para analizar: derecha (según el EXIF), en RGB y con 1024 px de lado largo."""
    imagen: Image.Image
    rgb: np.ndarray                 # (alto, ancho, 3) con valores de 0 a 1
    tamano_original: tuple[int, int]

    @property
    def ancho(self) -> int:
        return self.imagen.width

    @property
    def alto(self) -> int:
        return self.imagen.height


# ---------------------------------------------------------------- abrir la foto


def _es_heic(contenido: bytes) -> bool:
    """HEIC/HEIF (fotos de iPhone) es un contenedor ISO: los bytes 4 a 12 dicen «ftypheic», «ftypmif1»…"""
    return contenido[4:8] == b"ftyp" and contenido[8:12] in {b"heic", b"heix", b"hevc", b"heim", b"heis", b"mif1",
                                                             b"msf1", b"avif"}


def abrir(contenido: bytes) -> Image.Image:
    if _es_heic(contenido):
        raise FotoInvalida("La foto está en formato HEIC (iPhone), que no se puede leer aquí. En el iPhone: Ajustes → "
                           "Cámara → Formatos → Más compatible, y vuelve a tomarla.")
    try:
        img = Image.open(io.BytesIO(contenido))
    except Image.DecompressionBombError as e:
        raise FotoInvalida("La imagen es demasiado grande para analizarla.") from e
    except (UnidentifiedImageError, OSError) as e:
        raise FotoInvalida("No pude leer la imagen: sube una foto JPEG, PNG o WebP.") from e
    if img.format not in FORMATOS:
        raise FotoInvalida(f"Formato {img.format} no soportado: sube una foto JPEG, PNG o WebP.")
    if img.width * img.height > MAX_PIXELES:
        raise FotoInvalida("La imagen tiene demasiados píxeles para analizarla (máximo 60 millones).")
    return img


def preparar(contenido: bytes, lado: int = LADO_ANALISIS) -> Foto:
    """Abre la foto, la endereza según el EXIF y la reduce a `lado` píxeles de lado largo. Al reducir, cada píxel
    nuevo promedia varios de la foto original: el ruido baja y las estrellas débiles se distinguen mejor."""
    img = abrir(contenido)
    original = img.size
    if img.format == "JPEG":
        img.draft("RGB", (lado * 2, lado * 2))  # el decodificador JPEG reduce mientras lee: mucho más rápido
    img = ImageOps.exif_transpose(img).convert("RGB")
    if max(img.size) > lado:
        img.thumbnail((lado, lado), Image.Resampling.BOX)
    return Foto(img, np.asarray(img, dtype=np.float32) / 255.0, original)


# ---------------------------------------------------------------- EXIF


def _racional(v) -> float:
    """EXIF guarda los números con decimales como fracciones; float() las convierte."""
    if isinstance(v, tuple) and len(v) == 2:
        return v[0] / v[1] if v[1] else 0.0
    return float(v)


def _grados(dms, ref) -> float | None:
    """GPS en EXIF: (grados, minutos, segundos) y hemisferio. 19° 21′ 36″ N → 19.36; sur y oeste son negativos."""
    try:
        g, m, s = (_racional(x) for x in dms)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    valor = g + m / 60 + s / 3600
    if isinstance(ref, bytes):
        ref = ref.decode(errors="ignore")
    return -valor if str(ref).strip().upper() in {"S", "W"} else valor


def zona(nombre: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(nombre or ZONA_POR_OMISION)
    except (KeyError, ValueError):
        return ZoneInfo(ZONA_POR_OMISION)


def zona_del_lugar(lat: float | None, lon: float | None) -> tzinfo:
    """La hora que se usa en ese lugar: la de la ciudad más cercana de la lista o, si todas quedan lejos (otro país), la que
    le toca por su longitud, una hora por cada 15°. Sin lugar, la del centro de México."""
    if lat is None or lon is None:
        return zona(None)

    def lejos(x: dict) -> float:
        return math.hypot(x["lat"] - lat, (x["lon"] - lon) * math.cos(math.radians(lat)))

    cercana = min(lugares(), key=lejos)
    return zona(cercana["zona"]) if lejos(cercana) <= LEJOS else timezone(timedelta(hours=round(lon / 15)))


def fecha_con_zona(fecha: datetime | str, nombre_zona: str | None = None, lat: float | None = None,
                   lon: float | None = None) -> datetime:
    """Una fecha sin zona horaria se interpreta como hora local del lugar (o de la Ciudad de México)."""
    if isinstance(fecha, str):
        fecha = datetime.fromisoformat(fecha.strip())
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=zona(nombre_zona) if nombre_zona else zona_del_lugar(lat, lon))


def _fecha_exif(exif, foto) -> datetime | None:
    texto = foto.get(FECHA_ORIGINAL) or exif.get(FECHA_MODIFICADA)
    if not texto:
        return None
    try:
        fecha = datetime.strptime(str(texto).strip().rstrip("\x00"), "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None
    desfase = str(foto.get(DESFASE_ORIGINAL) or "").strip().rstrip("\x00")
    try:
        signo = -1 if desfase.startswith("-") else 1
        hh, mm = desfase.lstrip("+-").split(":")
        return fecha.replace(tzinfo=timezone(signo * timedelta(hours=int(hh), minutes=int(mm))))
    except ValueError:
        return fecha       # muchas cámaras no guardan la zona horaria: `combinar` pone la del lugar


def _exposicion(foto) -> float | None:
    """Cuánta luz había cuando se tomó la foto (el «valor de exposición» a ISO 100). La cámara elige el tiempo, la abertura
    del lente y la sensibilidad según la luz que hay; con los tres se sabe cuánta era. Cada unidad es el doble de luz."""
    try:
        iso = foto[ISO][0] if isinstance(foto[ISO], tuple) else foto[ISO]
        valor = math.log2(_racional(foto[DIAFRAGMA]) ** 2 / _racional(foto[TIEMPO]) * 100 / float(iso))
    except (KeyError, IndexError, TypeError, ValueError, ZeroDivisionError, OverflowError):
        return None
    return round(valor, 1) if math.isfinite(valor) else None


def leer_metadatos(contenido: bytes) -> Metadatos:
    """Lee el EXIF. Pillow da el directorio principal (marca y modelo) y dos subdirectorios: el de la foto (fecha
    original, su zona horaria y la focal equivalente a 35 mm) y el del GPS (latitud, longitud, altura y brújula).
    Si la foto pasó por WhatsApp o una red social casi siempre llega sin nada de esto: lo borran por privacidad."""
    img = abrir(contenido)
    exif = img.getexif()
    foto, gps = exif.get_ifd(EXIF_IFD), exif.get_ifd(GPS_IFD)
    lat = _grados(gps[GPS_LAT], gps.get(GPS_LAT_REF, "N")) if GPS_LAT in gps else None
    lon = _grados(gps[GPS_LON], gps.get(GPS_LON_REF, "E")) if GPS_LON in gps else None
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        lat = lon = None  # 0, 0 es lo que escriben algunas apps cuando no tienen GPS
    fecha = _fecha_exif(exif, foto)
    alt = rumbo = None
    try:
        if GPS_ALT in gps:
            alt = _racional(gps[GPS_ALT]) * (-1 if gps.get(GPS_ALT_REF) in (1, b"\x01") else 1)
        if GPS_RUMBO in gps:
            rumbo = _racional(gps[GPS_RUMBO]) % 360
    except (TypeError, ValueError, ZeroDivisionError):
        pass
    focal = foto.get(FOCAL_35MM)
    camara = " ".join(str(exif.get(k, "")).strip("\x00 ") for k in (MARCA, MODELO)).strip() or None
    return Metadatos(fecha=fecha, lat=None if lat is None else round(lat, 6), lon=None if lon is None else round(lon, 6),
                     alt_m=None if alt is None else round(alt, 1), rumbo=None if rumbo is None else round(rumbo, 1),
                     focal_35mm=float(focal) if focal else None, camara=camara, exposicion=_exposicion(foto),
                     origen="exif" if (fecha is not None or lat is not None) else "ninguno")


def combinar(md: Metadatos, fecha: datetime | str | None = None, lat: float | None = None, lon: float | None = None,
             alt_m: float | None = None, nombre_zona: str | None = None, rumbo: float | None = None,
             altura: float | None = None, giro: float | None = None, campo: float | None = None,
             exposicion: float | None = None) -> Metadatos:
    """Junta el EXIF con lo que llegó del formulario o de los sensores; lo que llegó manda. Aquí ya se sabe el lugar, así que
    aquí se decide a qué zona horaria pertenece la hora. `campo` (grados del lado largo) se guarda como una focal equivalente
    para que `campo_deg()` lo devuelva."""
    del_exif = md.fecha is not None or md.lat is not None
    del_formulario = fecha is not None or lat is not None
    if lat is not None and lon is not None:
        md.lat, md.lon, md.alt_m = float(lat), float(lon), alt_m
    if cuando := fecha or md.fecha:
        md.fecha = fecha_con_zona(cuando, nombre_zona, md.lat, md.lon)
    if rumbo is not None:
        md.rumbo = round(float(rumbo) % 360, 1)
        md.altura = None if altura is None else round(max(-90.0, min(90.0, float(altura))), 1)
        md.giro = None if giro is None else round((float(giro) + 180) % 360 - 180, 1)
    if campo is not None and 5 <= campo <= 150:
        md.focal_35mm = round(LADO_35MM / (2 * math.tan(math.radians(campo) / 2)), 2)
    if exposicion is not None:
        md.exposicion = exposicion
    md.origen = ("mixto" if del_exif and del_formulario else "formulario" if del_formulario else
                 "exif" if del_exif else "sensores" if rumbo is not None else "ninguno")
    return md


# ---------------------------------------------------------------- lugares para cuando la foto no trae GPS


@lru_cache(maxsize=1)
def lugares() -> list[dict]:
    """La lista local de ciudades de México (setup/lugares.yaml)."""
    return yaml.safe_load(ruta("lugares.yaml").read_text(encoding="utf-8"))["lugares"]


def lugar(id_: str) -> dict | None:
    return next((x for x in lugares() if x["id"] == id_), None)
