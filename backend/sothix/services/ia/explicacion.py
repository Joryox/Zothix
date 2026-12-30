"""Paso 6 (segunda parte) · Explicar con palabras sencillas qué se ve en la foto y qué se recomienda buscar.

Cada frase sale de uno de tres lugares: un hecho que midieron los pasos 1 a 5, un dato del catálogo o una ficha de la tabla
`ficha` que ya revisó una persona. No hay otro. Las frases están escritas de antemano; el programa elige cuáles van y las
llena con lo que midió. Por eso no puede inventar, y una prueba lo revisa: cada nombre y cada número de la explicación deben
tener de dónde salir (revisar.py).

No usa un modelo de lenguaje como ChatGPT o Gemini. Esos modelos a veces inventan, sus condiciones limitan que los usen niños
y harían depender al sistema de otra empresa, de una llave y de un pago.
"""
from __future__ import annotations

from datetime import datetime

import numpy as np

from sothix.services.ia import astronomia, cuerpos, metadatos, recomendacion
from sothix.services.ia.catalogo import Catalogo

HACEN_FALTA = 10         # puntos de luz con los que el paso 4 suele tener suficiente
POCO_CIELO = 0.35        # con menos cielo que esto en la foto conviene apuntar más arriba
MOVIDA = 0.5             # si la mitad de las manchas de luz salieron alargadas, la foto está movida
LUNA_BRILLANTE = 0.7     # parte iluminada de la Luna desde la que su luz tapa estrellas

# Por qué no se buscaron estrellas (paso 2 o 3) y qué hacer.
SIN_BUSCAR = {
    "captura": ("Parece una captura de pantalla o un documento.", "Sube la foto tal como salió de la cámara."),
    "poco cielo": ("Casi no hay cielo en la foto.", "Apunta más arriba, donde solo se vea el cielo."),
    "cielo claro": ("El cielo de la foto es muy claro y no se ven estrellas.", "Toma otra cuando ya esté oscuro."),
}
LUZ_DEL_CIELO = {"urbano": "El cielo tenía mucha luz. Aun así", "suburbano": "El cielo tenía algo de luz. Aun así",
                 "rural": "El cielo estaba oscuro:", "muy oscuro": "El cielo estaba muy oscuro:"}
TRES_CONSEJOS = ["Apoya el celular en algo firme.", "Usa el modo noche.", "Aléjate de los focos."]


def _lista(nombres: list[str]) -> str:
    return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]


def _frase(texto: str) -> str:
    return texto[:1].upper() + texto[1:]


def _a(nombre: str) -> str:
    """«a Orión», pero «la Osa Mayor»."""
    return nombre if nombre.startswith(("el ", "la ", "los ")) else f"a {nombre}"


def _tambien(nombres: list[str], que_son: str = "") -> list[str]:
    return [f"También {'salió' if len(nombres) == 1 else 'salieron'} {_lista(nombres)}{que_son}."] if nombres else []


def que_es(clave: str, cat: Catalogo, fichas: dict[str, dict]) -> str:
    """Qué es, en una frase: la de su ficha, si alguien ya la revisó, o lo que dice el catálogo."""
    if clave in fichas:
        return fichas[clave]["que_es"]
    if clave == "moon":
        return "Es el satélite de la Tierra."
    if clave in {p for p, _, _ in astronomia.PLANETAS}:
        return "Es un planeta."
    if not clave.isdigit():
        brillante = next((cat.nombre[k] for k in np.flatnonzero(cat.constelacion == clave) if cat.nombre[k]), None)
        return "Es una constelación." if brillante is None else f"Es una constelación. Su estrella más brillante es {brillante}."
    k = int(np.flatnonzero(cat.hip == int(clave))[0])     # el catálogo va de la más brillante a la más débil
    if k == 0:
        return "Es la estrella más brillante de la noche."
    if cat.vec[k, 2] > 0.999:                             # a menos de 3° del polo norte del cielo
        return "Marca el norte y casi no se mueve."
    return "Es una de las 20 estrellas más brillantes de la noche." if k < 20 else \
        f"Es una estrella {cat.de_la_constelacion(str(cat.constelacion[k]))}."


