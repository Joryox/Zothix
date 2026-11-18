"""Vocabulario único (vocabulario.yaml): clases en español, nombres claros y frases para los números."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

RUTA = Path(__file__).with_name("vocabulario.yaml")


@lru_cache
def vocab() -> dict:
    return yaml.safe_load(RUTA.read_text(encoding="utf-8"))


def clase(nombre: str | None) -> dict:
    if not nombre:
        return {"codigo": None, "es": "Sin clasificar", "que_es": ""}
    c = vocab()["clases"].get(nombre)
    return {"codigo": nombre, "es": c["es"] if c else nombre, "que_es": c["que_es"] if c else ""}


def clasificador(nombre: str) -> str:
    v = vocab()["clasificadores_broker"]
    base = next((t for k, t in v["base"].items() if nombre.startswith(k)), nombre)
    resto = nombre
    for k in v["base"]:
        if nombre.startswith(k):
            resto = nombre[len(k):]
            break
    for suf, txt in v["sufijos"].items():
        if suf in resto:
            base += txt
    return base


def modelo(nombre: str) -> dict:
    m = vocab()["modelos"].get(nombre, {"nombre": nombre, "materia": "VCML", "rol": "", "que_hace": ""})
    return dict(m, codigo=nombre, materia_nombre=vocab()["materias"][m["materia"]]["nombre"])


def _escala(valor: float, tabla) -> str:
    for umbral, frase in tabla:
        if valor >= umbral:
            return frase
    return tabla[-1][1]


def frase_p_real(p: float) -> str:
    return _escala(p, vocab()["escalas"]["p_real"])


def frase_anomalia(a: float | None) -> str:
    if a is None or a < 0:
        return vocab()["escalas"]["anomalia_sin_dato"]
    return _escala(a, vocab()["escalas"]["anomalia"])


def frase_prioridad(u: float) -> str:
    return _escala(u, vocab()["escalas"]["prioridad"])


def describir_curva(f: dict) -> list[str]:
    """Frases sobre lo que se MIDIÓ en la curva (sin interpretar más allá de los números)."""
    out = [f"Tiene {int(f['n_det'])} mediciones a lo largo de {f['span_d']:.0f} días."]
    amp = f["amplitud"]
    out.append(f"Su brillo cambia unas {amp:.2f} magnitudes: en su punto más brillante es "
               f"unas {10 ** (0.4 * amp):.1f} veces más luminoso que en el más débil.")
    per, pot = f["ls_periodo"], f["ls_potencia"]
    unidad = f"{per * 24:.1f} horas" if per < 1 else f"{per:.1f} días"
    if pot >= 0.5:
        out.append(f"Repite un patrón muy claro cada {unidad}.")
    elif pot >= 0.3:
        out.append(f"Hay indicios de un patrón que se repite cada {unidad}.")
    else:
        out.append("No se ve un patrón que se repita con claridad.")
    cambio = f["pendiente"] * f["span_d"]
    if abs(cambio) > 0.5:
        out.append("En conjunto se ha vuelto más brillante." if cambio < 0 else "En conjunto se ha vuelto más débil.")
    return out
