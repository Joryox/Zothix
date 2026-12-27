"""Astronomía de posición con astropy, sin conexión: dónde están el Sol, la Luna y los planetas en un instante dado.

Cada astro tiene una posición en la esfera celeste: ascensión recta y declinación, como una longitud y una latitud del
cielo. Las estrellas casi no se mueven entre sí; el Sol, la Luna y los planetas sí, y astropy los calcula con su
efeméride interna (nada se descarga). Si además se conoce el lugar, se pasan a coordenadas locales: altura sobre el
horizonte (0° horizonte, 90° justo arriba) y azimut (0° norte, 90° este).

Se usa para dibujar los planetas, la Luna y el horizonte sobre la foto (paso 5) y en el planetario.
"""
from __future__ import annotations

import math
import warnings
from datetime import datetime, timedelta

import numpy as np

# Nombre en astropy, nombre en español y con qué se alcanza a ver.
PLANETAS = [
    ("mercury", "Mercurio", "a simple vista"), ("venus", "Venus", "a simple vista"),
    ("mars", "Marte", "a simple vista"), ("jupiter", "Júpiter", "a simple vista"),
    ("saturn", "Saturno", "a simple vista"), ("uranus", "Urano", "con binoculares"),
    ("neptune", "Neptuno", "con telescopio"),
]
RADIO_KM = {"mercury": 2439.7, "venus": 6051.8, "mars": 3396.2, "jupiter": 71492.0, "saturn": 60268.0,
            "uranus": 25559.0, "neptune": 24764.0, "moon": 1737.4}
UA_KM = 149_597_870.7
POLO_SATURNO = (40.589, 83.537)  # ascensión recta y declinación del polo norte de Saturno: orienta sus anillos
REFRACCION = -0.6                # un astro «sale» cuando su altura llega a −0.6° (la atmósfera lo levanta)
SOL_BAJO_PARA_VER = -6.0         # con el Sol más abajo que esto ya se distinguen los planetas
ALTURA_MINIMA_VER = 5.0          # y deben estar al menos 5° sobre el horizonte
RUMBOS = ["norte", "noreste", "este", "sureste", "sur", "suroeste", "oeste", "noroeste"]


def sin_red() -> None:
    """astropy, sin internet: no descarga tablas de rotación de la Tierra (IERS) y acepta las que trae el paquete
    (la precisión que se pierde es de fracciones de segundo de arco, mucho menos de lo que se ve en una foto)."""
    from astropy.coordinates import solar_system_ephemeris
    from astropy.utils import iers

    iers.conf.auto_download = False
    iers.conf.iers_degraded_accuracy = "ignore"
    iers.conf.auto_max_age = None
    solar_system_ephemeris.set("builtin")


