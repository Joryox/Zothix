"""Paso 4 · Reconocer la Luna, el Sol y los planetas: qué es cada luz grande y qué puntos brillantes son planetas.

Son 14 reglas: 9 para la Luna (REGLAS), 3 para el Sol (REGLAS_DEL_SOL) y 2 que revisan la fecha y el lugar
(REGLAS_DE_LOS_DATOS). Con reglas el sistema puede decir por qué lo decidió. Cada una junta lo que se ve en la foto (las
luces grandes del paso 3 o, de día, la que se parece al Sol) con lo que se calcula para esa hora y ese lugar (astronomia.py).
Se prueban en orden y vale la primera que se cumple; si no se cumple ninguna, no se dice nada.

Por qué esos números:
- La altura del celular sale de la gravedad y es confiable. El rumbo sale de la brújula, que falla cerca de metales.
- Vista desde la Tierra, la Luna nunca se aleja más de 6.5° de la eclíptica, que es el camino del Sol en el cielo.
- El tamaño solo sirve para descartar luces más chicas que la Luna: como sale quemada, puede verse muchas veces más grande.
- Una luz «se ve como la Luna» si la rodea puro cielo, o si es redonda y tiene cielo arriba (la Luna junto a un techo o una
  torre). Un foco solo puede verse igual: por eso, sin estrellas ni brújula, la respuesta es «Parece».
- Con el Sol arriba ninguna luz se toma por la Luna. El Sol se busca aparte y solo en fotos de día (sol.py).
- El Sol se ve desde que está 1° debajo del horizonte, porque el aire dobla su luz y porque su disco mide medio grado.
- Las estrellas reconocidas dicen si la fecha y el lugar pueden ser ciertos: de día no se ven, y las que están debajo del
  horizonte tampoco. Se perdonan 3° y hasta una de cada cuatro, porque alguna se puede reconocer mal cerca de la orilla.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from sothix.services.ia.camara import Camara, proyectar, rotacion
from sothix.services.ia.catalogo import vector
from sothix.services.ia.deteccion import Deteccion, LuzGrande
from sothix.services.ia.sol import SE_PARECE, SE_PARECE_MUCHO

CERCA_DE_LA_LUNA = 3.0     # grados entre la luz y el lugar calculado (la dirección viene de las estrellas)
CAMINO_DE_LA_LUNA = 6.5    # grados: lo más que se aleja de la eclíptica
DIAMETRO_LUNA = 0.52       # grados
NO_MAS_CHICA = 0.8         # se acepta desde el 80 % de ese tamaño, por el error al medir la orilla
ERROR_ALTURA, ERROR_RUMBO = 5.0, 25.0   # grados que pueden fallar los sensores del celular
PURO_CIELO = 0.9           # parte de lo que rodea a la luz que debe ser cielo
REDONDA = 0.85             # o qué tanto se debe parecer a un círculo completo (1 = perfecto), aunque toque un techo
SOL_ARRIBA = -1.0          # grados: desde esa altura se ve el Sol
CERCA_DE_UN_PLANETA = 1.0  # grados entre el punto y el lugar calculado
PUNTO_BRILLANTE = 3.0      # magnitud: un planeta que se ve a simple vista brilla al menos como una estrella así
BAJO_EL_HORIZONTE = -3.0   # grados: una estrella más abajo que esto no se pudo ver desde ahí
NO_SE_VEIAN = 0.25         # con esta parte de las reconocidas debajo del horizonte, los datos no cuadran con la foto
MAS_BRILLANTES = 10        # si no se reconocieron estrellas no hay con qué medir magnitudes: uno de los 10 más brillantes
POLO_ECLIPTICA = vector(270.0, 66.5607)   # el camino del Sol es el círculo que queda a 90° de este punto

# Qué se sabe, qué se exige y qué responde cada regla, en el orden en que se prueban. De aquí sale la tabla del documento.
REGLAS = [
    ("Estrellas reconocidas y fecha", f"La luz está a {CERCA_DE_LA_LUNA:.0f}° o menos de donde iba la Luna", "Es la Luna"),
    ("Estrellas reconocidas y fecha", "La luz cumple lo que pide la regla 3, pero la Luna iba en otra parte",
     "La fecha o el lugar no cuadran con la foto"),
    ("Estrellas reconocidas, sin fecha", "La luz se ve como la Luna, está en su camino (a "
     f"{CAMINO_DE_LA_LUNA}° o menos de la eclíptica) y no es más chica que ella", "Casi seguro es la Luna"),
    ("Fecha y lugar", "La Luna estaba debajo del horizonte", "No es la Luna; puede ser un foco"),
    ("Fecha, lugar y brújula", f"Coinciden la altura ({ERROR_ALTURA:.0f}° o menos) y el rumbo ({ERROR_RUMBO:.0f}° o menos)",
     "Es la Luna"),
    ("Fecha, lugar y brújula", "Coincide la altura, pero no el rumbo", "Parece la Luna; pide ajustar la brújula"),
    ("Fecha, lugar y brújula", "No coincide la altura", "No es la Luna; puede ser un foco"),
    ("Fecha y lugar, sin brújula", "La Luna estaba arriba y solo una luz se ve como ella",
     "Parece la Luna; pide la dirección"),
    ("Solo la foto, de noche", "Solo una luz se ve como la Luna", "Parece la Luna; pregunta cuándo y dónde"),
]

# Las del Sol siguen la cuenta. Se prueban antes que las de la Luna, y solo si no se reconocieron estrellas.
PRIMERA_DEL_SOL = len(REGLAS) + 1
REGLAS_DEL_SOL = [
    ("Fecha, lugar y brújula", f"La luz se parece al Sol y coinciden la altura ({ERROR_ALTURA:.0f}° o menos) y el rumbo "
     f"({ERROR_RUMBO:.0f}° o menos)", "Es el Sol"),
    ("Fecha y lugar", "La luz se parece mucho al Sol y a esa hora estaba arriba. Si se sabe a qué altura apuntaba el "
     "celular, también coincide", "Casi seguro es el Sol"),
    ("Solo la foto, de día", "La luz se parece al Sol", "Parece el Sol; pregunta cuándo y dónde, si no se sabe"),
]

# Las de la fecha y el lugar cierran la cuenta. Se prueban antes que las de la Luna cuando sí se reconocieron estrellas: si
# los datos están mal, no se puede decir dónde iban la Luna y los planetas.
PRIMERA_DE_LOS_DATOS = PRIMERA_DEL_SOL + len(REGLAS_DEL_SOL)
REGLAS_DE_LOS_DATOS = [
    ("Estrellas reconocidas, fecha y lugar", "A esa hora el Sol estaba arriba",
     "La fecha o el lugar no cuadran con la foto"),
    ("Estrellas reconocidas, fecha y lugar", f"El {NO_SE_VEIAN * 100:.0f} % o más de las estrellas reconocidas estaba debajo del "
     "horizonte", "La fecha o el lugar no cuadran con la foto"),
]

ES, CASI, PARECE, NO_ES, NO_CUADRA = "es", "casi seguro", "parece", "no es", "no cuadra"
TITULOS = {ES: "Es la Luna, el satélite de la Tierra.", CASI: "Casi seguro es la Luna, el satélite de la Tierra.",
           PARECE: "Parece la Luna, el satélite de la Tierra."}
TITULOS_DEL_SOL = {c: t.replace("la Luna, el satélite de la Tierra", "el Sol, la estrella más cercana a la Tierra")
                   for c, t in TITULOS.items()}


@dataclass(frozen=True)
class Respuesta:
    """Lo que el sistema dice de una luz grande y cómo lo supo."""
    regla: int                        # cuál de las 14 se cumplió
    respuesta: str                    # es, casi seguro, parece, no es o no cuadra
    titulo: str                       # la respuesta en una frase
    porque: str                       # cómo lo supo
    luz: LuzGrande | None = None      # la luz que es la Luna o el Sol (si lo es)
    separacion: float | None = None   # grados entre la luz y donde se calculó ese astro
    pregunta: str | None = None       # lo que hace falta saber para estar más seguro

    @property
    def es_la_luna(self) -> bool:
        return self.luz is not None and self.regla < PRIMERA_DEL_SOL

    @property
    def es_el_sol(self) -> bool:
        return self.luz is not None and PRIMERA_DEL_SOL <= self.regla < PRIMERA_DE_LOS_DATOS

    def como_dict(self) -> dict:
        return dict(regla=self.regla, respuesta=self.respuesta, titulo=self.titulo, porque=self.porque,
                    pregunta=self.pregunta, separacion=self.separacion)


def separacion(u: np.ndarray, v: np.ndarray) -> float:
    """Grados entre dos direcciones del cielo (vectores unitarios)."""
    return math.degrees(math.acos(float(np.clip(u @ v, -1, 1))))


def donde(astro: dict) -> str:
    """Hacia dónde y qué tan alto: «al este, a 38° de altura»."""
    return f"al {astro['direccion']}, a {astro['alt']:.0f}° de altura"


def describir(luna: dict) -> str:
    """Dónde estaba y en qué fase: lo que se calcula para esa fecha y, si se conoce, ese lugar."""
    fase = luna["fase_lunar"]
    cambia = " Cada noche se verá más delgada." if "menguante" in fase else \
        " Cada noche se verá más llena." if "creciente" in fase else ""
    return (f"Estaba {donde(luna)}. " if "alt" in luna else "") + \
        f"Se veía {luna['iluminacion']:.0%} iluminada ({fase}).{cambia}".replace("%", " %")


def describir_sol(cielo: dict | None) -> str:
    """Dónde estaba el Sol, si se conocen la fecha y el lugar, y el aviso de siempre."""
    lugar = f"Estaba {donde(cielo['sol'])}. " if cielo and cielo["lugar"] is not None else ""
    return lugar + "Nunca lo mires directo: daña los ojos."


def con_articulo(nombre: str) -> str:
    return {"Luna": "la Luna", "Sol": "el Sol"}.get(nombre, nombre)


def _numero(grados: float) -> str:
    return f"{grados:.1f}°" if grados < 10 else f"{grados:.0f}°"


def _hacia(luz: LuzGrande, camara: Camara) -> np.ndarray:
    """La dirección en la que se ve la luz, en el marco de la cámara."""
    return camara.rayos([[luz.x, luz.y]])[0]


def _parecidas(luces: list[LuzGrande]) -> list[LuzGrande]:
    """Las que se ven como la Luna: las rodea puro cielo, o son redondas aunque estén junto a un techo."""
    return [x for x in luces if x.rodeada >= PURO_CIELO or x.redonda >= REDONDA]


def _como_es(luz: LuzGrande) -> str:
    return "es la única luz grande rodeada de puro cielo" if luz.rodeada >= PURO_CIELO else \
        "es la única luz grande y redonda que hay en el cielo de la foto"


def _camino(luz: LuzGrande, camara: Camara, R: np.ndarray) -> bool:
    """¿La luz está en el camino de la Luna y no es más chica que ella?"""
    latitud = 90 - separacion(R @ _hacia(luz, camara), POLO_ECLIPTICA)
    minimo = NO_MAS_CHICA * math.radians(DIAMETRO_LUNA) * camara.f
    return abs(latitud) <= CAMINO_DE_LA_LUNA and luz.diametro >= minimo


def _es_planeta(luz: LuzGrande, camara: Camara, R: np.ndarray, cielo: dict) -> bool:
    """En una foto larga, Venus y Júpiter también salen como luces grandes."""
    return any(p["magnitud"] < 0 and separacion(R @ _hacia(luz, camara), vector(p["ra"], p["dec"])) <= CERCA_DE_UN_PLANETA
               for p in cielo["planetas"])


def _bajo_el_horizonte(luna: dict) -> Respuesta:
    cuando = "todavía no salía" if luna["az"] < 180 else "ya se había metido"
    return Respuesta(4, NO_ES, f"No es la Luna: a esa hora {cuando}. Puede ser un foco.",
                     "calculé dónde estaba la Luna a esa hora en ese lugar, y estaba debajo del horizonte.")


def _con_estrellas(luces: list[LuzGrande], camara: Camara, R: np.ndarray, cielo: dict | None) -> Respuesta | None:
    """Reglas 1 a 4. Las estrellas dicen con precisión hacia dónde apunta cada luz."""
    if cielo is None:
        luz = next((x for x in _parecidas(luces) if _camino(x, camara, R)), None)
        return luz and Respuesta(3, CASI, TITULOS[CASI], "es una luz grande en el camino que sigue la Luna. Lo sé por las "
                                 "estrellas que la rodean.", luz,
                                 pregunta="¿Cuándo la tomaste? Así lo compruebo y agrego los planetas.")
    luna, hay_lugar = cielo["luna"], cielo["lugar"] is not None
    luces = [x for x in luces if not _es_planeta(x, camara, R, cielo)]
    if not luces:
        return None
    lejos = [separacion(R @ _hacia(x, camara), vector(luna["ra"], luna["dec"])) for x in luces]
    k = int(np.argmin(lejos))
    if lejos[k] <= CERCA_DE_LA_LUNA:
        return Respuesta(1, ES, TITULOS[ES], f"es una luz grande y está a {_numero(lejos[k])} de donde la Luna debía estar a "
                         "esa hora. La dirección la sé por las estrellas.", luces[k], round(lejos[k], 1))
    parecidas = _parecidas(luces)
    if any(_camino(x, camara, R) for x in parecidas):
        dato = "La fecha o el lugar no cuadran" if hay_lugar else "La fecha no cuadra"
        return Respuesta(2, NO_CUADRA, f"{dato} con la foto.",
                         f"en la foto hay una luz que parece la Luna. Con esos datos, la Luna estaría a "
                         f"{_numero(min(lejos))} de ahí. Por eso no dibujo la Luna ni los planetas.",
                         separacion=round(min(lejos), 1),
                         pregunta="Revisa la fecha y el lugar." if hay_lugar else "Revisa la fecha.")
    return _bajo_el_horizonte(luna) if parecidas and hay_lugar and not luna["sobre_horizonte"] else None


def _comparar(luces: list[LuzGrande], camara: Camara, sensores: np.ndarray, astro: dict):
    """Con los sensores del celular: la altura de cada luz, si es la que le toca a ese astro, cuánto se aparta su rumbo, y
    cuál luz coincide en las dos cosas (None si ninguna) con los grados que las separan."""
    este, norte, arriba = np.array([sensores @ _hacia(x, camara) for x in luces]).T
    alturas = np.degrees(np.arcsin(np.clip(arriba, -1, 1)))
    dif_altura = np.abs(alturas - astro["alt"])
    dif_rumbo = np.abs((np.degrees(np.arctan2(este, norte)) - astro["az"] + 180) % 360 - 180)
    # Casi arriba de la cabeza el rumbo dice poco: unos pasos a un lado y ya es otro. Ahí se mide sobre el cielo.
    rumbo_bien = (dif_rumbo <= ERROR_RUMBO) | (dif_rumbo * math.cos(math.radians(astro["alt"])) <= ERROR_ALTURA)
    altura_bien = dif_altura <= ERROR_ALTURA
    if not (altura_bien & rumbo_bien).any():
        return alturas, altura_bien, dif_rumbo, None, None
    k = int(np.argmin(np.where(altura_bien & rumbo_bien, dif_altura + dif_rumbo, np.inf)))
    a, z = math.radians(astro["alt"]), math.radians(astro["az"])
    lejos = separacion(np.array([este[k], norte[k], arriba[k]]),
                       np.array([math.cos(a) * math.sin(z), math.cos(a) * math.cos(z), math.sin(a)]))
    return alturas, altura_bien, dif_rumbo, luces[k], round(lejos, 1)


def _con_brujula(luces: list[LuzGrande], camara: Camara, sensores: np.ndarray, luna: dict) -> Respuesta | None:
    """Reglas 5 a 7. Los sensores del celular dicen, más o menos, hacia dónde apunta cada luz."""
    alturas, altura_bien, dif_rumbo, luz, lejos = _comparar(luces, camara, sensores, luna)
    if luz:
        return Respuesta(5, ES, TITULOS[ES], f"es una luz grande y está donde la Luna debía estar a esa hora: {donde(luna)}.",
                         luz, lejos)
    if altura_bien.any():
        k = int(np.argmin(np.where(altura_bien, dif_rumbo, np.inf)))
        return Respuesta(6, PARECE, "Parece la Luna, pero la brújula no coincide.",
                         f"está a la altura que le toca a la Luna, pero no hacia el mismo lado: a esa hora la Luna estaba "
                         f"{donde(luna)}.", luces[k],
                         pregunta="Toma otra con «Apuntar al cielo»: antes, toca «Ajustar» con la Luna en el centro.")
    parecidas = _parecidas(luces)
    return Respuesta(7, NO_ES, "No es la Luna. Puede ser un foco.",
                     f"a esa hora la Luna estaba {donde(luna)}, y esta luz está a {alturas[luces.index(parecidas[0])]:.0f}°.") \
        if parecidas else None


def luna(luces: list[LuzGrande], camara: Camara, R: np.ndarray | None = None, cielo: dict | None = None,
         sensores: np.ndarray | None = None, de_noche: bool = True) -> Respuesta | None:
    """¿Alguna de estas luces grandes es la Luna? `R` es la orientación de la cámara, solo si se reconocieron las
    estrellas. `cielo` viene de astronomia.cielo (si se sabe la fecha) y `sensores` es la orientación que dio el celular
    en el marco del lugar (este, norte, arriba)."""
    hay_lugar = cielo is not None and cielo["lugar"] is not None
    if not luces or (hay_lugar and cielo["sol"]["sobre_horizonte"]):
        return None
    if R is not None:
        return _con_estrellas(luces, camara, R, cielo)
    parecidas = _parecidas(luces)
    if hay_lugar and not cielo["luna"]["sobre_horizonte"]:
        return _bajo_el_horizonte(cielo["luna"]) if parecidas else None
    if hay_lugar and sensores is not None:
        return _con_brujula(luces, camara, sensores, cielo["luna"])
    if len(parecidas) != 1 or not (hay_lugar or de_noche):
        return None
    luz = parecidas[0]
    if hay_lugar:
        return Respuesta(8, PARECE, TITULOS[PARECE], f"{_como_es(luz)}. A esa hora, la Luna estaba "
                         f"{donde(cielo['luna'])}. Un foco podría verse igual.", luz,
                         pregunta="Para estar seguro necesito saber hacia dónde apuntabas: tómala con «Apuntar al cielo», "
                         "en el celular.")
    falta = "Dónde" if cielo is not None else "Cuándo y dónde"
    return Respuesta(9, PARECE, TITULOS[PARECE], f"{_como_es(luz)}. Un foco lejano podría verse igual.", luz,
                     pregunta=f"¿{falta} la tomaste? Así lo compruebo.")


def datos(cielo: dict | None, alturas: np.ndarray) -> Respuesta | None:
    """¿Pueden ser ciertos la fecha y el lugar? Reglas 13 y 14. `alturas` son los grados sobre el horizonte que tenían las
    estrellas reconocidas a esa hora y en ese lugar."""
    if cielo is None or cielo["lugar"] is None or not len(alturas):
        return None
    n = PRIMERA_DE_LOS_DATOS
    if cielo["sol"]["alt"] >= SOL_ARRIBA:
        porque = "en la foto hay estrellas, pero con esos datos era de día."
    elif np.mean(alturas < BAJO_EL_HORIZONTE) >= NO_SE_VEIAN:
        n, porque = n + 1, "con esos datos, esa parte del cielo no se veía desde ahí."
    else:
        return None
    return Respuesta(n, NO_CUADRA, "La fecha o el lugar no cuadran con la foto.",
                     f"{porque} Por eso no dibujo la Luna ni los planetas.", pregunta="Revisa la fecha, la hora y el lugar.")


def sol(luz: LuzGrande | None, camara: Camara, cielo: dict | None = None, sensores: np.ndarray | None = None,
        minimo: float = SE_PARECE) -> Respuesta | None:
    """¿La luz que más se parece al Sol es el Sol? Reglas 10 a 12, solo para fotos de día. Nunca se pide apuntarle con el
    celular para estar más seguro: es peligroso para los ojos."""
    if luz is None or luz.parecido < minimo:
        return None
    hay_lugar = cielo is not None and cielo["lugar"] is not None
    astro = cielo["sol"] if hay_lugar else None
    if hay_lugar and astro["alt"] < SOL_ARRIBA:     # a esa hora era de noche
        return None
    if hay_lugar and sensores is not None:
        _, altura_bien, _, coincide, lejos = _comparar([luz], camara, sensores, astro)
        if coincide:
            return Respuesta(10, ES, TITULOS_DEL_SOL[ES], "su luz se parece a la del Sol y está donde debía estar a esa hora: "
                             f"{donde(astro)}.", luz, lejos)
        if not altura_bien[0]:        # la altura es confiable: si no coincide, es una nube, un reflejo o un foco
            return None
    if hay_lugar and luz.parecido >= SE_PARECE_MUCHO:
        return Respuesta(11, CASI, TITULOS_DEL_SOL[CASI], "su luz se parece mucho a la del Sol. A esa hora, el Sol estaba "
                         f"{donde(astro)}.", luz)
    porque = "su luz se parece a la del Sol. Una nube muy clara o un reflejo podrían verse igual."
    if hay_lugar:
        return Respuesta(12, PARECE, TITULOS_DEL_SOL[PARECE], f"{porque} A esa hora, el Sol estaba {donde(astro)}.", luz)
    return Respuesta(12, PARECE, TITULOS_DEL_SOL[PARECE], porque, luz,
                     pregunta=f"¿{'Dónde' if cielo is not None else 'Cuándo y dónde'} la tomaste? Así lo compruebo.")


def corregir(sensores: np.ndarray, luz: LuzGrande, camara: Camara, astro: dict) -> np.ndarray:
    """La orientación del celular, corregida para que la luz quede justo donde va la Luna. Primero se gira sobre el
    eje vertical (el error de la brújula) y luego se sube o se baja lo que falte. Así el horizonte no se inclina."""
    este, norte, arriba = sensores @ _hacia(luz, camara)
    z = math.radians(astro["az"])
    girar = rotacion([0, 0, 1], math.atan2(este, norte) - z)      # el azimut crece al revés que los ángulos
    subir = rotacion([math.cos(z), -math.sin(z), 0], math.radians(astro["alt"]) - math.asin(np.clip(arriba, -1, 1)))
    return subir @ girar @ sensores


def _punto_brillante(det: Deteccion, camara: Camara, R: np.ndarray, hacia: np.ndarray, usados: set[int],
                     cero: float | None) -> tuple[int, float] | None:
    """El punto más brillante a 1° o menos de esa dirección que no sea una estrella del catálogo, y a cuánto está.
    `cero` convierte el brillo medido en magnitud; sale de las estrellas reconocidas."""
    if not len(det):
        return None
    lejos = np.degrees(np.arccos(np.clip(camara.rayos(det.xy) @ (R.T @ hacia), -1, 1)))
    brilla = np.arange(len(det)) < MAS_BRILLANTES if cero is None else \
        cero - 2.5 * np.log10(np.maximum(det.flujo, 1e-9)) <= PUNTO_BRILLANTE
    cerca = [int(i) for i in np.flatnonzero((lejos <= CERCA_DE_UN_PLANETA) & brilla) if int(i) not in usados]
    return (cerca[0], float(lejos[cerca[0]])) if cerca else None    # vienen del más brillante al más débil


def astros(respuesta: Respuesta | None, det: Deteccion | None = None, camara: Camara | None = None, R: np.ndarray | None = None,
           cielo: dict | None = None, segura: bool = False, usados: set[int] = frozenset(),
           cero: float | None = None) -> list[dict]:
    """La Luna, el Sol y los planetas que se marcan en la foto. `visto` separa lo que el sistema vio de lo que solo
    calculó. Un planeta se ve como un punto: se da por visto si la dirección es segura (viene de las estrellas o ya se
    corrigió con la Luna) y hay un punto brillante donde debía estar."""
    lista = []
    if respuesta and respuesta.luz:
        luz, (clave, nombre) = respuesta.luz, ("sun", "Sol") if respuesta.es_el_sol else ("moon", "Luna")
        lista.append(dict(clave=clave, nombre=nombre, visto=True, certeza=respuesta.respuesta, x=luz.x, y=luz.y,
                          radio=round(luz.diametro / 2, 1), separacion=respuesta.separacion))
    if R is None or cielo is None or (respuesta and respuesta.respuesta == NO_CUADRA):
        return lista
    calculados = [dict(cielo["sol"], clave="sun"), *cielo["planetas"]]
    if not lista:
        calculados.insert(0, dict(cielo["luna"], clave="moon"))
    for c in calculados:
        hacia = vector(c["ra"], c["dec"])
        xy, dentro = proyectar(R, camara, hacia)
        if not dentro[0] or not c.get("sobre_horizonte", True):
            continue
        a = dict(clave=c["clave"], nombre=c["nombre"], visto=False, certeza=None, x=round(float(xy[0, 0]), 1),
                 y=round(float(xy[0, 1]), 1), radio=None, separacion=None)
        punto = _punto_brillante(det, camara, R, hacia, usados, cero) \
            if segura and c.get("como_verlo") == "a simple vista" else None
        if punto:
            i, lejos = punto
            a.update(visto=True, certeza=ES, x=round(float(det.xy[i, 0]), 1), y=round(float(det.xy[i, 1]), 1),
                     separacion=round(lejos, 1))
        lista.append(a)
    return lista