# ---------------------------------------------------------------- qué se ve en la foto


def _constelaciones(r: dict, cat: Catalogo) -> list[str]:
    """Las que salieron en la foto, de la que más brilla a la que menos. Cada una brilla lo que la tercera estrella de su
    dibujo; si no se reconocieron tres (o las dos, si no tiene más), no se da por vista."""
    brillo = {}
    for ab in (c["abreviatura"] for c in r["constelaciones"]):
        dibujo = {int(cat.hip[k]) for k in cat.figura(ab)}
        vistas = sorted(e["magnitud"] for e in r["estrellas"] if e["hip"] in dibujo)[:recomendacion.ESTRELLAS_FIGURA]
        if vistas and len(vistas) == min(recomendacion.ESTRELLAS_FIGURA, len(dibujo)):
            brillo[ab] = vistas[-1]
    return sorted(brillo, key=lambda ab: brillo[ab])


def _como_estaba(r: dict, cielo: dict | None) -> list[str]:
    """De la Luna: dónde estaba y cómo cambiaba, si se sabe cuándo y dónde se tomó la foto. Del Sol, el aviso de siempre."""
    if r["sol"]:
        return ["Nunca lo mires directo: daña los ojos."]
    if cielo is None:
        return []
    luna, frases = cielo["luna"], []
    if "alt" in luna:
        frases.append(f"Estaba {astronomia.donde(luna['direccion'], luna['alt'])}.")
    if luna["fase_lunar"] == "luna llena":
        return [*frases, "Estaba llena."]
    crece = "creciente" in luna["fase_lunar"]
    return [*frases, f"Iba {'creciendo' if crece else 'menguando'}: cada noche se veía más {'llena' if crece else 'delgada'}."]


def _sin_estrellas(r: dict) -> list[str]:
    """Por qué no se reconoció nada."""
    if r["motivo"]:
        return [SIN_BUSCAR[r["motivo"]][0]]
    total = _paso(r, 3)["total"]
    if total >= HACEN_FALTA:
        cuantos = f"Se ven {total} puntos de luz, pero no coinciden con las estrellas que conozco."
    else:
        vi = "No encontré puntos de luz" if total == 0 else "Solo se ve un punto de luz" if total == 1 else \
            f"Se ven {total} puntos de luz"
        cuantos = f"{vi} y me hacen falta unos {HACEN_FALTA}."
    return ["No pude reconocer las estrellas.", cuantos]


def _lo_que_si_se(r: dict, cielo: dict | None, cat: Catalogo) -> list[str]:
    """Lo que el sistema sabe aunque no haya reconocido nada: qué había en el cielo a esa hora. Sin la fecha y el lugar no lo
    puede calcular."""
    if r["centro"]:
        return [f"Según la brújula, apuntabas hacia {cat.constelacion_con_articulo(r['centro']['constelacion'])}."]
    if cielo is None or cielo["lugar"] is None:
        return []
    if cielo["sol"]["alt"] >= cuerpos.SOL_ARRIBA:
        return [f"A esa hora el Sol estaba {astronomia.donde(cielo['sol']['direccion'], cielo['sol']['alt'])}."]
    if cielo["luna"]["sobre_horizonte"]:
        return [f"A esa hora la Luna estaba {astronomia.donde(cielo['luna']['direccion'], cielo['luna']['alt'])}."]
    momento, lugar = datetime.fromisoformat(cielo["momento"]), cielo["lugar"]
    arriba = recomendacion.candidatos(cat, cielo, recomendacion.local_a_cielo(momento, lugar["lat"], lugar["lon"]))
    c = max(arriba, key=lambda c: (recomendacion.puntuar(c, luz=1.0)["puntaje"], -c.magnitud))
    return [f"A esa hora {c.nombre} estaba {astronomia.donde(astronomia.direccion(c.az), c.alt)}."]


