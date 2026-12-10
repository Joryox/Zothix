"""«Mira tu cielo»: la persona sube una foto del cielo y SothiX le dice dónde y cuándo se tomó, qué había arriba
y qué tan oscuro es su cielo. Python puro (sin Django) y sin internet; tres pasos:

1. ¿Dónde y cuándo?  Metadatos EXIF que guarda el celular dentro de la foto (fecha, hora, GPS, brújula, lente).
2. ¿Qué hay arriba?  Astronomía de posición con astropy: Sol, Luna, constelaciones y objetos de SothiX sobre el
   horizonte en ese instante y lugar (reusa sothix.services.cielo.noche).
3. ¿Qué tan oscuro?  Visión por computadora propia (numpy/scipy) para contar estrellas y medir el fondo, y lógica
   difusa (los mismos trapecios del agente, agente/motor.py) para estimar un índice de cielo oscuro.

Nunca se guarda la foto: este módulo trabaja con los bytes en memoria y devuelve solo números y una miniatura.
"""
from __future__ import annotations

import base64
import io
import json
import math
import warnings
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from zoneinfo import ZoneInfo

import numpy as np
import yaml
from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError
from scipy import ndimage

from sothix.core.config import RAIZ
from sothix.services.ia import es_cielo
from sothix.services.ia.agente.motor import trapecio
from sothix.setup import ruta

CONSTELACIONES = RAIZ / "frontend" / "public" / "datos" / "cielo_base.json"  # d3-celestial (BSD-3)
LUGARES = ruta("lugares.yaml")
ZONA_POR_OMISION = "America/Mexico_City"

# Una foto de 12 MP tiene 12 millones de píxeles; más de 60 millones sería una «bomba de descompresión»
# (un archivo pequeño que al abrirse ocupa gigabytes de memoria). Pillow avisa con su propio límite y aquí se rechaza.
MAX_PIXELES = 60_000_000
Image.MAX_IMAGE_PIXELS = MAX_PIXELES
FORMATOS = {"JPEG", "PNG", "WEBP"}
LADO_ANALISIS = 1024   # la visión trabaja con el lado largo reducido a 1024 px: rápido y suficiente
LADO_MARCADA = 640     # la miniatura con círculos que vuelve a la interfaz
MAX_ESTRELLAS_LISTA = 300
CAMPO_POR_OMISION = 60.0  # grados de campo horizontal si la foto no dice qué lente se usó

# Etiquetas EXIF (estándar EXIF 2.32 de CIPA). La foto guarda pares número → valor.
EXIF_IFD, GPS_IFD = 0x8769, 0x8825
MARCA, MODELO = 271, 272
FECHA_ORIGINAL, DESFASE_ORIGINAL, FOCAL_35MM = 36867, 36881, 41989
GPS_LAT_REF, GPS_LAT, GPS_LON_REF, GPS_LON, GPS_ALT_REF, GPS_ALT, GPS_RUMBO = 1, 2, 3, 4, 5, 6, 17


class FotoInvalida(ValueError):
    """La foto no se puede leer: formato no soportado (HEIC, por ejemplo), dañada o demasiado grande."""


class NoEsCielo(ValueError):
    """La imagen no parece una foto del cielo (filtro clásico de es_cielo.py). `razones` dice por qué."""

    def __init__(self, razones: list[str], medidas: dict[str, float]):
        super().__init__("Esto no parece el cielo.")
        self.razones, self.medidas = razones, medidas


class FaltanDatos(ValueError):
    """La foto no trae la fecha o el lugar y tampoco llegaron en el formulario. `faltan` dice qué pedir."""

    def __init__(self, faltan: list[str], metadatos: Metadatos | None = None):
        self.faltan = faltan
        self.metadatos = metadatos
        super().__init__("A la foto le faltan datos: " + ", ".join(faltan))


@dataclass
class Metadatos:
    """Paso 1: ¿dónde y cuándo? Lo que se sabe de la foto, venga del EXIF o del formulario."""
    fecha: datetime | None   # con zona horaria (OffsetTimeOriginal; si falta, America/Mexico_City)
    lat: float | None
    lon: float | None
    alt_m: float | None
    rumbo: float | None      # GPSImgDirection (brújula): hacia dónde apuntaba la cámara, grados desde el norte
    focal_35mm: float | None  # distancia focal equivalente a 35 mm, para estimar el campo de visión
    camara: str | None
    origen: str              # "exif" | "formulario" | "mixto" ("ninguno" si la foto no trae nada)
    rumbo_origen: str | None = None  # "exif" (lo escribió la cámara) o "celular" (brújula y giroscopio del navegador)

    def campo_deg(self) -> float:
        """Campo de visión horizontal. Una foto de 35 mm mide 36 mm de ancho; con una lente de distancia focal f,
        el ángulo que cabe es 2·atan(36 / 2f). Ejemplo: f = 26 mm (celular típico) → unos 69°."""
        if self.focal_35mm and self.focal_35mm > 0:
            return round(math.degrees(2 * math.atan(36 / (2 * self.focal_35mm))), 1)
        return CAMPO_POR_OMISION

    def como_dict(self) -> dict:
        d = asdict(self)
        d["fecha"] = self.fecha.isoformat() if self.fecha else None
        d["campo_deg"] = self.campo_deg()
        return d


