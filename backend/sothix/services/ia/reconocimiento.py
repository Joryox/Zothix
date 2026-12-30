"""Paso 4 · Reconocer las estrellas: qué estrella es cada punto de la foto y hacia dónde apuntaba la cámara.

Es el problema que resuelve el «rastreador estelar» de un satélite para saber hacia dónde mira, y la idea del
servicio astrometry.net, en una versión sencilla de explicar:

1. Triángulos. Tres estrellas forman un triángulo. Aunque se gire o se mueva la cámara, el triángulo en el cielo no
   cambia. De cada uno se guardan tres números: dos dicen su forma (lado corto entre largo y lado mediano entre largo)
   y uno su tamaño. Con las estrellas del catálogo se arman unos 175 000 triángulos y se guardan en un árbol KD, una
   estructura que encuentra «los parecidos» sin revisarlos uno por uno.
2. Hipótesis. Con 12 estrellas de la foto se forman todos sus triángulos. La forma debe coincidir casi exacta; el
   tamaño puede variar un poco, porque el campo del lente se está suponiendo (de 22 a 110°, o el que dicen los datos de
   la foto). Cada triángulo de la foto que se parece a uno del catálogo propone una orientación de la cámara: la
   rotación que lleva un triángulo sobre el otro (algoritmo de Kabsch, que usa la descomposición SVD de una matriz de
   3×3). Se cuenta cuántas estrellas de la foto caen cerca de una del catálogo y pasan las mejores.
3. Intentos. Primero con las 12 estrellas más brillantes de toda la foto. Si no alcanza (un foco o una nube brillante
   pueden colarse entre ellas), con las más brillantes de cada parte de la foto, y después zona por zona.
4. Ajuste fino. Con todas las estrellas que coinciden se corrigen la orientación, la distancia focal, la distorsión y
   el centro del lente por mínimos cuadrados, primero con un radio amplio y al final con uno de 3 píxeles.
5. Decisión con Bayes. Se recorren las estrellas de la foto de la más brillante a la más débil. Una estrella brillante
   de la foto debe caer sobre una estrella brillante del catálogo. Si la orientación fuera falsa, eso pasaría solo por
   casualidad (probabilidad p0, pequeña); si es verdadera, con probabilidad p1. Cada coincidencia multiplica las
   posibilidades a favor por p1/p0 y cada falta por (1 − p1)/(1 − p0). Se acepta solo si la orientación llega a ser mil
   millones de veces más probable que la casualidad (un millón si la brújula del celular ya apuntaba ahí): como se
   prueban cientos de miles de orientaciones por foto, un umbral menor dejaría pasar alguna por suerte. Si no se
   llega, se dice «no pude reconocer»: nunca se inventa una respuesta.
"""
from __future__ import annotations

import math
import time
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import combinations

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from sothix.services.ia.camara import Camara, angulo_entre
from sothix.services.ia.catalogo import Catalogo, desde_csv

