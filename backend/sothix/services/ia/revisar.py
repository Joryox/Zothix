"""Revisa lo que dice el paso 6: que no invente nada y que se lea fácil. Lo usan las pruebas y `manage.py evaluar_explicacion`.

- **Con respaldo.** Busca todos los nombres propios y todos los números de la explicación y de las recomendaciones. Cada uno
  debe estar en lo que se midió en esa foto, en lo que se calculó para esa hora y ese lugar o en el catálogo. No le pregunta
  nada a explicacion.py: arma por su cuenta la lista de lo que sí se puede decir y la compara con lo que se dijo. Los textos de
  las fichas no se buscan aquí, porque los revisa una persona.
- **Fácil de leer.** El índice INFLESZ va de 0 a 100 y mide el largo de las palabras y de las frases. Desde 65 un texto es
  «bastante fácil», como una revista para niños; el de un periódico anda en 55.
"""
from __future__ import annotations

import math
import re
from datetime import datetime

import numpy as np

from sothix.services.ia import astronomia, explicacion
from sothix.services.ia.camara import Camara, ejes_locales, local_a_cielo
from sothix.services.ia.catalogo import Catalogo

FACIL = 65
SON_DEL_SISTEMA = {"Tierra", "Apuntar", "Ajustar"}      # el planeta donde estamos y dos botones de la pantalla
MAYUSCULA = re.compile(r"[A-ZÁÉÍÓÚÑ][\wáéíóúñü]+")
NUMERO = re.compile(r"\d+(?:[.:]\d+)?")
INICIO = re.compile(r"(?:^|[.?!:;«¿¡]\s*)$")             # lo que hay antes de una palabra que empieza una frase


def de_la_foto(r: dict) -> list[str]:
    """Lo que explica de la foto."""
    e = r["explicacion"]
    return [t for t in (*e["que_ves"], e["oscuridad"], e["aviso"], *e["lo_que_si_se"], e["como_lo_supe"], e["pregunta"],
                        *(c["texto"] for c in e["consejos"])) if t]


def de_la_noche(noche: dict, cuantas: int | None = None) -> list[str]:
    """Lo que recomienda buscar: para cuándo, desde dónde, qué, hacia dónde y por qué."""
    return [t for t in (noche["nota"], noche["cuando"], *(x[k] for x in noche["lista"][:cuantas]
                                                          for k in ("frase", "donde", "porque"))) if t]


def textos(r: dict) -> list[str]:
    """Todo lo que el paso 6 le dice a la persona."""
    return [*de_la_foto(r), *de_la_noche(r["recomendacion"]), *(x["que_es"] for x in r["recomendacion"]["lista"])]


def _nombres(texto: str, conocidos: re.Pattern) -> set[str]:
    """Los nombres del cielo que conoce el catálogo y cualquier otra palabra con mayúscula que no empiece una frase."""
    encontrados = set(conocidos.findall(texto))
    resto = conocidos.sub(lambda m: "·" * len(m.group()), texto)
    return encontrados | {m.group() for m in MAYUSCULA.finditer(resto) if not INICIO.search(resto[:m.start()])}


def _mas_brillante(cat: Catalogo, abreviatura: str) -> set[str]:
    return {next((cat.nombre[k] for k in np.flatnonzero(cat.constelacion == abreviatura) if cat.nombre[k]), "")}


def _de_la_foto(r: dict, cat: Catalogo) -> set[str]:
    """Los nombres de lo que se reconoció en la foto."""
    return ({c["nombre"] for c in r["constelaciones"]} | {e["nombre"] for e in r["estrellas"]} |
            {a["nombre"] for a in r["astros"] if a["visto"]})


def _del_momento(r: dict, cat: Catalogo) -> set[str]:
    """Los nombres de lo que se calculó: el Sol, la Luna, los planetas y las constelaciones que estaban arriba a esa hora, y
    hacia dónde apuntaba la cámara según la brújula."""
    nombres = {r["centro"]["constelacion_nombre"]} if r["centro"] else set()
    cielo = r["cuerpos"]
    if r["luna"] or cielo:
        nombres |= {"Luna"}
    if cielo:
        nombres |= {"Sol", *(p["nombre"] for p in cielo["planetas"])}
    if cielo and cielo["lugar"]:
        arriba = local_a_cielo(datetime.fromisoformat(cielo["momento"]), cielo["lugar"]["lat"], cielo["lugar"]["lon"])[:, 2]
        nombres |= {c["nombre"] for ab, c in cat.constelaciones.items() if (cat.vec[cat.figura(ab)] @ arriba > 0).any()}
    return nombres