def direccion(az: float) -> str:
    """Azimut → uno de los ocho rumbos de la rosa de los vientos."""
    return RUMBOS[int(((az % 360) + 22.5) // 45) % 8]


def fase_del_dia(sol_alt: float) -> tuple[str, str]:
    """De día (Sol arriba), crepúsculo (Sol hasta 18° bajo el horizonte) o de noche. Devuelve (texto, clave)."""
    if sol_alt > 0:
        return "de día", "dia"
    if sol_alt > -18:
        return "crepúsculo", "crepusculo"
    return "de noche", "noche"


def _magnitud(clave: str, r_sol: float, delta: float, fase_deg: float, inclinacion_anillos: float | None) -> float:
    """Brillo aparente (magnitud; más pequeño = más brillante) con las fórmulas del Astronomical Almanac: un valor base
    + 5·log10(r·Δ) (r = distancia al Sol, Δ = distancia a la Tierra, en UA) + un término por el ángulo de fase i.
    Saturno suma el efecto de sus anillos según cuánto se abren (B). Acierta a unas décimas de magnitud."""
    i = fase_deg
    base = 5 * math.log10(r_sol * delta)
    if clave == "mercury":
        return -0.42 + base + 0.0380 * i - 0.000273 * i**2 + 0.000002 * i**3
    if clave == "venus":
        return -4.40 + base + 0.0009 * i + 0.000239 * i**2 - 0.00000065 * i**3
    if clave == "mars":
        return -1.52 + base + 0.016 * i
    if clave == "jupiter":
        return -9.40 + base + 0.005 * i
    if clave == "saturn":
        b = math.radians(inclinacion_anillos or 0.0)
        return -8.88 + base + 0.044 * i - 2.60 * abs(math.sin(b)) + 1.25 * math.sin(b) ** 2
    if clave == "moon":
        return -12.73 + 0.026 * abs(i) + 4e-9 * i**4
    return {"uranus": -7.19, "neptune": -6.87}[clave] + base


def _vector(ra_deg: float, dec_deg: float) -> np.ndarray:
    ra, dec = math.radians(ra_deg), math.radians(dec_deg)
    return np.array([math.cos(dec) * math.cos(ra), math.cos(dec) * math.sin(ra), math.sin(dec)])


def _fisica(clave: str, cuerpo, sol) -> dict:
    """Distancia (UA y minutos luz), tamaño aparente (segundos de arco), parte iluminada y brillo. Del triángulo
    Sol–Tierra–astro: r² = R² + Δ² − 2·R·Δ·cos(elongación) da la distancia al Sol y el ángulo de fase."""
    from astropy import units as u

    delta = float(cuerpo.distance.to(u.AU).value)
    r_tierra = float(sol.distance.to(u.AU).value)
    elong = float(cuerpo.separation(sol).rad)
    r_sol = math.sqrt(max(1e-12, r_tierra**2 + delta**2 - 2 * r_tierra * delta * math.cos(elong)))
    fase = math.degrees(math.acos(max(-1.0, min(1.0, (r_sol**2 + delta**2 - r_tierra**2) / (2 * r_sol * delta)))))
    inclinacion = None
    if clave == "saturn":  # B: cuánto se ven abiertos los anillos desde la Tierra
        hacia = _vector(float(cuerpo.ra.deg), float(cuerpo.dec.deg))
        inclinacion = math.degrees(math.asin(max(-1.0, min(1.0, -float(hacia @ _vector(*POLO_SATURNO))))))
    return dict(distancia_ua=round(delta, 4), distancia_luz_min=round(delta * UA_KM / 299_792.458 / 60, 1),
                diametro_arcseg=round(2 * math.degrees(math.atan(RADIO_KM[clave] / (delta * UA_KM))) * 3600, 1),
                iluminacion=round((1 + math.cos(math.radians(fase))) / 2, 2),
                magnitud=round(_magnitud(clave, r_sol, delta, fase, inclinacion), 1),
                inclinacion_anillos=None if inclinacion is None else round(inclinacion, 1))


def eventos(clave: str, ubicacion, fecha: datetime, paso_min: int = 10) -> dict:
    """Cuándo sale, culmina (se pone más alto) y se oculta un astro en las 24 horas siguientes: se calcula su altura
    cada `paso_min` minutos y se interpola dónde cruza −0.6°. Las horas son del reloj del lugar."""
    from astropy import units as u
    from astropy.coordinates import AltAz, get_body
    from astropy.time import Time

    minutos = np.arange(0, 24 * 60 + paso_min, paso_min)
    tiempos = Time(fecha) + minutos * u.min
    alt = get_body(clave, tiempos, ubicacion).transform_to(AltAz(obstime=tiempos, location=ubicacion)).alt.deg

    def hora(m: float) -> str:
        momento = fecha + timedelta(minutes=float(m))
        return momento.strftime("%H:%M") + (" (mañana)" if momento.date() != fecha.date() else "")

    sale = se_oculta = culmina = culmina_alt = None
    for k in range(len(alt) - 1):
        cruce = float(minutos[k] + paso_min * (REFRACCION - alt[k]) / (alt[k + 1] - alt[k])) if alt[k + 1] != alt[k] else 0
        if sale is None and alt[k] < REFRACCION <= alt[k + 1]:
            sale = hora(cruce)
        if se_oculta is None and alt[k] >= REFRACCION > alt[k + 1]:
            se_oculta = hora(cruce)
        if culmina is None and 0 < k and alt[k] >= alt[k - 1] and alt[k] > alt[k + 1] and alt[k] > REFRACCION:
            culmina, culmina_alt = hora(minutos[k]), round(float(alt[k]), 1)
    return dict(sale=sale, culmina=culmina, culmina_alt=culmina_alt, se_oculta=se_oculta)


def angulo_de_fase(fecha: datetime) -> float:
    """Cuántos grados le lleva la Luna al Sol sobre la eclíptica (el camino del Sol en el cielo), de 0 a 360, vista
    desde el centro de la Tierra: 0 = luna nueva, 90 = cuarto creciente, 180 = luna llena, 270 = cuarto menguante."""
    from astropy.coordinates import GeocentricTrueEcliptic, get_body, get_sun
    from astropy.time import Time

    sin_red()
    t = Time(fecha)
    marco = GeocentricTrueEcliptic(equinox=t, obstime=t)
    luna, sol = (c.transform_to(marco).lon.deg for c in (get_body("moon", t), get_sun(t)))
    return float(luna - sol) % 360


def fase_lunar(iluminacion: float, angulo: float) -> str:
    """El nombre de la fase. Cuánto está iluminada no basta, porque se ve igual antes y después de la luna llena: el
    ángulo de la Luna al Sol dice si va creciendo (menos de 180°) o menguando."""
    creciente = angulo < 180
    if iluminacion < 0.03:
        return "luna nueva"
    if iluminacion > 0.97:
        return "luna llena"
    if 0.4 <= iluminacion <= 0.6:
        return "cuarto creciente" if creciente else "cuarto menguante"
    if iluminacion < 0.4:
        return "creciente" if creciente else "menguante"
    return "gibosa creciente" if creciente else "gibosa menguante"


def cielo(fecha: datetime, lat: float | None = None, lon: float | None = None, alt_m: float = 0.0,
          con_eventos: bool = True) -> dict:
    """El Sol, la Luna y los siete planetas en `fecha` (con zona horaria). Sin lugar se dan solo sus posiciones en el
    cielo (ascensión recta y declinación, vistas desde el centro de la Tierra); con lugar, también su altura, su
    azimut, si se ven y cuándo salen y se ocultan. Todo en el mismo marco que el catálogo de estrellas."""
    from astropy import units as u
    from astropy.coordinates import AltAz, EarthLocation, get_body, get_sun
    from astropy.coordinates.errors import NonRotationTransformationWarning
    from astropy.time import Time

    from sothix.services.ia.catalogo import constelacion_de

    sin_red()
    t = Time(fecha)
    ubicacion = None if lat is None or lon is None else EarthLocation(lat=lat * u.deg, lon=lon * u.deg,
                                                                      height=(alt_m or 0) * u.m)
    marco = AltAz(obstime=t, location=ubicacion) if ubicacion is not None else None
    salida: dict = dict(momento=fecha.isoformat(), lugar=None if ubicacion is None else dict(lat=lat, lon=lon))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", NonRotationTransformationWarning)
        sol = get_sun(t)

        def local(cuerpo) -> dict:
            if marco is None:
                return {}
            hz = cuerpo.transform_to(marco)
            alt, az = float(hz.alt.deg), float(hz.az.deg)
            return dict(alt=round(alt, 1), az=round(az, 1), direccion=direccion(az), sobre_horizonte=alt > 0)

        sol_local = local(sol)
        salida["sol"] = dict(nombre="Sol", ra=round(float(sol.ra.deg), 4), dec=round(float(sol.dec.deg), 4), **sol_local)
        sol_alt = sol_local.get("alt")
        if sol_alt is not None:
            salida["fase"], salida["fase_clave"] = fase_del_dia(sol_alt)
        else:
            salida["fase"] = salida["fase_clave"] = None

        luna = get_body("moon", t, ubicacion)
        luna_fis = _fisica("moon", luna, sol)
        salida["luna"] = dict(nombre="Luna", ra=round(float(luna.ra.deg), 4), dec=round(float(luna.dec.deg), 4),
                              constelacion=constelacion_de(float(luna.ra.deg), float(luna.dec.deg)),
                              fase_lunar=fase_lunar(luna_fis["iluminacion"], angulo_de_fase(fecha)),
                              iluminacion=luna_fis["iluminacion"], magnitud=luna_fis["magnitud"],
                              diametro_arcseg=luna_fis["diametro_arcseg"], **local(luna),
                              **(eventos("moon", ubicacion, fecha) if con_eventos and ubicacion is not None else {}))

        planetas = []
        for clave, nombre, como in PLANETAS:
            cuerpo = get_body(clave, t, ubicacion)
            loc = local(cuerpo)
            elong = float(cuerpo.separation(sol).deg)
            se_ve = None
            if loc:
                se_ve = bool(loc["alt"] >= ALTURA_MINIMA_VER and sol_alt <= SOL_BAJO_PARA_VER and elong > 10)
            planetas.append(dict(
                nombre=nombre, clave=clave, ra=round(float(cuerpo.ra.deg), 4), dec=round(float(cuerpo.dec.deg), 4),
                constelacion=constelacion_de(float(cuerpo.ra.deg), float(cuerpo.dec.deg)), como_verlo=como,
                elongacion_sol=round(elong, 1), se_ve=se_ve, **_fisica(clave, cuerpo, sol), **loc,
                **(eventos(clave, ubicacion, fecha) if con_eventos and ubicacion is not None else {})))
        salida["planetas"] = planetas
    return salida
