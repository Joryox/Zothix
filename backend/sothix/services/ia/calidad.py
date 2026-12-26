"""Paso 5 (segunda parte) · ¿Qué tan oscuro es el cielo de la foto? Se estima con lógica difusa.

Entradas medidas en la propia foto:
1. Alcance: la estrella más débil que se alcanza a ver (su magnitud; más grande = más débil). Sale de comparar el
   brillo medido de las estrellas reconocidas con su magnitud del catálogo: m = cero − 2.5·log10(brillo). Con esa
   «regla» calibrada se calcula la magnitud de la estrella más débil detectada. Si no se reconocieron estrellas se
   usa, en su lugar, cuántas estrellas se detectaron.
2. Fondo: el brillo del fondo del cielo (0 negro, 1 blanco), medido solo donde hay cielo.

La lógica difusa evita los cortes duros («más de 20 estrellas = cielo rural»): cada medida pertenece en cierto grado
(de 0 a 1) a conjuntos con nombre, y las reglas combinan esos grados. Es una estimación, no una medición calibrada:
depende de la cámara, del tiempo de exposición, de las nubes y de la Luna.
"""
from __future__ import annotations

import math

import numpy as np

INF = math.inf
# Conjuntos difusos en forma de trapecio (a, b, c, d): sube de a a b, vale 1 de b a c y baja de c a d.
CONJ_ALCANCE = {"bajo": [-INF, -INF, 2.5, 3.5], "medio": [2.5, 3.5, 4.5, 5.5], "alto": [4.5, 5.5, INF, INF]}
CONJ_ESTRELLAS = {"bajo": [0, 0, 8, 20], "medio": [8, 20, 35, 60], "alto": [35, 60, INF, INF]}
CONJ_FONDO = {"oscuro": [0, 0, 0.08, 0.18], "medio": [0.08, 0.18, 0.30, 0.45], "claro": [0.30, 0.45, 1, 1]}
# Valor de cada conclusión en el índice de 0 (cielo de ciudad) a 1 (cielo sin luz artificial).
VALOR = {"urbano": 0.15, "suburbano": 0.40, "rural": 0.70, "muy oscuro": 0.92}
REGLAS = [  # (alcance, fondo, conclusión); None = no importa
    (None, "claro", "urbano"),
    ("bajo", "medio", "urbano"),
    ("medio", "medio", "suburbano"),
    ("alto", "medio", "rural"),
    ("bajo", "oscuro", "suburbano"),
    ("medio", "oscuro", "rural"),
    ("alto", "oscuro", "muy oscuro"),
]
MIN_CALIBRACION = 4   # estrellas reconocidas que hacen falta para calibrar la regla de magnitudes


def trapecio(x: float, p: list[float]) -> float:
    """Grado de pertenencia (0 a 1) de x al conjunto con forma de trapecio p = (a, b, c, d)."""
    a, b, c, d = p
    if x < a or x > d:
        return 0.0
    if b <= x <= c:
        return 1.0
    return (x - a) / (b - a) if x < b else (d - x) / (d - c)


def magnitud_limite(flujo_detectadas, flujo_reconocidas, magnitud_reconocidas) -> dict | None:
    """Calibra la regla m = cero − 2.5·log10(brillo) con las estrellas reconocidas (mediana, para que una estrella
    saturada o tapada por una nube no la mueva) y la aplica a las detecciones más débiles (percentil 2)."""
    f = np.asarray(flujo_reconocidas, dtype=float)
    m = np.asarray(magnitud_reconocidas, dtype=float)
    ok = f > 0
    if ok.sum() < MIN_CALIBRACION or not len(flujo_detectadas):
        return None
    ceros = m[ok] + 2.5 * np.log10(f[ok])
    cero = float(np.median(ceros))
    dispersion = float(1.4826 * np.median(np.abs(ceros - cero)))
    debil = float(np.percentile(np.asarray(flujo_detectadas, dtype=float), 2))
    return dict(magnitud=round(cero - 2.5 * math.log10(max(debil, 1e-9)), 1), cero=round(cero, 2),
                dispersion=round(dispersion, 2), estrellas_calibracion=int(ok.sum()))


def _texto(alcance: str | None, fondo: str, por_magnitud: bool) -> str:
    nombre = "el alcance (estrella más débil)" if por_magnitud else "la cantidad de estrellas"
    partes = ([f"{nombre} es {alcance}"] if alcance else []) + [f"el fondo es {fondo}"]
    return "Si " + " y ".join(partes)


def categoria(indice: float) -> str:
    return "urbano" if indice < 0.3 else "suburbano" if indice < 0.55 else "rural" if indice < 0.8 else "muy oscuro"


def evaluar(brillo_fondo: float, magnitud: float | None = None, estrellas: int = 0, fase_clave: str | None = None,
            luna: dict | None = None) -> dict:
    """Índice de cielo oscuro de 0 (ciudad) a 1 (sin luz artificial). Cada regla dispara con la fuerza de su
    condición (Y = el mínimo de los grados) y el índice es el promedio de los valores de las conclusiones pesado por
    esas fuerzas (defuzzificación por promedio ponderado, estilo Sugeno)."""
    por_magnitud = magnitud is not None
    x = magnitud if por_magnitud else float(estrellas)
    conjuntos = CONJ_ALCANCE if por_magnitud else CONJ_ESTRELLAS
    mu_a = {k: round(trapecio(x, p), 3) for k, p in conjuntos.items()}
    mu_f = {k: round(trapecio(brillo_fondo, p), 3) for k, p in CONJ_FONDO.items()}
    disparadas = []
    for a, f, concl in REGLAS:
        fuerza = min(mu_a[a] if a else 1.0, mu_f[f])
        if fuerza > 0:
            disparadas.append(dict(regla=f"{_texto(a, f, por_magnitud)} → cielo {concl}", conclusion=concl,
                                   fuerza=round(fuerza, 3)))
    suma = sum(r["fuerza"] for r in disparadas)
    indice = round(sum(r["fuerza"] * VALOR[r["conclusion"]] for r in disparadas) / suma, 3) if suma else 0.0
    notas = []
    if luna and luna.get("sobre_horizonte") and (luna.get("iluminacion") or 0) >= 0.5:
        notas.append(f"La Luna estaba arriba e iluminada al {luna['iluminacion']:.0%}: su luz aclara el cielo y oculta "
                     f"estrellas débiles, así que el cielo parece menos oscuro de lo que es.")
    entrada = dict(brillo_fondo=round(brillo_fondo, 3), magnitud_limite=magnitud, estrellas=estrellas,
                   metodo="magnitud" if por_magnitud else "conteo")
    if fase_clave == "dia":
        return dict(aplica=False, indice=None, categoria=None, entrada=entrada,
                    pertenencias=dict(alcance=mu_a, fondo=mu_f), reglas=disparadas, notas=notas,
                    mensaje="De día no aplica: la luz del Sol ilumina toda la atmósfera.")
    if fase_clave == "crepusculo":
        notas.append("En el crepúsculo todavía queda luz del Sol: el índice sale más bajo que en noche cerrada.")
    return dict(aplica=True, indice=indice, categoria=categoria(indice), entrada=entrada,
                pertenencias=dict(alcance=mu_a, fondo=mu_f), reglas=disparadas, notas=notas,
                mensaje=f"Cielo {categoria(indice)} (índice {indice:.2f} de 1).")