def _paso(r: dict, n: int) -> dict:
    return next((p["datos"] for p in r["pasos"] if p["n"] == n), {})


def _consejo(r: dict, cielo: dict | None) -> dict | None:
    """Para la próxima foto. Va uno solo, y solo si algo que se midió lo justifica (`medido` dice qué fue)."""
    if r["motivo"]:
        return dict(texto=SIN_BUSCAR[r["motivo"]][1], medido=r["mensaje"])
    cielo_de_la_foto, puntos = _paso(r, 2)["fraccion"], _paso(r, 3)
    alargadas = puntos["rechazadas"]["alargadas"]
    indice = (r["calidad"] or {}).get("indice")
    luna = cielo["luna"] if cielo else {}
    if not r["reconocida"] and alargadas >= HACEN_FALTA and alargadas >= MOVIDA * (alargadas + puntos["total"]):
        return dict(texto="La foto parece movida: apoya el celular en algo firme.", medido=f"{alargadas} manchas alargadas")
    if cielo_de_la_foto < POCO_CIELO:
        return dict(texto="Apunta más arriba, para que salga más cielo.", medido=f"{cielo_de_la_foto:.0%} de la foto es cielo")
    if not r["reconocida"] and puntos["total"] < HACEN_FALTA:
        return dict(texto="Usa el modo noche y aléjate de los focos.", medido=f"{puntos['total']} puntos de luz")
    if indice is not None and luna.get("sobre_horizonte") and luna["iluminacion"] >= LUNA_BRILLANTE:
        return dict(texto="La luz de la Luna tapa estrellas: prueba otra noche, cuando no esté.",
                    medido=f"Luna {luna['iluminacion']:.0%} iluminada")
    if indice is not None and indice <= recomendacion.CIUDAD[2]:
        return dict(texto="Aléjate de los focos y verás más estrellas.", medido=f"índice de cielo oscuro {indice}")
    return None


def explicar(r: dict, cat: Catalogo, fichas: dict[str, dict]) -> dict:
    """Qué se ve en la foto. `r` es la respuesta de los pasos 1 a 5: aquí no se mide nada nuevo."""
    luz = r["sol"] or r["luna"] or {}                       # qué es la luz grande de la foto, si hay una
    porque = _frase(luz.get("porque", "")) or None
    no_cuadra = luz.get("respuesta") == cuerpos.NO_CUADRA
    cielo = None if no_cuadra else r["cuerpos"]             # con datos equivocados no se sabe dónde iba nada
    es_astro = luz.get("respuesta") in (cuerpos.ES, cuerpos.CASI, cuerpos.PARECE)
    figuras, principal, que_ves, lo_que_si_se, oscuridad = _constelaciones(r, cat), None, [], [], None
    if es_astro:
        principal = "sun" if r["sol"] else "moon"
        que_ves = [luz["titulo"], *_como_estaba(r, cielo)]
    if r["reconocida"]:
        nombres = [cat.constelacion_con_articulo(ab) for ab in figuras]
        if es_astro or not figuras:
            de = _lista([cat.de_la_constelacion(c["abreviatura"]) for c in r["constelaciones"][:2]])
            que_ves += _tambien(nombres[:2]) if figuras else [f"Reconocí estrellas {de}."]
        else:
            principal = figuras[0]
            que_ves = [f"Estás viendo {_a(nombres[0])}.", que_es(principal, cat, fichas), *_tambien(nombres[1:3])]
        planetas = [a["nombre"] for a in r["astros"] if a["visto"] and a["clave"] not in ("moon", "sun")]
        que_ves += _tambien(planetas, ", que es un planeta" if len(planetas) == 1 else ", que son planetas")
        if r["calidad"] and r["calidad"]["aplica"]:
            oscuridad = f"{LUZ_DEL_CIELO[r['calidad']['categoria']]} reconocí {len(r['estrellas'])} estrellas."
    elif not es_astro:
        que_ves = _sin_estrellas(r) + ([luz["titulo"]] if luz.get("respuesta") == cuerpos.NO_ES else [])
        lo_que_si_se = _lo_que_si_se(r, cielo, cat)
    # Un consejo a la vez: una foto de la Luna o del Sol ya salió bien, y si la fecha no cuadra lo primero es revisarla.
    sobra = no_cuadra if r["reconocida"] else es_astro
    consejo = None if sobra else _consejo(r, cielo)
    consejos = [consejo] if consejo else [] if r["reconocida"] or es_astro else \
        [dict(texto=x, medido="no se reconoció nada") for x in TRES_CONSEJOS]
    pregunta = luz.get("pregunta")
    if not pregunta and r["reconocida"]:
        sabe_cuando, sabe_donde = r["metadatos"]["fecha"], r["metadatos"]["lat"] is not None
        pregunta = "¿Cuándo la tomaste? Así agrego los planetas." if not sabe_cuando else \
            None if sabe_donde else "¿Dónde la tomaste? Así agrego el horizonte."
    return dict(que_ves=que_ves, oscuridad=oscuridad, aviso=f"{luz['titulo']} {porque}" if no_cuadra else None,
                lo_que_si_se=lo_que_si_se, como_lo_supe=porque if es_astro else None, pregunta=pregunta,
                consejos=consejos, ficha=fichas.get(principal))