# ---------------------------------------------------------------- utilidades


@lru_cache(maxsize=1)
def lugares() -> list[dict]:
    """La lista local de lugares de México (lugares.yaml), para cuando la foto no trae GPS."""
    return yaml.safe_load(LUGARES.read_text(encoding="utf-8"))["lugares"]


def lugar(id_: str) -> dict | None:
    return next((x for x in lugares() if x["id"] == id_), None)


@lru_cache(maxsize=1)
def _constelaciones() -> list[dict]:
    """Nombre en español y posición de la etiqueta de cada constelación (ra, dec en grados) de d3-celestial."""
    if not CONSTELACIONES.exists():
        return []
    datos = json.loads(CONSTELACIONES.read_text(encoding="utf-8"))
    # Los nombres traen un espacio tipográfico (U+2005) para dibujarlos; aquí se cambia por un espacio normal.
    return [dict(nombre=c["n"].replace(" ", " "), abrev=c["c"], ra=float(c["ra"]), dec=float(c["dec"]),
                 destacada=str(c.get("r")) == "1") for c in datos["nombres"]]


def _direccion(az: float) -> str:
    """Azimut (0° = norte, 90° = este) → uno de los ocho rumbos de la rosa de los vientos."""
    rumbos = ["norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste"]
    return rumbos[int(((az % 360) + 22.5) // 45) % 8]


def _diferencia_angular(a: float, b: float) -> float:
    """La menor diferencia entre dos azimuts (350° y 10° están a 20°, no a 340°)."""
    return abs((a - b + 180) % 360 - 180)


def _es_heic(contenido: bytes) -> bool:
    """HEIC/HEIF (fotos de iPhone) es un contenedor ISO: los bytes 4-12 dicen «ftypheic», «ftypmif1»…"""
    return contenido[4:8] == b"ftyp" and contenido[8:12] in {b"heic", b"heix", b"hevc", b"heim", b"heis", b"mif1",
                                                             b"msf1", b"avif"}


def _abrir(contenido: bytes) -> Image.Image:
    if _es_heic(contenido):
        raise FotoInvalida("La foto está en formato HEIC (iPhone), que no se puede leer aquí: convierte la foto a JPEG "
                           "(en el iPhone: Ajustes → Cámara → Formatos → Más compatible) y vuelve a subirla.")
    try:
        img = Image.open(io.BytesIO(contenido))
    except (UnidentifiedImageError, OSError) as e:
        raise FotoInvalida("No pude leer la imagen: sube una foto JPEG, PNG o WebP.") from e
    except Image.DecompressionBombError as e:
        raise FotoInvalida("La imagen es demasiado grande para analizarla.") from e
    if img.format not in FORMATOS:
        raise FotoInvalida(f"Formato {img.format} no soportado: sube una foto JPEG, PNG o WebP.")
    if img.width * img.height > MAX_PIXELES:
        raise FotoInvalida("La imagen tiene demasiados píxeles para analizarla (máximo 60 millones).")
    return img


def _racional(v) -> float:
    """EXIF guarda los números con decimales como fracciones (racionales); float() las convierte."""
    if isinstance(v, tuple) and len(v) == 2:  # (numerador, denominador) en Pillow antiguo
        return v[0] / v[1] if v[1] else 0.0
    return float(v)


def _grados(dms, ref) -> float | None:
    """GPS en EXIF: (grados, minutos, segundos) + referencia N/S o E/W. 19° 21′ 36″ N → 19.36; W y S son negativos."""
    try:
        g, m, s = (_racional(x) for x in dms)
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    valor = g + m / 60 + s / 3600
    if isinstance(ref, bytes):
        ref = ref.decode(errors="ignore")
    return -valor if str(ref).strip().upper() in {"S", "W"} else valor


def _zona(nombre: str | None) -> ZoneInfo:
    try:
        return ZoneInfo(nombre or ZONA_POR_OMISION)
    except (KeyError, ValueError):
        return ZoneInfo(ZONA_POR_OMISION)


def _fecha_con_zona(fecha: datetime | str, zona: str | None = None) -> datetime:
    """Una fecha sin zona horaria se interpreta como hora local del lugar (o de la Ciudad de México)."""
    if isinstance(fecha, str):
        fecha = datetime.fromisoformat(fecha.strip())
    return fecha if fecha.tzinfo else fecha.replace(tzinfo=_zona(zona))


# ---------------------------------------------------------------- paso 1: metadatos


def leer_metadatos(contenido: bytes) -> Metadatos:
    """Paso 1 · ¿dónde y cuándo? Lee los metadatos EXIF que el celular escribe dentro de la foto.

    EXIF es una lista de etiquetas numeradas. Pillow (`getexif`) da la principal (marca y modelo de cámara) y dos
    subdirectorios: el de la foto (0x8769) con DateTimeOriginal (36867, «2026:12:07 23:00:00»), OffsetTimeOriginal
    (36881, «-06:00», la zona horaria) y la focal equivalente a 35 mm (41989); y el del GPS (0x8825) con latitud y
    longitud en grados-minutos-segundos más su hemisferio (1-4), la altura (6) y la brújula (17, GPSImgDirection).
    Si la foto pasó por WhatsApp o redes sociales, casi siempre llega sin nada de esto (lo borran por privacidad)."""
    img = _abrir(contenido)
    exif = img.getexif()
    foto = exif.get_ifd(EXIF_IFD)
    gps = exif.get_ifd(GPS_IFD)

    fecha = None
    texto = foto.get(FECHA_ORIGINAL) or exif.get(306)  # 306 = DateTime (fecha de modificación) como respaldo
    if texto:
        try:
            fecha = datetime.strptime(str(texto).strip().rstrip("\x00"), "%Y:%m:%d %H:%M:%S")
        except ValueError:
            fecha = None
    if fecha is not None:
        desfase = str(foto.get(DESFASE_ORIGINAL) or "").strip().rstrip("\x00")
        try:
            signo = -1 if desfase.startswith("-") else 1
            hh, mm = desfase.lstrip("+-").split(":")
            fecha = fecha.replace(tzinfo=timezone(signo * timedelta(hours=int(hh), minutes=int(mm))))
        except ValueError:
            fecha = fecha.replace(tzinfo=_zona(ZONA_POR_OMISION))  # sin zona: se supone hora del centro de México

    lat = _grados(gps[GPS_LAT], gps.get(GPS_LAT_REF, "N")) if GPS_LAT in gps else None
    lon = _grados(gps[GPS_LON], gps.get(GPS_LON_REF, "E")) if GPS_LON in gps else None
    if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180) or (lat == 0 and lon == 0):
        lat = lon = None  # 0,0 es lo que escriben algunas apps cuando no tienen GPS
    alt = None
    if GPS_ALT in gps:
        try:
            alt = _racional(gps[GPS_ALT]) * (-1 if gps.get(GPS_ALT_REF) in (1, b"\x01") else 1)
        except (TypeError, ValueError, ZeroDivisionError):
            alt = None
    rumbo = None
    if GPS_RUMBO in gps:
        try:
            rumbo = _racional(gps[GPS_RUMBO]) % 360
        except (TypeError, ValueError, ZeroDivisionError):
            rumbo = None
    focal = foto.get(FOCAL_35MM)
    focal = float(focal) if focal else None
    camara = " ".join(str(exif.get(k, "")).strip("\x00 ") for k in (MARCA, MODELO)).strip() or None
    hay_algo = any(v is not None for v in (fecha, lat, rumbo, focal, camara))
    return Metadatos(fecha=fecha, lat=None if lat is None else round(lat, 6), lon=None if lon is None else round(lon, 6),
                     alt_m=None if alt is None else round(alt, 1), rumbo=None if rumbo is None else round(rumbo, 1),
                     focal_35mm=focal, camara=camara, origen="exif" if hay_algo else "ninguno",
                     rumbo_origen=None if rumbo is None else "exif")


# ---------------------------------------------------------------- paso 2: el cielo calculado


def _astropy_sin_red() -> None:
    """astropy, sin internet: no descarga tablas de rotación de la Tierra (IERS) y acepta las del paquete."""
    from astropy.utils import iers
    iers.conf.auto_download = False
    iers.conf.iers_degraded_accuracy = "ignore"
    iers.conf.auto_max_age = None


def calcular_cielo(fecha: datetime, lat: float, lon: float, alt_m: float = 0, rumbo: float | None = None,
                   campo_deg: float | None = None, objetos: list[dict] | None = None) -> dict:
    """Paso 2 · ¿qué hay arriba? Astronomía de posición, sin conexión.

    Cada objeto del cielo tiene coordenadas fijas en la esfera celeste (ascensión recta y declinación, como una
    longitud y latitud del cielo). Sabiendo el instante y el lugar, astropy las convierte a coordenadas locales:
    altura sobre el horizonte (0° horizonte, 90° justo arriba) y azimut (0° norte, 90° este). Lo que tiene altura
    positiva estaba sobre el horizonte. El Sol decide la fase: de día (Sol arriba), crepúsculo (Sol entre 0° y 18°
    bajo el horizonte) o noche astronómica (más de 18° abajo). La Luna, su altura y qué tanto está iluminada.

    Las constelaciones se ubican por el punto donde el atlas d3-celestial pone su nombre. Los objetos de SothiX
    llegan en `objetos` (dicts con ra, dec, tipo y nombre) para que este módulo no dependa de la base de datos.
    Si se conoce el rumbo de la cámara (brújula), se marca «en_tu_direccion» lo que cae dentro del campo de la foto:
    azimut a menos de campo/2 del rumbo."""
    from astropy import units as u
    from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_sun
    from astropy.coordinates.errors import NonRotationTransformationWarning
    from astropy.time import Time

    from sothix.services.cielo import noche

    puntos = [dict(o) for o in (objetos or []) if o.get("ra") is not None and o.get("dec") is not None]
    with warnings.catch_warnings():
        # noche() mide la separación Sol-Luna entre marcos geocéntricos; astropy avisa de algo que no afecta aquí.
        warnings.simplefilter("ignore", NonRotationTransformationWarning)
        base = noche(lat, lon, alt_m or 0, puntos, momento=fecha)
    _astropy_sin_red()
    t = Time(fecha)
    marco = AltAz(obstime=t, location=EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=(alt_m or 0) * u.m))
    sol = get_sun(t).transform_to(marco)
    campo = campo_deg or CAMPO_POR_OMISION

    def en_direccion(az: float, alt: float) -> bool | None:
        if rumbo is None:
            return None
        return bool(alt > 0 and _diferencia_angular(az, rumbo) <= campo / 2)

    constelaciones = []
    cs = _constelaciones()
    if cs:
        hz = SkyCoord([c["ra"] for c in cs] * u.deg, [c["dec"] for c in cs] * u.deg).transform_to(marco)
        for c, alt, az in zip(cs, hz.alt.deg, hz.az.deg, strict=True):
            if alt > 0:
                constelaciones.append(dict(nombre=c["nombre"], abrev=c["abrev"], destacada=c["destacada"],
                                           alt=round(float(alt), 1), az=round(float(az), 1),
                                           direccion=_direccion(float(az)),
                                           en_tu_direccion=en_direccion(float(az), float(alt))))
        constelaciones.sort(key=lambda c: -c["alt"])

    arriba = [c for c in base["candidatos"] if c["sobre_horizonte"]]
    for o in arriba:
        o["direccion"] = _direccion(o["az"])
        o["en_tu_direccion"] = en_direccion(o["az"], o["alt"])
    arriba.sort(key=lambda o: (o.get("tipo") != "agujero negro", -(o.get("prioridad") or 0), -o["alt"]))
    por_tipo: dict[str, int] = {}
    for o in arriba:
        por_tipo[o.get("tipo") or "otro"] = por_tipo.get(o.get("tipo") or "otro", 0) + 1

    luna = dict(base["luna"], direccion=_direccion(base["luna"]["az"]), sobre_horizonte=base["luna"]["alt"] > 0)
    fase = base["fase"]
    fase_clave = "dia" if fase == "de día" else "crepusculo" if fase == "crepúsculo" else "noche"
    return dict(
        momento_utc=base["momento"], momento_local=fecha.isoformat(), lugar=dict(lat=lat, lon=lon, alt_m=alt_m or 0),
        fase=fase, fase_clave=fase_clave,
        sol=dict(alt=base["sol_alt"], az=round(float(sol.az.deg), 1), direccion=_direccion(float(sol.az.deg))),
        luna=luna, cenit=base["cenit"],
        rumbo=rumbo, campo_deg=campo if rumbo is not None else None,
        constelaciones=constelaciones,
        constelaciones_en_tu_direccion=[c["nombre"] for c in constelaciones if c["en_tu_direccion"]],
        objetos=arriba[:40], objetos_resumen=dict(sobre_horizonte=len(arriba), total=len(puntos), por_tipo=por_tipo),
        aviso_constelaciones=None if cs else "No encontré el atlas de constelaciones (frontend/public/datos/cielo_base.json).",
    )


