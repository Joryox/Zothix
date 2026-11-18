"""«Pregúntale a SothiX»: agente conversacional explicable, sin modelo de lenguaje.

1. Normaliza la pregunta. 2. Clasifica la intención con Bayes ingenuo multinomial (suavizado de Laplace).
3. Reglas de producción ajustan la decisión y extraen entidades (objeto, observatorio, concepto).
4. Consulta la base y los modelos y responde citando cada fuente. 5. Si no está seguro, dice «no lo sé».
Cada paso queda en la traza, que se guarda junto con la respuesta.
"""
from __future__ import annotations

import json
import math
import re
import unicodedata
from collections import Counter
from functools import lru_cache
from pathlib import Path

import yaml

RUTA = Path(__file__).with_name("intenciones.yaml")
UMBRAL = 0.45
VACIAS = {"el", "la", "los", "las", "de", "del", "un", "una", "y", "o", "a", "en", "me", "mi", "lo", "le", "se", "es", "al", "por", "con", "para"}
OID = re.compile(r"\bztf\d{2}[a-z]{7}\b")
OBSERVATORIOS = {"cananea": 2, "guillermo haro": 2, "sonora": 2, "san pedro": 1, "pedro martir": 1, "spm": 1, "baja california": 1, "ensenada": 1}


def normalizar(t: str) -> str:
    t = unicodedata.normalize("NFD", t.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9ñ ]+", " ", t).strip()


def fichas(t: str) -> list[str]:
    return [w for w in normalizar(t).split() if w not in VACIAS]


class Bayes:
    """Bayes ingenuo multinomial: P(c | palabras) ∝ P(c) · Π P(palabra | c), con suavizado de Laplace."""
    def __init__(self, datos: dict[str, list[str]]):
        self.clases = list(datos)
        self.cuentas = {c: Counter(w for f in fs for w in fichas(f)) for c, fs in datos.items()}
        self.total = {c: sum(v.values()) for c, v in self.cuentas.items()}
        self.vocab = set().union(*self.cuentas.values())
        n = sum(len(fs) for fs in datos.values())
        self.previa = {c: len(fs) / n for c, fs in datos.items()}

    def probabilidades(self, texto: str) -> dict[str, float]:
        ws = [w for w in fichas(texto) if w in self.vocab]
        V = len(self.vocab)
        logp = {c: math.log(self.previa[c]) + sum(math.log((self.cuentas[c][w] + 1) / (self.total[c] + V)) for w in ws)
                for c in self.clases}
        m = max(logp.values())
        ex = {c: math.exp(v - m) for c, v in logp.items()}
        z = sum(ex.values())
        return {c: v / z for c, v in sorted(ex.items(), key=lambda kv: -kv[1])} if ws else {c: 1 / len(self.clases) for c in self.clases}


@lru_cache
def conocimiento() -> dict:
    return yaml.safe_load(RUTA.read_text(encoding="utf-8"))["intenciones"]


@lru_cache
def modelo() -> Bayes:
    return Bayes({k: v["entrenamiento"] for k, v in conocimiento().items()})


def palabras_clave(texto: str) -> str:
    """Línea base: gana la intención con más palabras clave presentes."""
    ws = set(fichas(texto))
    return max(conocimiento(), key=lambda k: len(ws & set(conocimiento()[k]["palabras_clave"])))


def evaluar() -> dict:
    """Exactitud en las frases de PRUEBA (nunca usadas para entrenar) del bayesiano y de la línea base."""
    casos = [(f, k) for k, v in conocimiento().items() for f in v["prueba"]]
    nb = sum(next(iter(modelo().probabilidades(f))) == k for f, k in casos)
    base = sum(palabras_clave(f) == k for f, k in casos)
    errores = [dict(frase=f, esperada=k, obtenida=next(iter(modelo().probabilidades(f)))) for f, k in casos
               if next(iter(modelo().probabilidades(f))) != k]
    return dict(casos=len(casos), exactitud_bayes=nb / len(casos), exactitud_palabras_clave=base / len(casos),
                intenciones=len(conocimiento()), errores=errores)


def interpretar(pregunta: str, ultimo_oid: str | None = None) -> dict:
    """Intención, confianza, entidades y traza (sin consultar todavía la base)."""
    n = normalizar(pregunta)
    traza = [f"Normalización: «{n}» → palabras: {fichas(pregunta)}"]
    p = modelo().probabilidades(pregunta)
    top = list(p.items())[:3]
    traza.append("Bayes ingenuo: " + ", ".join(f"{k} {v:.2f}" for k, v in top))
    intencion, conf = top[0]
    oid = (m.group(0).upper() if (m := OID.search(n)) else None)
    obs = next((v for k, v in OBSERVATORIOS.items() if k in n), None)
    if oid:
        traza.append(f"Regla R-objeto: se mencionó {oid}.")
        if intencion not in ("por_que_raro", "explicar"):
            intencion, conf = "por_que_raro", max(conf, 0.6)
            traza.append("Regla R-objeto: una pregunta con un objeto se responde explicando ese objeto.")
    elif intencion == "por_que_raro" and ultimo_oid:
        oid = ultimo_oid
        traza.append(f"Regla R-contexto: «este objeto» se refiere al último mencionado ({oid}).")
    if obs and intencion != "plan_noche" and any(w in n.split() for w in ("noche", "hoy", "observar", "miro", "observo", "veo")):
        traza.append("Regla R-observatorio: se nombró un observatorio y la noche → plan de observación.")
        intencion, conf = "plan_noche", max(conf, 0.6)
    if conf < UMBRAL:
        traza.append(f"Confianza {conf:.2f} menor al umbral {UMBRAL}: el agente prefiere decir «no lo sé».")
    return dict(normalizada=n, intencion=intencion if conf >= UMBRAL else "no_lo_se", confianza=conf,
                candidatas=top, oid=oid, observatorio=obs, traza=traza)


def a_json(o) -> str:
    return json.dumps(o, ensure_ascii=False, default=str)