# ---------------------------------------------------------------- qué se recomienda


def _hora(momento: datetime) -> str:
    """«las 9», «las 9:20», «la 1:10 de la madrugada»."""
    h = momento.hour % 12 or 12
    return (f"{'la' if h == 1 else 'las'} {h}{f':{momento.minute:02d}' if momento.minute else ''}"
            f"{' de la madrugada' if momento.hour < 12 else ''}")


def esta_noche(cat: Catalogo, ahora: datetime, lat: float | None = None, lon: float | None = None, lugar: str | None = None,
               fichas: dict[str, dict] | None = None, hechos: recomendacion.Hechos | None = None) -> dict:
    """Las recomendaciones, ya con palabras. Si no se sabe el lugar, se usa la Ciudad de México y se dice."""
    fichas, supuesto = fichas or {}, lat is None or lon is None
    if supuesto:
        cdmx = metadatos.lugar("cdmx")
        lat, lon, lugar = cdmx["lat"], cdmx["lon"], cdmx["nombre"]
    noche = recomendacion.recomendar(cat, ahora.astimezone(metadatos.zona_del_lugar(lat, lon)), lat, lon, hechos)
    for x in noche["lista"]:
        x.update(frase=f"Busca {_a(x['nombre'])}.", donde=f"{_frase(x['donde'])}.", que_es=que_es(x["clave"], cat, fichas),
                 ficha=fichas.get(x["clave"]))
    cuando = "Ahora mismo" if noche["es_ahora"] else f"Esta noche, a {_hora(datetime.fromisoformat(noche['momento']))}"
    nota = f"Supuse que miras desde {lugar}." if supuesto else None if noche["oscurece"] else \
        "En ese lugar no oscurece esta noche."
    return dict(noche, cuando=cuando, lugar=lugar, lugar_supuesto=supuesto, nota=nota)


def resumen(noche: dict) -> str:
    """Lo que hizo el sistema experto, para «Cómo lo hizo»."""
    probó = f"Probé {len(recomendacion.REGLAS)} reglas con {noche['probados']} cosas que se ven esta noche."
    if not noche["lista"]:
        return f"{probó} Ninguna llegó a {recomendacion.CONVIENE} de 1, así que no recomiendo nada."
    x = noche["lista"][0]
    return f"{probó} Ganó {x['nombre']}, con {x['puntaje']:.2f} de 1. La regla que más pesó: «si {recomendacion.REGLAS[x['regla'] - 1][0]}»."