# ---------------------------------------------------------------- paso 3: visión por computadora


def _fondo_por_bloques(gris: np.ndarray, bloque: int = 32) -> np.ndarray:
    """Mapa del brillo del fondo del cielo. Se parte la imagen en cuadros de 32×32 px y se toma la mediana de cada uno
    (la mediana ignora las pocas estrellas del cuadro); un filtro de mediana 3×3 sobre esos cuadros quita los que
    tapan una luz grande, y se interpola de vuelta al tamaño original. Es la idea del programa SExtractor."""
    h, w = gris.shape
    ph, pw = (-h) % bloque, (-w) % bloque
    ext = np.pad(gris, ((0, ph), (0, pw)), mode="edge")
    H, W = ext.shape[0] // bloque, ext.shape[1] // bloque
    medianas = np.median(ext.reshape(H, bloque, W, bloque), axis=(1, 3))
    medianas = ndimage.median_filter(medianas, size=3, mode="nearest")
    fondo = ndimage.zoom(medianas, bloque, order=1, mode="nearest")[:h, :w]
    return ndimage.gaussian_filter(fondo, sigma=bloque / 2)


def preparar(contenido: bytes) -> tuple[Image.Image, np.ndarray, tuple[int, int]]:
    """Abre la foto, la endereza según el EXIF y la reduce a 1024 px de lado largo. Devuelve la imagen, sus píxeles
    RGB entre 0 y 1 y el tamaño original. La usan el filtro «¿es cielo?» y la búsqueda de estrellas."""
    img = _abrir(contenido)
    tamano_original = img.size
    if img.format == "JPEG":
        img.draft("RGB", (LADO_ANALISIS, LADO_ANALISIS))  # el decodificador JPEG puede reducir mientras lee: rápido
    img = ImageOps.exif_transpose(img).convert("RGB")
    img.thumbnail((LADO_ANALISIS, LADO_ANALISIS), Image.Resampling.BILINEAR)
    return img, np.asarray(img, dtype=np.float32) / 255.0, tamano_original


