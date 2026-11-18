"""Agente de priorización: percibe, razona (reglas + Bayes + lógica difusa) y decide.

Agente basado en utilidad (Unidad 1.7 del temario): su utilidad es la prioridad de observación.
"""
from __future__ import annotations

import operator
from dataclasses import dataclass, field
from pathlib import Path

import yaml

RUTA = Path(__file__).with_name("base_conocimiento.yaml")
OPS = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge,
       "==": operator.eq, "in": lambda a, b: a in b}


def cargar_base() -> dict:
    return yaml.safe_load(RUTA.read_text(encoding="utf-8"))


def familia_de(clase: str | None, red: dict) -> str:
    """Sube por la red semántica «es-un» hasta la familia de una clase."""
    for fam, nodo in red.items():
        if clase in nodo.get("hijos", []) and fam != "Objeto":
            return fam
    return "Desconocida"


def trapecio(x: float, p: list[float]) -> float:
    a, b, c, d = p
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    return (x - a) / (b - a) if x < b else (d - x) / (d - c)


def posterior_bayes(p_real: float, anomalia: float | None, bayes: dict) -> float:
    """Odds posteriores = odds previas × RV(visión) × RV(anomalía)."""
    eps = 1e-6
    pi = bayes["prevalencia_entrenamiento_real"]
    rv_vis = (p_real / (1 - p_real + eps)) / (pi / (1 - pi))
    if anomalia is None:
        rv_an = 1.0
    else:
        u = bayes["umbral_anomalia"]
        k = "alto" if anomalia >= u["alto"] else "medio" if anomalia >= u["medio"] else "bajo"
        rv_an = bayes["razon_verosimilitud_anomalia"][k]
    prior = bayes["prior_interesante"]
    odds = prior / (1 - prior) * rv_vis * rv_an
    return odds / (1 + odds)


@dataclass
class Evaluacion:
    object_id: int
    oid: str
    posterior: float
    utilidad: float
    descartado: bool
    banderas: list[str] = field(default_factory=list)
    traza: list[str] = field(default_factory=list)
    difusa: dict = field(default_factory=dict)


def evaluar(hechos: dict, base: dict) -> Evaluacion:
    """hechos: object_id, oid, p_real, anomalia|None, clase|None, mag, dias_desde_ultima, n_det."""
    h = dict(hechos)
    h["familia"] = familia_de(h.get("clase"), base["red_semantica"])
    post = posterior_bayes(h["p_real"], h.get("anomalia"), base["bayes"])
    ev = Evaluacion(h["object_id"], h["oid"], post, 0.0, False)
    ev.traza.append(f"Bayes: P(candidato interesante | evidencia) = {post:.3f}")
    dif = base["difusa"]
    mu = dict(brillo=trapecio(h.get("mag") or 99, dif["brillo_mag"]),
              reciente=trapecio(h["dias_desde_ultima"], dif["reciente_dias"]),
              evidencia=trapecio(h["n_det"], dif["evidencia_detecciones"]))
    ev.difusa = mu
    base_util = sum(dif["pesos"][k] * mu[k] for k in mu)
    ev.traza.append("Difusa: " + ", ".join(f"{k}={v:.2f}" for k, v in mu.items()))
    bono, disparadas = 0.0, set()
    # Encadenamiento hacia adelante hasta que ninguna regla nueva se dispare.
    reglas = sorted(base["reglas"], key=lambda r: -r["prioridad"])
    cambio = True
    while cambio and not ev.descartado:
        cambio = False
        for r in reglas:
            if r["nombre"] in disparadas:
                continue
            if all(OPS[c["op"]](h.get(c["campo"]), c["valor"]) for c in r["si"]
                   if h.get(c["campo"]) is not None):
                if any(h.get(c["campo"]) is None for c in r["si"]):
                    continue
                disparadas.add(r["nombre"])
                e = r["entonces"]
                ev.traza.append(f"{r['nombre']}: {e['motivo']}")
                if e.get("descartar"):
                    ev.descartado = True
                    break
                if "bandera" in e:
                    h[f"bandera_{e['bandera']}"] = True
                    ev.banderas.append(e["bandera"])
                bono += e.get("bono", 0.0)
                cambio = True
    fam_int = base["interes_familia"].get(h["familia"], 0.2)
    ev.utilidad = 0.0 if ev.descartado else max(
        0.0, post ** 0.5 * (0.5 * fam_int + 0.5) * base_util + bono)
    ev.traza.append(f"Utilidad = {ev.utilidad:.3f}")
    return ev