# --- índice de triángulos del catálogo
MAG_INDICE = 5.0            # estrellas que forman los triángulos del índice (1 627 hasta magnitud 5)
ESCALAS = (12.0, 25.0, 50.0)  # por cada estrella y cada radio (grados): sus vecinas más brillantes…
VECINOS_BRILLANTES = 8
VECINOS_CERCANOS = 6        # …y sus 6 más cercanas forman triángulos con ella
LADO_MIN, LADO_MAX = 1.5, 50.0  # grados: triángulos ni diminutos ni más grandes que una foto
FORMA_MIN = 0.12            # el lado más corto mide al menos el 12 % del más largo (los «planos» no sirven)
# --- hipótesis
N_TRIANGULO = 12            # estrellas de la foto que forman triángulos en cada intento
N_CONTEO = 30               # estrellas de la foto con las que se cuenta qué tan buena parece cada hipótesis
SEPARACION = 0.02           # …separadas al menos el 2 % del lado largo de la foto (dos pegadas no aportan)
TOL_FORMA, TOL_FORMA_ABS = 0.010, 0.08  # cuánto puede diferir la forma: 1 % + 0.08° entre el lado más largo
TOL_TAMANO = 0.028          # cuánto puede diferir el tamaño: 2.8 % (la mitad del paso entre dos campos supuestos)
CAMPO_MIN, CAMPO_MAX, PASO_CAMPO = 22.0, 110.0, 1.055  # grados del lado largo que se suponen, de 5.5 en 5.5 %
RADIO_CONTEO = 0.5          # grados: radio del conteo rápido de cada hipótesis
CELDAS = 256                # el mapa del conteo rápido parte cada eje en 256 (celdas de unos 0.45°)
MEJORES = 8                 # hipótesis de cada intento que pasan al ajuste fino
# --- ajuste y decisión
ETAPAS = ((20.0, 30), (12.0, 60), (8.0, 100), (6.0, 200), (4.0, 200), (3.0, 200))  # (radio en px, estrellas)
ETAPAS_SIN_EVIDENCIA = 3    # si después de tres etapas la evidencia sigue en cero, la hipótesis se abandona
PULIDO, PASADAS = (10, 6, 4, 3), 4  # radios de cada pasada del último ajuste (con la respuesta ya aceptada)
RADIO_FINAL = 3.0           # píxeles: a esta distancia o menos, una estrella de la foto «coincide»
N_EVIDENCIA = 200           # estrellas de la foto que cuentan para la decisión
RANGO = (20, 4)             # la estrella número i de la foto se compara con las 20 + 4·i más brillantes del catálogo
MIN_ESTRELLAS = 5
P1 = 0.5                    # probabilidad de que una estrella de la foto coincida si la orientación es buena
UMBRAL_CIEGAS = math.log(1e9)  # «mil millones de veces más probable que la casualidad»
UMBRAL_PISTA = math.log(1e6)   # con la brújula ya apuntando ahí basta un millón
DISTANCIA_PISTA = 40.0      # grados: lo más lejos que puede estar la orientación de lo que dijo la brújula
# --- lo que se enseña de la búsqueda
DESCARTADOS, OTRO_LADO = 3, 10.0  # hasta tres lugares donde el triángulo no encajó, a más de 10° de la respuesta


@dataclass(frozen=True, eq=False)
class Indice:
    tri: np.ndarray       # (T, 3) índices del catálogo de cada triángulo, en orden canónico
    lados: np.ndarray     # (T, 3) sus lados en grados, de menor a mayor
    paridad: np.ndarray   # (T,) +1 o −1: si el triángulo se recorre en un sentido o en el otro
    arbol: cKDTree        # árbol KD sobre los tres rasgos (forma, forma, tamaño)


@dataclass(frozen=True)
class Triangulo:
    """Una hipótesis: tres puntos de la foto y las tres estrellas del catálogo que forman un triángulo parecido."""
    puntos: np.ndarray               # (3, 2) píxeles
    estrellas: tuple[int, int, int]  # índices del catálogo, en el mismo orden que los puntos
    coinciden: int                   # si la cámara apuntara ahí, cuántos de los puntos del conteo caerían en una estrella


@dataclass
class Solucion:
    exito: bool
    motivo: str
    modo: str                                   # «a ciegas» o «con brújula»
    R: np.ndarray | None = None                 # orientación (cámara → cielo)
    camara: Camara | None = None                # cámara ajustada (distancia focal, distorsión y centro)
    pares: list[tuple[int, int]] = field(default_factory=list)  # (punto de la foto, estrella del catálogo)
    log_posibilidades: float = 0.0              # ln de «cuántas veces más probable que la casualidad»
    error_px: float | None = None               # error medio (cuadrático) entre lo visto y lo calculado
    hipotesis: int = 0                          # cuántas orientaciones se pusieron a prueba
    segundos: float = 0.0
    intento: str | None = None                  # con qué estrellas se logró
    triangulo: Triangulo | None = None          # el triángulo que propuso la respuesta
    descartados: list[Triangulo] = field(default_factory=list)  # otros lugares del cielo que se probaron y no encajaron

    @property
    def veces_mas_probable(self) -> float:
        return math.exp(min(self.log_posibilidades, 700.0))


# ---------------------------------------------------------------- triángulos