def mirar_foto(contenido: bytes) -> dict:
    """Paso 3 · visión por computadora: encuentra las estrellas y mide el brillo del fondo del cielo.

    1. Se reduce la foto a 1024 px de lado largo (una de 12 MP tarda así menos de un segundo) y se pasa a gris.
    2. Se estima el fondo (el resplandor del cielo) por bloques y se resta: queda el residuo, solo lo que sobresale.
    3. El ruido se mide de forma robusta con la MAD (mediana de las desviaciones absolutas): σ ≈ 1.4826·MAD. A
       diferencia de la desviación estándar, unas cuantas estrellas brillantes no la inflan.
    4. Umbral: todo píxel con residuo mayor que 5σ es candidato. Los píxeles vecinos se agrupan en manchas
       (componentes conexas) y en cada mancha se buscan máximos locales (filtro de máximo de 5×5).
    5. Una estrella es una mancha pequeña, redonda y con un solo pico. Se descartan las manchas grandes (la Luna,
       focos, ventanas), las alargadas (cables, edificios, rastros de aviones) y las que tienen muchos picos (nubes
       iluminadas). 6. Se devuelve una miniatura con un círculo en cada estrella encontrada.
    `aspecto` resume la foto: «cielo claro» (fondo brillante y azul: de día), «nublado o con luz» (fondo brillante,
    color cálido de alumbrado o casi sin estrellas) o «cielo oscuro»."""
    img, rgb, tamano_original = preparar(contenido)
    gris = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]

    fondo = _fondo_por_bloques(gris)
    residuo = gris - fondo
    mad = float(np.median(np.abs(residuo - np.median(residuo))))
    sigma = max(1.4826 * mad, 0.5 / 255)  # piso: medio nivel de gris, para imágenes sin ruido (sintéticas)
    umbral = 5 * sigma
    mascara = residuo > umbral
    etiquetas, n = ndimage.label(mascara)
    picos = (residuo == ndimage.maximum_filter(residuo, size=5)) & mascara

    estrellas, rechazadas = [], dict(grandes=0, alargadas=0, varios_picos=0)
    if n:
        indices = np.arange(1, n + 1)
        areas = ndimage.sum_labels(mascara, etiquetas, indices)
        n_picos = ndimage.sum_labels(picos, etiquetas, indices)
        maximos = ndimage.maximum(residuo, etiquetas, indices)
        centros = ndimage.center_of_mass(np.clip(residuo, 0, None), etiquetas, indices)
        cajas = ndimage.find_objects(etiquetas)
        area_max = max(60, int(gris.size * 1.5e-4))  # ~120 px en una imagen de 1024×768
        for k in range(n):
            alto = cajas[k][0].stop - cajas[k][0].start
            ancho = cajas[k][1].stop - cajas[k][1].start
            if areas[k] > area_max:
                rechazadas["grandes"] += 1
                continue
            if areas[k] >= 6 and max(alto, ancho) / max(1, min(alto, ancho)) > 3:
                rechazadas["alargadas"] += 1
                continue
            if n_picos[k] > 2:
                rechazadas["varios_picos"] += 1
                continue
            y, x = centros[k]
            estrellas.append(dict(x=round(float(x), 1), y=round(float(y), 1), brillo=round(float(maximos[k]), 3),
                                  snr=round(float(maximos[k]) / sigma, 1), area=int(areas[k])))
    estrellas.sort(key=lambda e: -e["brillo"])

    brillo_fondo = float(np.median(fondo))
    canal = np.median(rgb.reshape(-1, 3), axis=0) + 1e-6
    azul = float(canal[2] / canal.sum())
    calido = float(canal[0] / canal[2])
    n_est = len(estrellas)
    razones = []
    if brillo_fondo >= 0.45 and azul >= 0.36:
        aspecto = "cielo claro"
        razones.append(f"El fondo es brillante ({brillo_fondo:.2f}) y azul ({azul:.0%} del color): luz del Sol.")
    elif brillo_fondo >= 0.35:
        aspecto = "nublado o con luz"
        razones.append(f"El fondo es brillante ({brillo_fondo:.2f}) pero no azul: nubes iluminadas o mucha luz artificial.")
    elif calido >= 1.25 and n_est < 15:
        aspecto = "nublado o con luz"
        razones.append(f"El fondo tiene tono cálido (rojo/azul = {calido:.2f}), típico del alumbrado público, y hay "
                       f"pocas estrellas.")
    elif n_est < 3:
        aspecto = "nublado o con luz"
        razones.append("Casi no se ven estrellas: puede haber nubes, luz que las opaca o una exposición muy corta.")
    else:
        aspecto = "cielo oscuro"
        razones.append(f"Fondo oscuro ({brillo_fondo:.2f}) con {n_est} estrellas visibles.")

    return dict(
        estrellas=estrellas[:MAX_ESTRELLAS_LISTA], n_estrellas=n_est, brillo_fondo=round(brillo_fondo, 3),
        aspecto=aspecto, razones=razones,
        color=dict(azul=round(azul, 3), rojo_entre_azul=round(calido, 2)),
        ruido_sigma=round(sigma, 4), umbral=round(umbral, 4), manchas=int(n), rechazadas=rechazadas,
        tamano_original=list(tamano_original), tamano_analisis=[img.width, img.height],
        imagen_marcada=_marcar(img, estrellas[:MAX_ESTRELLAS_LISTA]),
    )


