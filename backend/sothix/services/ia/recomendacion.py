"""Paso 6 (primera parte) · Qué más buscar en el cielo: un sistema experto recomienda hasta tres cosas y dice por qué.

Un sistema experto decide con las reglas que usaría una persona que sabe del tema. Tiene tres partes:
- Hechos: lo que se reconoció en la foto, qué tan oscuro era su cielo y lo que habrá arriba esta noche en ese lugar, que se
  calcula (astronomia.py).
- Base de conocimientos: las 8 REGLAS y las FLECHAS de abajo, y las fichas de la tabla `ficha` (explicacion.py).
- Motor: la lógica difusa del paso 5. Cada regla se cumple en cierto grado, de 0 a 1. El puntaje es el promedio de lo que
  concluyen las reglas, pesado por esos grados (calidad.promediar).

El «por qué» que se lee en la pantalla es la regla que más pesó. Con los mismos datos, la respuesta siempre es la misma.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta

import numpy as np

from sothix.services.ia import astronomia
from sothix.services.ia.calidad import INF, promediar, trapecio
from sothix.services.ia.camara import Camara, local_a_cielo, proyectar
from sothix.services.ia.catalogo import Catalogo, ra_dec, vector

HORA = 21                # si todavía es de día, se recomienda para las 9 de la noche
DE_NOCHE = -12.0         # altura del Sol, en grados, desde la que el cielo ya está oscuro
CADA = 10                # minutos: la hora se redondea para que la respuesta no cambie a cada segundo
ALTURA_MINIMA = 10.0     # grados, lo que mide un puño con el brazo estirado: más abajo todo queda detrás de las casas
CONOCIDAS = 2            # se recomiendan las constelaciones de importancia 1 y 2, que son las que se rotulan en los mapas
ESTRELLAS_FIGURA = 3     # una constelación brilla lo que su tercera estrella: con menos de tres no se ve la figura
CUANTAS, CONVIENE = 3, 0.55   # hasta tres, y solo si su puntaje es de 0.55 o más

# Conjuntos difusos, como los del paso 5: (a, b, c, d) sube de a a b, vale 1 de b a c y baja de c a d.
BRILLA = {"mucho": [-INF, -INF, 2.0, 4.0], "poco": [2.0, 4.0, INF, INF]}     # magnitud: mientras más chica, más brilla
ALTURA = {"baja": [-INF, -INF, 20, 30], "media": [20, 30, 45, 55], "alta": [45, 55, INF, INF]}               # grados
CERCA = [-INF, -INF, 15, 35]             # grados hasta lo más cercano que salió en la foto
CIUDAD = [-INF, -INF, 0.4, 0.7]          # índice de cielo oscuro del paso 5: con 0.4 o menos hay luz de ciudad
LUNA_LLENA = [0.3, 0.7, INF, INF]        # qué parte de la Luna está iluminada: desde 0.7 su luz tapa estrellas

REGLAS = [   # si pasa esto…, conviene recomendarla tanto (1 = mucho, 0 = nada)
    ("una figura de la foto apunta hacia ella", 1.0),
    ("es la Luna o un planeta, y brilla mucho", 0.95),
    ("está cerca de algo que salió en la foto", 0.9),
    ("brilla mucho y está muy arriba", 0.85),
    ("brilla mucho y está a media altura", 0.7),
    ("está cerca del horizonte", 0.2),
    ("brilla poco, y hay luz de ciudad o de la Luna", 0.05),
    ("brilla poco, pero el cielo es oscuro", 0.5),
]
A_FAVOR = 0.5            # de las reglas que concluyen esto o más sale el «por qué»


@dataclass(frozen=True)
class Flecha:
    """Unas estrellas de la foto que apuntan hacia otra parte del cielo, como el cinturón de Orión hacia Sirio."""
    estrellas: tuple[int, ...]   # números Hipparcos, en el orden en que apuntan
    hacia: str                   # adónde: una estrella (su número) o una constelación (su abreviatura)
    texto: str


# Son las que se usan de siempre para no perderse en el cielo. Una prueba mide con el catálogo que apunten bien.
FLECHAS = [
    Flecha((25930, 26311, 26727), "32349", "En tu foto, el cinturón de Orión apunta hacia ahí."),
    Flecha((26727, 26311, 25930), "21421", "En tu foto, el cinturón de Orión apunta hacia ahí."),
    Flecha((25336, 27989), "37279", "En tu foto, los hombros de Orión apuntan hacia ahí."),
    Flecha((24436, 27989), "Gem", "En tu foto, Rigel y Betelgeuse apuntan hacia ahí."),
    Flecha((53910, 54061), "11767", "En tu foto, dos estrellas de la Osa Mayor apuntan hacia ahí."),
    Flecha((54061, 53910), "Leo", "En tu foto, dos estrellas de la Osa Mayor apuntan hacia ahí."),
    Flecha((65378, 67301), "69673", "En tu foto, la cola de la Osa Mayor apunta hacia ahí."),
    Flecha((113881, 113963), "113368", "En tu foto, un lado del cuadro de Pegaso apunta hacia ahí."),
    Flecha((71683, 68702), "Cru", "En tu foto, dos estrellas del Centauro apuntan hacia ahí."),
]
# Las tres forman el triángulo de verano: si en la foto salieron dos, falta la otra.
TRIANGULO_DE_VERANO = (91262, 102098, 97649)


@dataclass
class Hechos:
    """Lo que las reglas saben de la foto. Vacío si no hay foto («Esta noche») o si no se reconoció nada."""
    estrellas: list[int] = field(default_factory=list)     # las que se reconocieron (posición en el catálogo)
    salieron: set[str] = field(default_factory=set)        # lo que ya está en la foto: no se vuelve a recomendar
    astros: list[tuple[str, str]] = field(default_factory=list)   # la Luna y los planetas que se vieron (clave, nombre)
    fecha: datetime | None = None
    oscuridad: float | None = None                         # el índice del paso 5; None si no se pudo medir


@dataclass(frozen=True, eq=False)
class Candidato:
    """Algo que se podría recomendar."""
    clave: str                # moon, venus…; Ori, UMa…; o el número Hipparcos de una estrella
    nombre: str               # con su artículo: «la Osa Mayor»
    tipo: str                 # luna, planeta, constelación o estrella
    magnitud: float
    hacia: np.ndarray         # su dirección en el cielo
    alt: float
    az: float
    constelacion: str | None = None


def esta_noche(ahora: datetime, lat: float, lon: float) -> datetime:
    """Para qué hora se recomienda: para ahora, si ya es de noche; si no, para las 9 o para cuando oscurezca."""
    ahora = ahora.replace(minute=ahora.minute // CADA * CADA, second=0, microsecond=0)
    minutos = np.arange(0, 24 * 60, CADA)
    sol = astronomia.alturas_del_sol(ahora, lat, lon, minutos)
    if sol[0] <= DE_NOCHE:
        return ahora
    faltan = (ahora.replace(hour=HORA, minute=0) - ahora).total_seconds() / 60
    oscuras = minutos[(sol <= DE_NOCHE) & (minutos >= faltan)]
    # Cerca de los polos hay noches en las que no oscurece: se toma el momento en que el Sol está más abajo.
    return ahora + timedelta(minutes=int(oscuras[0] if len(oscuras) else minutos[np.argmin(sol)]))


def de_la_foto(r: dict, cat: Catalogo) -> Hechos:
    """Los hechos salen de la respuesta de los pasos 1 a 5: no se recomienda con nada que no se haya medido."""
    posicion = {int(h): k for k, h in enumerate(cat.hip)}
    vistas = [posicion[e["hip"]] for e in r["estrellas"]]
    salieron = {e["constelacion"] for e in r["estrellas"]} | {a["clave"] for a in r["astros"]}
    o = r["orientacion"]
    if r["reconocida"]:    # también lo que cae dentro de la foto aunque no se haya reconocido
        camara = Camara(r["ancho"], r["alto"], o["f"], o["k1"], o["dx"], o["dy"])
        centros = {ab: centro for ab, (centro, _) in _figuras(cat).items()}
        dentro = proyectar(np.array(o["R"]), camara, np.array([*centros.values()]))[1]
        salieron |= {ab for ab, d in zip(centros, dentro, strict=True) if d}
        salieron |= {str(e["hip"]) for e in r["capas"]["estrellas"]}
    fecha = r["metadatos"]["fecha"]
    return Hechos(vistas, salieron, [(a["clave"], a["nombre"]) for a in r["astros"] if a["visto"]],
                  datetime.fromisoformat(fecha) if fecha else None, (r["calidad"] or {}).get("indice"))


def _figuras(cat: Catalogo) -> dict[str, tuple[np.ndarray, float]]:
    """De cada constelación conocida, el centro de su dibujo y qué tanto brilla."""
    figuras = {}
    for ab, c in cat.constelaciones.items():
        estrellas = cat.figura(ab)
        if c["rango"] <= CONOCIDAS and len(estrellas):
            centro = cat.vec[estrellas].sum(axis=0)
            figuras[ab] = (centro / np.linalg.norm(centro),
                           float(cat.magnitud[estrellas[:ESTRELLAS_FIGURA][-1]]))
    return figuras


def flechas(hechos: Hechos, cat: Catalogo) -> dict[str, Flecha]:
    """Hacia dónde apunta lo que se reconoció en la foto."""
    vistas = {int(cat.hip[k]) for k in hechos.estrellas}
    lista = {f.hacia: f for f in FLECHAS if vistas.issuperset(f.estrellas)}
    otras = [h for h in TRIANGULO_DE_VERANO if h in vistas]
    if len(otras) == 2:
        falta, = set(TRIANGULO_DE_VERANO) - set(otras)
        a, b = (cat.nombre[int(np.flatnonzero(cat.hip == h)[0])] for h in otras)
        lista[str(falta)] = Flecha(tuple(otras), str(falta), f"Con {a} y {b}, de tu foto, forma el triángulo de verano.")
    return lista


def candidatos(cat: Catalogo, cielo: dict, local: np.ndarray, señaladas=(), salieron=frozenset()) -> list[Candidato]:
    """Lo que está a buena altura a esa hora y no salió en la foto. `local` es la rotación del lugar al cielo. Una
    estrella sola únicamente se recomienda si algo de la foto apunta hacia ella: sin esa ayuda es difícil saber cuál es."""
    todos = []

    def agregar(clave: str, nombre: str, tipo: str, magnitud: float, hacia: np.ndarray, constelacion: str | None = None):
        este, norte, arriba = hacia @ local
        alt, az = math.degrees(math.asin(np.clip(arriba, -1, 1))), math.degrees(math.atan2(este, norte)) % 360
        if alt >= ALTURA_MINIMA and clave not in salieron:
            todos.append(Candidato(clave, nombre, tipo, magnitud, hacia, round(alt, 1), round(az, 1), constelacion))

    luna = cielo["luna"]
    if luna["fase_lunar"] != "luna nueva":
        agregar("moon", "la Luna", "luna", luna["magnitud"], vector(luna["ra"], luna["dec"]))
    for p in cielo["planetas"]:
        if p["como_verlo"] == "a simple vista" and p["se_ve"]:
            agregar(p["clave"], p["nombre"], "planeta", p["magnitud"], vector(p["ra"], p["dec"]))
    for ab, (centro, magnitud) in _figuras(cat).items():
        agregar(ab, cat.constelacion_con_articulo(ab), "constelación", magnitud, centro, ab)
    for clave in señaladas:
        if clave.isdigit():
            k = int(np.flatnonzero(cat.hip == int(clave))[0])
            agregar(clave, cat.etiqueta(k), "estrella", float(cat.magnitud[k]), cat.vec[k], str(cat.constelacion[k]))
    return todos


def _lo_mas_cercano(c: Candidato, cat: Catalogo, hechos: Hechos, cielo: dict) -> tuple[float, str]:
    """A cuántos grados está de algo que salió en la foto, y de qué. La Luna y los planetas se mueven entre las estrellas:
    solo cuentan si la foto es de esa misma noche."""
    cerca = [(180.0, "")]
    if hechos.estrellas:
        grados = np.degrees(np.arccos(np.clip(cat.vec[hechos.estrellas] @ c.hacia, -1, 1)))
        k = int(np.argmin(grados))
        cerca.append((float(grados[k]), cat.de_la_constelacion(str(cat.constelacion[hechos.estrellas[k]]))))
    if hechos.fecha and abs(datetime.fromisoformat(cielo["momento"]) - hechos.fecha) < timedelta(hours=12):
        astros = {"moon": cielo["luna"], **{p["clave"]: p for p in cielo["planetas"]}}
        for clave, nombre in hechos.astros:
            if clave in astros:
                hacia = vector(astros[clave]["ra"], astros[clave]["dec"])
                cerca.append((math.degrees(math.acos(float(np.clip(hacia @ c.hacia, -1, 1)))),
                              "de la Luna" if clave == "moon" else f"de {nombre}"))
    return min(cerca)


def puntuar(c: Candidato, luz: float, cerca: tuple[float, str] = (180.0, ""), flecha: Flecha | None = None) -> dict:
    """Qué tanto conviene recomendarla. `luz` dice cuánto estorba la luz de la ciudad o de la Luna, de 0 a 1."""
    mucho, poco = (trapecio(c.magnitud, BRILLA[x]) for x in ("mucho", "poco"))
    alta, media, baja = (trapecio(c.alt, ALTURA[x]) for x in ("alta", "media", "baja"))
    fuerzas = [1.0 if flecha else 0.0, mucho if c.tipo in ("luna", "planeta") else 0.0, trapecio(cerca[0], CERCA),
               min(mucho, alta), min(mucho, media), baja, min(poco, luz), min(poco, 1 - luz)]   # Y = el menor de los grados
    brilla = "Sus estrellas brillan" if c.tipo == "constelación" else "Brilla"
    razones = [flecha.texto if flecha else "", "Es lo que más brilla de noche." if c.tipo == "luna" else
               "Brilla más que casi todas las estrellas.", f"Está cerca {cerca[1]}, que salió en tu foto.",
               f"{brilla} mucho y está muy arriba.", f"{brilla} mucho y está a media altura.", "", "",
               f"{brilla} poco, pero el cielo de tu foto es oscuro."]
    reglas = [dict(regla=n, si=si, fuerza=round(fuerza, 2), valor=valor)
              for n, ((si, valor), fuerza) in enumerate(zip(REGLAS, fuerzas, strict=True), 1) if round(fuerza, 2) > 0]
    a_favor = [x for x in reglas if x["valor"] >= A_FAVOR]
    gana = max(a_favor, key=lambda x: x["fuerza"] * x["valor"])["regla"] if a_favor else None
    return dict(puntaje=round(promediar([(x["fuerza"], x["valor"]) for x in reglas]), 2), regla=gana,
                porque=razones[gana - 1] if gana else None, reglas=reglas)


def recomendar(cat: Catalogo, ahora: datetime, lat: float, lon: float, hechos: Hechos | None = None) -> dict:
    """Hasta tres cosas para buscar esta noche desde ese lugar, de la que más conviene a la que menos."""
    hechos = hechos or Hechos()
    momento = esta_noche(ahora, lat, lon)
    cielo, local = astronomia.cielo(momento, lat, lon), local_a_cielo(momento, lat, lon)
    luna = cielo["luna"]
    # Si no se midió qué tan oscuro es el cielo, se supone luz de ciudad: lo que se ve así, se ve en cualquier parte.
    luz = max(1.0 if hechos.oscuridad is None else trapecio(hechos.oscuridad, CIUDAD),
              trapecio(luna["iluminacion"], LUNA_LLENA) if luna["sobre_horizonte"] else 0.0)      # O = el mayor
    apuntan = flechas(hechos, cat)
    probados = candidatos(cat, cielo, local, apuntan, hechos.salieron)
    oscurece = cielo["sol"]["alt"] <= DE_NOCHE + 1      # un grado de margen: `esta_noche` redondea la hora
    if not oscurece:
        probados = [c for c in probados if c.tipo in ("luna", "planeta")]
    puntuados = [(c, puntuar(c, luz, _lo_mas_cercano(c, cat, hechos, cielo), apuntan.get(c.clave))) for c in probados]
    puntuados.sort(key=lambda x: (-x[1]["puntaje"], x[0].magnitud, x[0].clave))
    lista, constelaciones = [], set()
    for c, p in puntuados:
        if len(lista) == CUANTAS or p["puntaje"] < CONVIENE:
            break
        if c.constelacion in constelaciones:     # una estrella y su constelación serían lo mismo dos veces
            continue
        if c.constelacion:
            constelaciones.add(c.constelacion)
        ra, dec = (round(float(v), 3) for v in ra_dec(c.hacia))
        flecha = apuntan.get(c.clave)
        lista.append(dict(clave=c.clave, nombre=c.nombre, tipo=c.tipo, constelacion=c.constelacion,
                          donde=astronomia.donde(astronomia.direccion(c.az), c.alt), **p,
                          facil=c.magnitud <= sum(BRILLA["mucho"][2:]) / 2, alt=c.alt, az=c.az, ra=ra, dec=dec,
                          flecha=list(flecha.estrellas) if flecha else None))
    return dict(momento=momento.isoformat(), es_ahora=momento <= ahora, oscurece=oscurece, luz=round(luz, 2),
                probados=len(probados), lista=lista)