def _numeros(r: dict) -> set[str]:
    """Los números que se pueden decir de la foto: cuántas estrellas y puntos, y los grados que salen de la Luna y del Sol."""
    pasos = {p["n"]: p["datos"] for p in r["pasos"]}
    enteros = {len(r["estrellas"]), explicacion.HACEN_FALTA, pasos.get(3, {}).get("total")}
    grados = [x["separacion"] for x in (r["luna"], r["sol"]) if x and x["separacion"] is not None]
    if r["cuerpos"] and r["cuerpos"]["lugar"]:
        grados += [r["cuerpos"][x]["alt"] for x in ("luna", "sol")]
    md = r["metadatos"]
    if md["rumbo"] is not None and md["altura"] is not None:      # a qué altura estaba cada luz grande, según los sensores
        camara = Camara.con_campo(r["ancho"], r["alto"], md["campo_deg"] or 65.0)
        for luz in pasos.get(3, {}).get("luces_grandes", []):
            arriba = (ejes_locales(md["rumbo"], md["altura"], md["giro"] or 0.0) @ camara.rayos([[luz["x"], luz["y"]]])[0])[2]
            grados.append(math.degrees(math.asin(np.clip(arriba, -1, 1))))
    return {str(n) for n in enteros} | {f"{g:.1f}" for g in grados} | {f"{g:.0f}" for g in grados}


def datos(r: dict, cat: Catalogo, fichas: dict[str, dict] | None = None) -> list[tuple[str, str, bool]]:
    """Cada nombre y cada número que se dijo: cuál es, en qué frase está y si tiene de dónde salir."""
    del_cielo = {c["nombre"] for c in cat.constelaciones.values()} | {n for n in cat.nombre if n} | \
        {p for _, p, _ in astronomia.PLANETAS} | {"Luna", "Sol"}
    conocidos = re.compile(r"\b(?:" + "|".join(re.escape(n) for n in sorted(del_cielo, key=len, reverse=True)) + r")\b")
    ya_revisados = {f["que_es"] for f in (fichas or {}).values()}
    e, n = r["explicacion"], r["recomendacion"]
    foto, momento = _de_la_foto(r, cat), _del_momento(r, cat)
    salieron = {x for c in r["constelaciones"] for x in _mas_brillante(cat, c["abreviatura"])}
    if r["sol"]:
        foto = foto | {"Sol"}
    encontrados = []

    def revisar(lista: list[str], nombres: set[str], numeros: set[str]) -> None:
        for t in lista:
            if t and t not in ya_revisados:
                encontrados.extend((x, t, x in nombres) for x in sorted(_nombres(t, conocidos) - SON_DEL_SISTEMA))
                encontrados.extend((x, t, x in numeros) for x in NUMERO.findall(t))

    revisar([*e["que_ves"], e["oscuridad"]], foto | salieron | (momento if r["luna"] else set()), _numeros(r))
    revisar([e["aviso"], *e["lo_que_si_se"], e["como_lo_supe"], e["pregunta"], *(c["texto"] for c in e["consejos"])],
            foto | momento, _numeros(r))
    revisar([n["nota"]], {"Ciudad", "México"} if n["lugar_supuesto"] else set(), set())
    hora = datetime.fromisoformat(n["momento"])
    revisar([n["cuando"]], set(), {str(hora.hour % 12 or 12), f"{hora.hour % 12 or 12}:{hora.minute:02d}"})
    for x in n["lista"]:
        suyo = {cat.constelaciones[x["constelacion"]]["nombre"], *_mas_brillante(cat, x["constelacion"])} \
            if x["constelacion"] else set()
        if x["tipo"] == "estrella":
            suyo |= {cat.etiqueta(int(np.flatnonzero(cat.hip == int(x["clave"]))[0]))}
        elif x["tipo"] == "luna":
            suyo |= {"Luna"}
        elif x["tipo"] == "planeta":
            suyo |= {nombre for clave, nombre, _ in astronomia.PLANETAS if clave == x["clave"]}
        entre_las_20 = x["clave"].isdigit() and int(x["clave"]) in cat.hip[:20]
        revisar([x["frase"], x["que_es"], x["donde"], x["porque"]], suyo | foto, {"20"} if entre_las_20 else set())
    return encontrados


def sin_respaldo(r: dict, cat: Catalogo, fichas: dict[str, dict] | None = None) -> list[str]:
    """Los nombres y los números que no tienen de dónde salir. Debe dar siempre una lista vacía."""
    return [f"{dato} en «{frase}»" for dato, frase, respaldado in datos(r, cat, fichas) if not respaldado]


# ---------------------------------------------------------------- qué tan fácil se lee


def silabas(palabra: str) -> int:
    """Cuántas sílabas tiene una palabra en español. Cada vocal fuerte (a, e, o, o una con acento) hace una sílaba; la i y la u
    se juntan con la vocal de al lado. En «que» y «gui» la u no suena."""
    p = re.sub(r"qu|gu(?=[eiéí])", "g", palabra.lower())
    p = re.sub(r"(?<=[aeiouáéíóúü])y\b|\by\b", "i", p)
    fuertes = len(re.findall(r"[aeoáéóíú]", p))
    solas = len(re.findall(r"(?<![aeoáéóíúiuü])[iuü]+(?![aeoáéóíúiuü])", p))     # i o u sin una fuerte al lado
    return max(1, fuertes + solas)


def facilidad(texto: str) -> float:
    """El índice INFLESZ (fórmula de Szigriszt-Pazos): 206.835 − 62.3·sílabas/palabras − palabras/frases."""
    palabras = re.findall(r"[^\W_]+", texto)
    frases = [f for f in re.split(r"[.?!:;]+(?=\s|$|»)", texto) if re.search(r"\w", f)]
    if not palabras or not frases:
        return 100.0
    return round(206.835 - 62.3 * sum(map(silabas, palabras)) / len(palabras) - len(palabras) / len(frases), 1)