def _marcar(img: Image.Image, estrellas: list[dict]) -> str:
    """Miniatura PNG (base64) con un círculo en cada estrella detectada. Solo viaja en la respuesta."""
    peq = img.copy()
    peq.thumbnail((LADO_MARCADA, LADO_MARCADA), Image.Resampling.BILINEAR)
    escala = peq.width / img.width
    d = ImageDraw.Draw(peq)
    for e in estrellas:
        r = max(4.0, math.sqrt(e["area"]) * escala * 1.6)
        x, y = e["x"] * escala, e["y"] * escala
        d.ellipse((x - r, y - r, x + r, y + r), outline=(80, 220, 255), width=1)
    buf = io.BytesIO()
    peq.save(buf, "PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode("ascii")


# ---------------------------------------------------------------- lógica difusa

# Conjuntos difusos (trapecios a, b, c, d: sube de a a b, vale 1 de b a c, baja de c a d), como agente/motor.py.
CONJ_ESTRELLAS = {"pocas": [0, 0, 8, 20], "algunas": [8, 20, 35, 60], "muchas": [35, 60, math.inf, math.inf]}
CONJ_BRILLO = {"oscuro": [0, 0, 0.08, 0.18], "medio": [0.08, 0.18, 0.30, 0.45], "claro": [0.30, 0.45, 1, 1]}
# Valor representativo de cada categoría en el índice 0-1 (0 = cielo de ciudad, 1 = cielo virgen).
VALOR = {"urbano": 0.15, "suburbano": 0.40, "rural": 0.70, "muy oscuro": 0.92}
REGLAS = [  # (estrellas, brillo, conclusión); None = no importa
    (None, "claro", "urbano"),
    ("pocas", "medio", "urbano"),
    ("algunas", "medio", "suburbano"),
    ("muchas", "medio", "rural"),
    ("pocas", "oscuro", "suburbano"),
    ("algunas", "oscuro", "rural"),
    ("muchas", "oscuro", "muy oscuro"),
]


def _texto_regla(e: str | None, b: str) -> str:
    partes = ([f"hay {e} estrellas"] if e else []) + [f"el fondo es {b}"]
    return "Si " + " y ".join(partes)


def _categoria(indice: float) -> str:
    return "urbano" if indice < 0.3 else "suburbano" if indice < 0.55 else "rural" if indice < 0.8 else "muy oscuro"


def indice_oscuridad(n_estrellas: int, brillo_fondo: float, fase: str, aspecto: str | None = None) -> dict:
    """Lógica difusa: índice de cielo oscuro de 0 (ciudad) a 1 (cielo virgen).

    En lugar de cortes duros («más de 20 estrellas = rural»), cada medida pertenece en cierto grado (0 a 1) a
    conjuntos con nombre: 30 estrellas son «algunas» en grado 1 y «muchas» en grado 0. Las reglas combinan los
    conjuntos con Y (el mínimo de los grados): «si hay muchas estrellas y el fondo es oscuro → muy oscuro». Cada
    regla dispara con la fuerza de su condición y el índice es el promedio de los valores de las conclusiones
    pesado por esas fuerzas (defuzzificación por promedio ponderado, estilo Sugeno). La categoría sale del índice.

    Es una estimación, no una medición: no está calibrada con un fotómetro de cielo (SQM) y cambia con la cámara,
    la exposición y la Luna. De día no aplica. `coincide` dice si lo que se ve en la foto concuerda con la fase
    calculada por la hora y el lugar (`aspecto` viene de mirar_foto)."""
    clave = fase if fase in {"dia", "crepusculo", "noche"} else (
        "dia" if "día" in fase or "dia" in fase else "crepusculo" if "crep" in fase else "noche")
    mu_e = {k: round(trapecio(n_estrellas, p), 3) for k, p in CONJ_ESTRELLAS.items()}
    mu_b = {k: round(trapecio(brillo_fondo, p), 3) for k, p in CONJ_BRILLO.items()}
    disparadas = []
    for e, b, concl in REGLAS:
        fuerza = min(mu_e[e] if e else 1.0, mu_b[b])
        if fuerza > 0:
            disparadas.append(dict(regla=f"{_texto_regla(e, b)} → {concl}", conclusion=concl, fuerza=round(fuerza, 3)))
    suma = sum(r["fuerza"] for r in disparadas)
    indice = sum(r["fuerza"] * VALOR[r["conclusion"]] for r in disparadas) / suma if suma else 0.0

    coincide, nota = True, None
    if aspecto is None:
        aspecto = "cielo claro" if brillo_fondo >= 0.45 else "cielo oscuro" if n_estrellas >= 3 else "nublado o con luz"
    if clave in {"noche", "crepusculo"} and aspecto == "cielo claro":
        coincide = False
        nota = ("Según la hora y el lugar ya no había Sol, pero la foto se ve clara: hay mucha luz artificial o la hora "
                "de la cámara está mal (revisa su zona horaria).")
    elif clave == "dia" and aspecto == "cielo oscuro":
        coincide = False
        nota = ("Según la hora y el lugar era de día, pero la foto es oscura y con estrellas: revisa la hora de la "
                "cámara (¿zona horaria?) o la foto es de otro momento.")
    elif clave == "noche" and aspecto == "nublado o con luz":
        nota = "Es de noche, pero se ven pocas estrellas: puede haber nubes o mucha luz artificial."
    elif clave == "crepusculo":
        nota = "Durante el crepúsculo el cielo todavía tiene luz del Sol: el índice sale más bajo que de noche cerrada."

    if clave == "dia":
        return dict(aplica=False, indice=None, categoria=None, pertenencias=dict(estrellas=mu_e, brillo=mu_b),
                    reglas=disparadas, coincide=coincide, nota=nota, aspecto=aspecto,
                    mensaje="De día el índice de cielo oscuro no aplica: el Sol ilumina toda la atmósfera.")
    indice = round(indice, 3)
    return dict(aplica=True, indice=indice, categoria=_categoria(indice), pertenencias=dict(estrellas=mu_e, brillo=mu_b),
                reglas=disparadas, coincide=coincide, nota=nota, aspecto=aspecto,
                mensaje=f"Índice {indice:.2f} de 1: cielo {_categoria(indice)}.")


# ---------------------------------------------------------------- orquestación

LIMITES = [
    "No identifica cada estrella de la foto: cuenta los puntos de luz y muestra qué hay en esa zona del cielo a esa hora.",
    "Los cuásares y agujeros negros de SothiX están ahí aunque tu cámara no los vea: son demasiado débiles para un celular.",
    "El índice de oscuridad es una estimación con lógica difusa, no una medición calibrada: depende de la cámara, la "
    "exposición, las nubes y la Luna.",
]


def analizar(contenido: bytes, fecha: datetime | str | None = None, lat: float | None = None,
             lon: float | None = None, objetos: list[dict] | None = None, alt_m: float | None = None,
             zona: str | None = None, rumbo: float | None = None) -> dict:
    """Orquesta los tres pasos. Lo que llega del formulario (fecha, lat, lon, rumbo) tiene prioridad sobre el EXIF
    porque la persona lo escribió a propósito o lo midió su celular al tomar la foto (`rumbo`: brújula y giroscopio,
    grados desde el norte; ver frontend/src/sensores.ts). Si después de juntar ambos falta la fecha o el lugar, lanza FaltanDatos
    con la lista `faltan` (la interfaz los pide). Una fecha sin zona se toma como hora local (`zona`).
    Antes de todo, el filtro «¿es cielo?» (es_cielo.py): si la imagen no parece el cielo lanza NoEsCielo y no se pide
    fecha ni lugar."""
    veredicto = es_cielo.revisar(preparar(contenido)[1])
    if not veredicto.es_cielo:
        raise NoEsCielo(veredicto.razones, veredicto.medidas)
    md = leer_metadatos(contenido)
    de_exif = {"fecha": md.fecha is not None, "lugar": md.lat is not None}
    if fecha is not None:
        md.fecha = _fecha_con_zona(fecha, zona)
    if lat is not None and lon is not None:
        md.lat, md.lon = float(lat), float(lon)
        md.alt_m = alt_m if alt_m is not None else None
    elif alt_m is not None and md.alt_m is None:
        md.alt_m = alt_m
    if rumbo is not None:
        md.rumbo, md.rumbo_origen = round(float(rumbo) % 360, 1), "celular"
    faltan = [k for k, v in (("fecha", md.fecha), ("lugar", md.lat)) if v is None]
    if faltan:
        raise FaltanDatos(faltan, md)
    usados_exif = [k for k in ("fecha", "lugar") if de_exif[k] and not (
        (k == "fecha" and fecha is not None) or (k == "lugar" and lat is not None))]
    md.origen = "exif" if len(usados_exif) == 2 else "formulario" if not usados_exif else "mixto"

    cielo = calcular_cielo(md.fecha, md.lat, md.lon, md.alt_m or 0, rumbo=md.rumbo,
                           campo_deg=md.campo_deg() if md.rumbo is not None else None, objetos=objetos)
    foto = mirar_foto(contenido)
    oscuridad = indice_oscuridad(foto["n_estrellas"], foto["brillo_fondo"], cielo["fase_clave"], foto["aspecto"])
    notas = []
    if cielo["luna"]["sobre_horizonte"] and cielo["luna"]["iluminacion"] >= 0.5 and cielo["fase_clave"] != "dia":
        notas.append(f"La Luna estaba sobre el horizonte e iluminada al {cielo['luna']['iluminacion']:.0%}: su luz "
                     f"aclara el cielo y oculta estrellas débiles.")
    if oscuridad["nota"]:
        notas.append(oscuridad["nota"])
    arriba = [c["nombre"] for c in cielo["constelaciones"] if c["destacada"]][:4] or \
             [c["nombre"] for c in cielo["constelaciones"]][:4]
    resumen = f"{cielo['fase'].capitalize()}, {foto['n_estrellas']} estrellas detectadas"
    if oscuridad["aplica"]:
        resumen += f", cielo {oscuridad['categoria']}"
    resumen += "."
    if arriba:
        resumen += (" Sobre ti, aunque la luz del Sol no deja verlas: " if cielo["fase_clave"] == "dia" else " Sobre ti: ")
        resumen += ", ".join(arriba) + ("…" if len(cielo["constelaciones"]) > len(arriba) else ".")
    return dict(metadatos=md.como_dict(), cielo=cielo, foto=foto, oscuridad=oscuridad, notas=notas,
                resumen=resumen, limites=LIMITES)