def _canonico(V: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Ordena los vértices de cada triángulo (T, 3, 3) por la longitud del lado opuesto, de menor a mayor, para
    que dos triángulos iguales queden con sus vértices en el mismo orden. Devuelve ese orden, los lados ordenados
    (grados) y la paridad (el signo del producto triple, que distingue un triángulo de su imagen en el espejo)."""
    a = np.einsum("ti,ti->t", V[:, 1], V[:, 2])
    b = np.einsum("ti,ti->t", V[:, 0], V[:, 2])
    c = np.einsum("ti,ti->t", V[:, 0], V[:, 1])
    opuestos = np.degrees(np.arccos(np.clip(np.stack([a, b, c], axis=1), -1, 1)))
    orden = np.argsort(opuestos, axis=1)
    lados = np.take_along_axis(opuestos, orden, axis=1)
    W = np.take_along_axis(V, orden[:, :, None], axis=1)
    paridad = np.sign(np.einsum("ti,ti->t", W[:, 0], np.cross(W[:, 1], W[:, 2])))
    return orden, lados, paridad


def _buena_forma(lados: np.ndarray) -> np.ndarray:
    return ((lados[:, 0] >= LADO_MIN) & (lados[:, 2] <= LADO_MAX) & (lados[:, 0] >= FORMA_MIN * lados[:, 2]) &
            (lados[:, 0] + lados[:, 1] - lados[:, 2] >= 0.05 * lados[:, 2]))


def _rasgos(lados: np.ndarray) -> np.ndarray:
    """Los tres números de cada triángulo: corto/largo, mediano/largo y el logaritmo del tamaño. El tamaño se escala
    para que una diferencia de TOL_TAMANO pese lo mismo que una de TOL_FORMA: así se busca con un solo radio."""
    return np.stack([lados[:, 0] / lados[:, 2], lados[:, 1] / lados[:, 2],
                     np.log(lados[:, 2]) * (TOL_FORMA / TOL_TAMANO)], axis=1)


@lru_cache(maxsize=4)
def indice(cat: Catalogo) -> Indice:
    """El índice de triángulos del catálogo (se arma una vez, en menos de un segundo)."""
    ids = cat.hasta_magnitud(MAG_INDICE)
    v = cat.vec[ids]
    ang = np.degrees(np.arccos(np.clip(v @ v.T, -1, 1)))
    trios = []
    for i in range(len(ids)):
        cerca = np.flatnonzero((ang[i] >= LADO_MIN) & (ang[i] <= LADO_MAX))
        if len(cerca) < 2:
            continue
        # El catálogo está ordenado por brillo: las primeras de cada lista son las más brillantes. Se toman las más
        # brillantes a varias distancias para que también haya triángulos donde las estrellas vecinas son débiles.
        grupos = [cerca[ang[i, cerca] <= r][:VECINOS_BRILLANTES] for r in ESCALAS]
        vecinas = np.unique(np.concatenate(grupos + [cerca[np.argsort(ang[i, cerca])][:VECINOS_CERCANOS]]))
        j, k = np.triu_indices(len(vecinas), 1)
        j, k = vecinas[j], vecinas[k]
        ok = (ang[j, k] >= LADO_MIN) & (ang[j, k] <= LADO_MAX)
        trios.append(np.sort(np.stack([np.full(ok.sum(), i), j[ok], k[ok]], axis=1), axis=1))
    T = np.unique(np.vstack(trios), axis=0)
    orden, lados, paridad = _canonico(v[T])
    T = np.take_along_axis(T, orden, axis=1)
    ok = _buena_forma(lados)
    return Indice(tri=ids[T[ok]], lados=lados[ok], paridad=paridad[ok], arbol=cKDTree(_rasgos(lados[ok])))


@lru_cache(maxsize=4)
def _mapa(cat: Catalogo) -> np.ndarray:
    """Mapa del conteo rápido. El espacio de direcciones se parte en 256 × 256 × 256 celdas y se marcan las que tienen
    una estrella del catálogo a menos de RADIO_CONTEO. Saber si una dirección cae cerca de una estrella es entonces
    leer una casilla, en lugar de medir distancias: así se comprueban cientos de miles de orientaciones por segundo."""
    paso = 2 / CELDAS
    radio = 2 * math.sin(math.radians(RADIO_CONTEO) / 2)
    v = cat.vec[cat.hasta_magnitud(MAG_INDICE)]
    n = int(math.ceil(radio / paso)) + 1
    vecinas = np.stack(np.meshgrid(*[np.arange(-n, n + 1)] * 3, indexing="ij"), axis=-1).reshape(-1, 3)
    celdas = (np.floor((v + 1) / paso).astype(int)[:, None] + vecinas[None]).reshape(-1, 3)
    distancia = np.linalg.norm((celdas + 0.5) * paso - 1 - np.repeat(v, len(vecinas), axis=0), axis=1)
    celdas = celdas[(distancia <= radio) & np.all((celdas >= 0) & (celdas < CELDAS), axis=1)]
    mapa = np.zeros((CELDAS,) * 3, dtype=bool)
    mapa[celdas[:, 0], celdas[:, 1], celdas[:, 2]] = True
    return mapa.ravel()


# ---------------------------------------------------------------- hipótesis


def _kabsch(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    """Para cada par de tríos de vectores (A[p], B[p]) da la rotación R con B ≈ R·A (algoritmo de Kabsch):
    H = Σ a·bᵀ, H = U·S·Vᵀ (SVD) y R = V·diag(1, 1, ±1)·Uᵀ (el ±1 evita reflejos)."""
    H = np.einsum("pki,pkj->pij", A, B)
    U, _, Vt = np.linalg.svd(H)
    V = np.transpose(Vt, (0, 2, 1))
    d = np.sign(np.linalg.det(V @ np.transpose(U, (0, 2, 1))))
    D = np.tile(np.eye(3), (len(H), 1, 1))
    D[:, 2, 2] = d
    return V @ D @ np.transpose(U, (0, 2, 1))


def _rayos(q: np.ndarray) -> np.ndarray:
    """Coordenadas normalizadas de la imagen (x/f, y/f) → direcciones unitarias. Acepta (…, 2)."""
    d = np.concatenate([q, np.ones(q.shape[:-1] + (1,))], axis=-1)
    return d / np.linalg.norm(d, axis=-1, keepdims=True)


def _hipotesis(q: np.ndarray, ind: Indice, cat: Catalogo) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Orientaciones propuestas por los triángulos de la foto que se parecen a triángulos del catálogo.

    `q` son las coordenadas normalizadas de las estrellas con el campo supuesto. Como ese campo es solo una
    suposición, cada pareja de triángulos dice además cuánto hay que corregirlo: la escala s = (lados del catálogo) /
    (lados de la foto). Con la escala corregida se calcula la rotación. Devuelve las rotaciones, sus escalas y, de cada
    pareja, los tres puntos de la foto y las tres estrellas del catálogo."""
    vacio = np.empty((0, 3, 3)), np.empty(0), np.empty((0, 3), dtype=int), np.empty((0, 3), dtype=int)
    if len(q) < 3:
        return vacio
    rayos = _rayos(q)
    trios = np.array(list(combinations(range(len(rayos)), 3)))
    orden, lados, paridad = _canonico(rayos[trios])
    trios = np.take_along_axis(trios, orden, axis=1)
    ok = _buena_forma(lados)
    trios, lados, paridad = trios[ok], lados[ok], paridad[ok]
    if not len(trios):
        return vacio
    vecinos = ind.arbol.query_ball_point(_rasgos(lados), r=TOL_FORMA + TOL_FORMA_ABS / lados[:, 2], p=np.inf)
    img = np.repeat(np.arange(len(vecinos)), [len(v) for v in vecinos])
    if not len(img):
        return vacio
    catt = np.concatenate([np.asarray(v, dtype=int) for v in vecinos])
    misma = paridad[img] == ind.paridad[catt]   # un triángulo y su reflejo en el espejo no son el mismo
    img, catt = img[misma], catt[misma]
    if not len(img):
        return vacio
    escala = ind.lados[catt].sum(axis=1) / lados[img].sum(axis=1)
    A = _rayos(q[trios[img]] * escala[:, None, None])
    return _kabsch(A, cat.vec[ind.tri[catt]]), escala, trios[img], ind.tri[catt]


def _contar(Rs: np.ndarray, q: np.ndarray, escala: np.ndarray, mapa: np.ndarray, lote: int = 20_000) -> np.ndarray:
    """Para cada orientación (con su escala), cuántos de los puntos `q` caen cerca de una estrella del catálogo. Se
    calcula por lotes para no llenar la memoria."""
    q = q.astype(np.float32)
    cuenta = np.empty(len(Rs), dtype=int)
    for a in range(0, len(Rs), lote):
        R, s = Rs[a:a + lote].astype(np.float32), escala[a:a + lote].astype(np.float32)[:, None]
        x, y = q[None, :, 0] * s, q[None, :, 1] * s
        z = 1 / np.sqrt(x * x + y * y + 1)
        x, y = x * z, y * z
        casilla = 0
        for i in range(3):   # cada componente de la dirección en el cielo dice en qué celda de ese eje cae
            c = R[:, i, 0, None] * x + R[:, i, 1, None] * y + R[:, i, 2, None] * z
            casilla = casilla * CELDAS + np.minimum(((c + 1) * (CELDAS / 2)).astype(np.int32), CELDAS - 1)
        cuenta[a:a + lote] = mapa[casilla].sum(axis=1)
    return cuenta


def campos_a_probar(campo: float | None) -> list[float]:
    """Campos del lado largo (grados) a suponer: alrededor del que dice la foto o, si no se sabe, de 22° (un celular
    con zoom de 3×) a 110° (un gran angular), empezando por los típicos de un celular (unos 70°)."""
    if campo:
        return [campo * PASO_CAMPO ** i for i in (0, -1, 1, -2, 2)]
    pasos = int(math.log(CAMPO_MAX / CAMPO_MIN) / math.log(PASO_CAMPO))
    return sorted((CAMPO_MIN * PASO_CAMPO ** i for i in range(pasos + 1)), key=lambda c: abs(math.log(c / 70)))


# ---------------------------------------------------------------- con qué estrellas se intenta


def _separadas(xy: np.ndarray, n: int, distancia: float) -> np.ndarray:
    """Las primeras `n` estrellas que están separadas entre sí al menos `distancia` píxeles."""
    elegidas: list[int] = []
    for i in range(len(xy)):
        if all(math.hypot(*(xy[i] - xy[j])) >= distancia for j in elegidas):
            elegidas.append(i)
            if len(elegidas) == n:
                break
    return xy[elegidas]


def _repartidas(xy: np.ndarray, columnas: int = 4, filas: int = 3) -> np.ndarray:
    """Las estrellas en rondas: la más brillante de cada parte de la foto (4 × 3 partes), luego la segunda de cada
    parte, y así. Una zona llena de luces no puede acaparar los primeros lugares."""
    a, b = np.percentile(xy, 1, axis=0), np.percentile(xy, 99, axis=0)
    lado = np.maximum(b - a, 1.0)
    if lado[1] > lado[0]:
        columnas, filas = filas, columnas
    celda = np.clip(((xy - a) / lado * [columnas, filas]).astype(int), 0, [columnas - 1, filas - 1])
    parte = celda[:, 0] * filas + celda[:, 1]
    cuenta: dict[int, int] = {}
    ronda = np.empty(len(xy), dtype=int)
    for i, p in enumerate(parte):
        ronda[i] = cuenta.get(p, 0)
        cuenta[p] = ronda[i] + 1
    return xy[np.lexsort((np.arange(len(xy)), ronda))]


def intentos(xy: np.ndarray, por_zonas: bool = True) -> Iterator[tuple[str, np.ndarray]]:
    """Con qué estrellas se arman los triángulos, en orden: las más brillantes de toda la foto; las más brillantes de
    cada parte; y las de cinco zonas que se enciman (el centro y las cuatro esquinas, cada una del 60 % del lado)."""
    yield "las más brillantes de la foto", xy
    yield "las más brillantes de cada parte de la foto", _repartidas(xy)
    if not por_zonas:
        return
    a, b = np.percentile(xy, 2, axis=0), np.percentile(xy, 98, axis=0)
    zonas = {"la zona del centro": (0.2, 0.2), "la zona de arriba a la izquierda": (0, 0), "la zona de arriba a la derecha": (0.4, 0),
             "la zona de abajo a la izquierda": (0, 0.4), "la zona de abajo a la derecha": (0.4, 0.4)}
    for nombre, esquina in zonas.items():
        desde = a + (b - a) * np.array(esquina)
        yield "las de " + nombre, xy[np.all((xy >= desde) & (xy <= desde + 0.6 * (b - a)), axis=1)]


# ---------------------------------------------------------------- ajuste fino y decisión


def _coincidencias(R: np.ndarray, camara: Camara, xy: np.ndarray, cat: Catalogo, radio: float) -> tuple[np.ndarray, np.ndarray]:
    """Qué punto de la foto cae sobre qué estrella del catálogo. `xy` va de la más brillante a la más débil y la número
    i solo puede ser una de las 20 + 4·i estrellas más brillantes que caben en la foto. Dos se emparejan si cada una es
    la más cercana de la otra y están a menos de `radio` píxeles. Devuelve, para cada punto, el índice de su estrella
    (−1 si ninguna) y con cuántas del catálogo se comparó."""
    predichas, delante = camara.pixeles(cat.vec @ R)
    ids = np.flatnonzero(delante & camara.dentro(predichas))   # el catálogo ya está ordenado por brillo
    estrella = np.full(len(xy), -1)
    if not len(ids) or not len(xy):
        return estrella, np.zeros(len(xy), dtype=int)
    d = np.hypot(xy[:, None, 0] - predichas[None, ids, 0], xy[:, None, 1] - predichas[None, ids, 1])
    comparadas = np.minimum(RANGO[0] + RANGO[1] * np.arange(len(xy)), len(ids))
    d[np.arange(len(ids))[None, :] >= comparadas[:, None]] = np.inf
    i, j = np.arange(len(xy)), d.argmin(axis=1)
    ok = (d[i, j] <= radio) & (d.argmin(axis=0)[j] == i)
    estrella[ok] = ids[j[ok]]
    return estrella, comparadas


def _evidencia(estrella: np.ndarray, comparadas: np.ndarray, camara: Camara, parametros: int) -> float:
    """Logaritmo de «cuántas veces más probable es esta orientación que la casualidad» (teorema de Bayes).

    p0 = N·π·r²/A es la probabilidad de que un punto cualquiera caiga por casualidad a menos de r píxeles de alguna de
    las N estrellas con las que se compara (A es el área de la foto). Cada coincidencia suma ln(p1/p0) y cada falta
    ln((1 − p1)/(1 − p0)). Las primeras coincidencias no cuentan, porque con ellas se ajustó la cámara: cada estrella
    fija dos parámetros (su x y su y). Se suma de la más brillante a la más débil y se toma el punto más alto: una foto
    puede tener muchos puntos débiles que no están en el catálogo sin que eso reste a lo que ya se comprobó."""
    if not len(estrella):
        return 0.0
    p0 = np.clip(comparadas * math.pi * RADIO_FINAL ** 2 / (camara.ancho * camara.alto), 1e-9, 0.5)
    coincide = estrella >= 0
    pasos = np.where(coincide, np.log(P1 / p0), np.log((1 - P1) / (1 - p0)))
    pasos[np.flatnonzero(coincide)[:max(3, math.ceil(parametros / 2))]] = 0.0
    return float(max(0.0, np.cumsum(pasos).max()))


def _ajustar(R: np.ndarray, camara: Camara, xy: np.ndarray, vec: np.ndarray, parametros: int,
             radio: float) -> tuple[np.ndarray, Camara]:
    """Mínimos cuadrados: corrige la orientación (3 ángulos) y la distancia focal; con 5 parámetros, además la distorsión
    del lente, y con 7, su centro, para que las estrellas del catálogo, dibujadas con la cámara, caigan donde se
    detectaron en la foto. La distorsión y el movimiento del centro se mantienen pequeños a menos que las estrellas digan
    lo contrario."""
    lado = max(camara.ancho, camara.alto)

    def camara_con(p):
        return camara.con(f=camara.f * math.exp(p[3]), k1=p[4] if parametros >= 5 else None,
                          dx=p[5] * lado if parametros >= 7 else None, dy=p[6] * lado if parametros >= 7 else None)

    def residuos(p):
        predichas, _ = camara_con(p).pixeles(vec @ (R @ Rotation.from_rotvec(p[:3]).as_matrix()))
        suaves = [p[4] / 0.08] if parametros >= 5 else []
        suaves += [p[5] / 0.08, p[6] / 0.08] if parametros >= 7 else []
        return np.concatenate([(predichas - xy).ravel() / max(1.0, radio / 4), suaves])

    p0 = np.array([0, 0, 0, 0, camara.k1, camara.dx / lado, camara.dy / lado])[:parametros]
    p = least_squares(residuos, p0, loss="soft_l1", max_nfev=60).x
    return R @ Rotation.from_rotvec(p[:3]).as_matrix(), camara_con(p)


def _parametros(n: int) -> int:
    """Cuántos números se ajustan según las estrellas que hay: con pocas, solo la orientación y la distancia focal."""
    return 4 if n < 9 else 5 if n < 12 else 7


def _afinar(R: np.ndarray, camara: Camara, xy: np.ndarray, cat: Catalogo, primeras: np.ndarray) -> dict:
    """De una orientación aproximada a la final: empareja, ajusta y vuelve a emparejar con radios cada vez más chicos y
    más estrellas. Se queda con la etapa que da más evidencia y abandona pronto lo que no junta ninguna. `primeras` son
    las estrellas del intento, con las que se empieza."""
    xy = xy[:N_EVIDENCIA]
    mejor = dict(log_pos=0.0, R=R, camara=camara, estrella=np.full(len(xy), -1))
    for etapa, (radio, cuantas) in enumerate(ETAPAS):
        puntos = primeras if etapa == 0 else xy[:cuantas]
        estrella, _ = _coincidencias(R, camara, puntos, cat, radio)
        k = np.flatnonzero(estrella >= 0)
        if len(k) < 4:
            break
        parametros = 4 if etapa == 0 else _parametros(len(k))
        R, camara = _ajustar(R, camara, puntos[k], cat.vec[estrella[k]], parametros, radio)
        estrella, comparadas = _coincidencias(R, camara, xy, cat, RADIO_FINAL)
        log_pos = _evidencia(estrella, comparadas, camara, parametros)
        if log_pos > mejor["log_pos"]:
            mejor = dict(log_pos=log_pos, R=R, camara=camara, estrella=estrella)
        if etapa + 1 >= ETAPAS_SIN_EVIDENCIA and mejor["log_pos"] == 0:
            break
    return mejor


def _pulir(r: dict, xy: np.ndarray, cat: Catalogo) -> dict:
    """La evidencia ya decidió que la respuesta es correcta. Ahora se ajusta la cámara con todas las estrellas, para que
    el dibujo quede encima de ellas. En cada pasada se vuelve a abrir el radio, para recuperar las que quedaron lejos
    (por ejemplo, en una esquina de una foto recortada), y se va cerrando. Se repite mientras aparezcan estrellas nuevas;
    una pasada que las pierde no se usa."""
    xy = xy[:N_EVIDENCIA]
    R, camara, estrella = r["R"], r["camara"], r["estrella"]
    for _ in range(PASADAS):
        R2, camara2 = R, camara
        for radio in PULIDO:
            cercana, _ = _coincidencias(R2, camara2, xy, cat, radio)
            k = np.flatnonzero(cercana >= 0)
            R2, camara2 = _ajustar(R2, camara2, xy[k], cat.vec[cercana[k]], _parametros(len(k)), radio)
        nueva, _ = _coincidencias(R2, camara2, xy, cat, RADIO_FINAL)
        ganadas = np.count_nonzero(nueva >= 0) - np.count_nonzero(estrella >= 0)
        if ganadas >= 0:
            R, camara, estrella = R2, camara2, nueva
        if ganadas <= 0:
            break
    k = np.flatnonzero(estrella >= 0)
    predichas, _ = camara.pixeles(cat.vec[estrella[k]] @ R)
    return dict(r, R=R, camara=camara, pares=[(int(i), int(estrella[i])) for i in k],
                error=float(np.sqrt(np.mean(np.sum((predichas - xy[k]) ** 2, axis=1)))))


def _parecidas(R1: np.ndarray, R2: np.ndarray, grados: float = 3.0) -> bool:
    """Si una orientación se puede llevar a la otra girando menos de `grados`."""
    return float(np.trace(R1.T @ R2)) > 1 + 2 * math.cos(math.radians(grados))


def _no_encajaron(candidatas: list[tuple], R: np.ndarray) -> list[Triangulo]:
    """De las hipótesis que perdieron, las mejores que apuntaban a otra parte del cielo. No deciden nada: sirven para
    enseñar que el triángulo se probó en varios lugares."""
    vistas, otros = [R], []
    for _, _, otra, triangulo in candidatas:
        if len(otros) == DESCARTADOS:
            break
        if not any(_parecidas(otra, v, OTRO_LADO) for v in vistas):
            vistas.append(otra)
            otros.append(triangulo)
    return otros


def reconocer(xy, flujo, ancho: int, alto: int, cat: Catalogo | None = None, campo: float | None = None,
              pista: np.ndarray | None = None) -> Solucion:
    """Reconoce las estrellas de la foto. `xy` y `flujo` son los puntos del detector (paso 3); `campo`, el ángulo del
    lado largo si la foto lo dice; `pista`, la orientación que dieron los sensores del celular (o None)."""
    inicio = time.perf_counter()
    cat = cat or desde_csv()
    modo = "con brújula" if pista is not None else "a ciegas"
    xy = np.asarray(xy, dtype=float).reshape(-1, 2)
    orden = np.argsort(-np.asarray(flujo, dtype=float), kind="stable")
    xy = xy[orden]
    if len(xy) < MIN_ESTRELLAS:
        return Solucion(False, f"Se ven {len(xy)} puntos de luz y hacen falta al menos {MIN_ESTRELLAS}.", modo,
                        segundos=time.perf_counter() - inicio)
    ind, mapa = indice(cat), _mapa(cat)
    umbral = UMBRAL_PISTA if pista is not None else UMBRAL_CIEGAS
    hipotesis, mejor, logrado, ganador, probadas = 0, None, None, None, set()
    # Con brújula bastan los dos primeros intentos: si fallan, se busca a ciegas (analisis.py), y ahí se hacen todos.
    for nombre, estrellas in intentos(xy, por_zonas=pista is None):
        primeras = _separadas(estrellas, N_CONTEO, SEPARACION * max(ancho, alto))
        clave = primeras[:N_TRIANGULO].tobytes()
        if len(primeras) < MIN_ESTRELLAS or clave in probadas:   # zona casi vacía o las mismas estrellas de antes
            continue
        probadas.add(clave)
        candidatas = []
        for c in campos_a_probar(campo):
            cam = Camara.con_campo(ancho, alto, c)
            q = (primeras - np.array(cam.centro)) / cam.f
            Rs, escala, puntos, trios = _hipotesis(q[:N_TRIANGULO], ind, cat)
            if pista is not None and len(Rs):
                cerca = Rs[:, :, 2] @ pista[:, 2] >= math.cos(math.radians(DISTANCIA_PISTA))
                Rs, escala, puntos, trios = Rs[cerca], escala[cerca], puntos[cerca], trios[cerca]
            hipotesis += len(Rs)
            if len(Rs):
                cuenta = _contar(Rs, q, escala, mapa)
                candidatas += [(int(cuenta[t]), cam.f / escala[t], Rs[t],
                                Triangulo(primeras[puntos[t]], tuple(int(j) for j in trios[t]), int(cuenta[t])))
                               for t in np.argsort(-cuenta, kind="stable")[:5]]
        candidatas.sort(key=lambda x: -x[0])
        revisadas: list[np.ndarray] = []
        for _, f, R, triangulo in candidatas:
            if len(revisadas) == MEJORES:
                break
            if any(_parecidas(R, otra) for otra in revisadas):
                continue
            revisadas.append(R)
            r = _afinar(R, Camara(ancho, alto, f), xy, cat, primeras)
            if mejor is None or r["log_pos"] > mejor["log_pos"]:
                mejor, logrado, ganador = r, nombre, triangulo
            if mejor["log_pos"] >= umbral + 10:
                break
        if mejor is not None and mejor["log_pos"] >= umbral:
            break
    segundos = round(time.perf_counter() - inicio, 3)
    if mejor is None:
        return Solucion(False, "Ningún triángulo de la foto se parece a uno del catálogo.", modo, hipotesis=hipotesis,
                        segundos=segundos)
    if pista is not None and angulo_entre(mejor["R"], pista) > DISTANCIA_PISTA:
        umbral = UMBRAL_CIEGAS
    if mejor["log_pos"] < umbral:
        return Solucion(False, "Los puntos de luz no alcanzan para estar seguro: puede ser casualidad.", modo,
                        log_posibilidades=round(mejor["log_pos"], 2), hipotesis=hipotesis, segundos=segundos)
    mejor = _pulir(mejor, xy, cat)
    pares = [(int(orden[i]), j) for i, j in mejor["pares"]]
    return Solucion(True, f"{len(pares)} estrellas coinciden con el catálogo.", modo, R=mejor["R"], camara=mejor["camara"],
                    pares=pares, log_posibilidades=round(mejor["log_pos"], 2), error_px=round(mejor["error"], 2),
                    hipotesis=hipotesis, segundos=segundos, intento=logrado, triangulo=ganador,
                    descartados=_no_encajaron(candidatas, mejor["R"]))
