"""Agente de priorización: percibe, razona (reglas + Bayes + lógica difusa) y decide.

Agente basado en utilidad (Unidad 1.7 del temario): su utilidad es la prioridad de observación.
"""
from __future__ import annotations

import operator
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from sothix.services import vocabulario as V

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
    frases: list[str] = field(default_factory=list)
    resumen: str = ""
    familia: str = ""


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
    ev.familia = h["familia"]
    _explicar(ev, h, mu, base)
    return ev


def _grado(v: float, alto: str, medio: str, bajo: str) -> str:
    return alto if v >= 0.7 else medio if v >= 0.3 else bajo


def _explicar(ev: Evaluacion, h: dict, mu: dict, base: dict) -> None:
    """Traduce el razonamiento a frases simples (la traza técnica queda aparte)."""
    p = h["p_real"]
    fr = [f"La red neuronal opina: {V.frase_p_real(p).lower()} ({p * 100:.0f} %)."]
    a = h.get("anomalia")
    rubin = h.get("survey") == 2
    fr.append(("Su rareza no se mide: el detector se entrenó con curvas de ZTF y aún no se valida con Rubin."
               if rubin else "No hay mediciones suficientes para saber si su curva de luz es rara.") if a is None
              else f"Comparada con las demás, su curva de luz es {V.frase_anomalia(a).lower()}.")
    if h.get("clase"):
        c = V.clase(h["clase"])
        fam = base["red_semantica"].get(h["familia"], {}).get("descripcion", "")
        fr.append(f"ALeRCE lo clasifica como «{c['es']}»" + (f": {fam[0].lower() + fam[1:]}" if fam else "."))
    fr.append("Para observarlo: " + ", ".join([
        _grado(mu["brillo"], "es brillante", "tiene brillo medio", "es débil"),
        _grado(mu["reciente"], "se vio hace muy poco", "se vio hace unos días", "hace tiempo que no se ve"),
        _grado(mu["evidencia"], "tiene muchas observaciones", "tiene algunas observaciones", "tiene pocas observaciones"),
    ]) + ".")
    for t in ev.traza:
        if t.startswith("R") and ":" in t:
            fr.append(t.split(":", 1)[1].strip())
    if ev.descartado:
        fr.append("Conclusión: se descarta y no entra al plan de la noche.")
        ev.resumen = "Se descarta: " + fr[-2][0].lower() + fr[-2][1:]
    else:
        fr.append(f"Conclusión: prioridad {V.frase_prioridad(ev.utilidad).lower()} ({ev.utilidad:.2f} de 1).")
        rareza = (("rareza sin medir en Rubin" if rubin else "sin mediciones suficientes para medir su rareza")
                  if a is None else f"curva {V.frase_anomalia(a).lower()}")
        ev.resumen = (f"{V.frase_p_real(p)}; {rareza}"
                      f"{' y marcado como raro' if 'raro' in ev.banderas else ''}. Prioridad {V.frase_prioridad(ev.utilidad).lower()}.")
    ev.frases = fr
