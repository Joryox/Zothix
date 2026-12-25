"""Paso 4 · Reconocer las estrellas: qué estrella es cada punto de la foto y hacia dónde apuntaba la cámara.

Es el problema que resuelve el «rastreador estelar» de un satélite para saber hacia dónde mira, y la idea del
servicio astrometry.net, en una versión sencilla de explicar:

1. Triángulos. Tres estrellas forman un triángulo. Aunque se gire o se mueva la cámara, el triángulo en el cielo
   no cambia: sus tres lados (los ángulos entre las estrellas, en grados) son siempre los mismos. Del catálogo se
   guardan unos 100 000 triángulos en un árbol KD (KD-tree), una estructura que encuentra «los parecidos» sin
   revisarlos uno por uno.
2. Hipótesis. Con las 12 estrellas más brillantes de la foto se forman sus triángulos. Para medir sus lados en
   grados hay que suponer el campo del lente (de 30 a 110°, o el que dicen los datos de la foto). Cada triángulo
   de la foto que se parece a uno del catálogo propone una orientación de la cámara: la rotación que lleva un
   triángulo sobre el otro (algoritmo de Kabsch, que usa la descomposición SVD de una matriz de 3×3).
3. Decisión con Bayes. Con cada orientación propuesta se mira si las demás estrellas de la foto caen sobre
   estrellas del catálogo. Si la orientación fuera falsa, una estrella caería cerca de una del catálogo solo por
   casualidad (probabilidad p0, pequeña); si es verdadera, con probabilidad p1. Cada coincidencia multiplica las
   posibilidades a favor por p1/p0 y cada falta por (1 − p1)/(1 − p0). Se acepta solo si la orientación es al
   menos mil millones de veces más probable que la casualidad (un millón si la brújula del celular ya apuntaba
   ahí). Si no se llega, se dice «no pude reconocer»: nunca se inventa una respuesta.
4. Ajuste fino. Con todas las estrellas que coinciden se corrigen la orientación, la distancia focal y la
   distorsión del lente por mínimos cuadrados, para que lo que se dibuje caiga en el píxel correcto.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field
from functools import lru_cache
from itertools import combinations

import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from sothix.services.ia.camara import Camara, angulo_entre
from sothix.services.ia.catalogo import Catalogo, desde_csv

MAG_INDICE = 5.0            # estrellas que forman los triángulos del índice (1 627 hasta magnitud 5)
MAG_VERIFICAR = 5.0         # estrellas contra las que se comprueba una orientación
ESCALAS = (12.0, 25.0, 50.0)  # por cada estrella y cada radio (grados): sus vecinas más brillantes…
VECINOS_BRILLANTES = 8
VECINOS_CERCANOS = 6        # …y sus 6 más cercanas forman triángulos con ella
RADIO_CONTEO = 0.5          # grados: radio del conteo rápido de cada hipótesis
LADO_MIN, LADO_MAX = 1.5, 50.0  # grados: triángulos ni diminutos ni más grandes que una foto
FORMA_MIN = 0.12            # el lado más corto mide al menos el 12 % del más largo (los «planos» no sirven)
N_TRIANGULO = 12            # estrellas de la foto que forman triángulos
N_VERIFICAR = 30            # estrellas de la foto que se usan para comprobar
TOL_REL, TOL_ABS = 0.035, 0.12  # cuánto puede diferir un lado: 3.5 % + 0.12°
MIN_ESTRELLAS = 5
P1 = 0.5                    # probabilidad de que una estrella de la foto esté en el catálogo si la orientación es buena
UMBRAL_CIEGAS = math.log(1e9)  # «mil millones de veces más probable que la casualidad»
UMBRAL_PISTA = math.log(1e6)   # con la brújula ya apuntando ahí basta un millón
DISTANCIA_PISTA = 40.0      # grados: lo más lejos que puede estar la orientación de lo que dijo la brújula


@dataclass(frozen=True, eq=False)
class Indice:
    tri: np.ndarray       # (T, 3) índices del catálogo de cada triángulo, en orden canónico
    lados: np.ndarray     # (T, 3) sus lados en grados, de menor a mayor
    paridad: np.ndarray   # (T,) +1 o −1: si el triángulo se recorre en un sentido o en el otro
    arbol: cKDTree        # árbol KD sobre los lados


@dataclass
class Solucion:
    exito: bool
    motivo: str
    modo: str                                   # «a ciegas» o «con brújula»
    R: np.ndarray | None = None                 # orientación (cámara → cielo)
    camara: Camara | None = None                # cámara ajustada (distancia focal y distorsión)
    pares: list[tuple[int, int]] = field(default_factory=list)  # (punto de la foto, estrella del catálogo)
    log_posibilidades: float = 0.0              # ln de «cuántas veces más probable que la casualidad»
    error_px: float | None = None               # error medio entre lo detectado y lo predicho
    hipotesis: int = 0                          # cuántas orientaciones se pusieron a prueba
    segundos: float = 0.0

    @property
    def veces_mas_probable(self) -> float:
        return math.exp(min(self.log_posibilidades, 700.0))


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
    return Indice(tri=ids[T[ok]], lados=lados[ok], paridad=paridad[ok], arbol=cKDTree(lados[ok]))


@lru_cache(maxsize=4)
def _verificacion(cat: Catalogo) -> tuple[cKDTree, np.ndarray]:
    ids = cat.hasta_magnitud(MAG_VERIFICAR)
    return cKDTree(cat.vec[ids]), ids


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


def _hipotesis(q: np.ndarray, ind: Indice, cat: Catalogo) -> tuple[np.ndarray, np.ndarray]:
    """Orientaciones propuestas por los triángulos de la foto que se parecen a triángulos del catálogo.

    `q` son las coordenadas normalizadas de las estrellas más brillantes con el campo supuesto. Como ese campo es
    solo una suposición, cada pareja de triángulos dice además cuánto hay que corregirlo: la escala s = (lados del
    catálogo) / (lados de la foto). Con la escala corregida se calcula la rotación. Devuelve las rotaciones y sus
    escalas."""
    rayos = _rayos(q)
    trios = np.array(list(combinations(range(len(rayos)), 3)))
    orden, lados, paridad = _canonico(rayos[trios])
    trios = np.take_along_axis(trios, orden, axis=1)
    ok = _buena_forma(lados)
    trios, lados, paridad = trios[ok], lados[ok], paridad[ok]
    vacio = np.empty((0, 3, 3)), np.empty(0)
    if not len(trios):
        return vacio
    tol = TOL_REL * lados[:, 2] + TOL_ABS
    vecinos = ind.arbol.query_ball_point(lados, r=tol, p=np.inf)
    img = np.concatenate([np.full(len(v), t) for t, v in enumerate(vecinos)]).astype(int)
    if not len(img):
        return vacio
    catt = np.concatenate([np.asarray(v, dtype=int) for v in vecinos])
    misma = paridad[img] == ind.paridad[catt]
    img, catt = img[misma], catt[misma]
    escala = ind.lados[catt].sum(axis=1) / lados[img].sum(axis=1)
    A = _rayos(q[trios[img]] * escala[:, None, None])
    return _kabsch(A, cat.vec[ind.tri[catt]]), escala


def _contar(Rs: np.ndarray, q: np.ndarray, escala: np.ndarray, arbol: cKDTree) -> np.ndarray:
    """Para cada orientación (con su escala), cuántos de los puntos `q` caen cerca de una estrella del catálogo."""
    rayos = _rayos(q[None] * escala[:, None, None])
    cielo = np.einsum("hij,hnj->hni", Rs, rayos).reshape(-1, 3)
    d, _ = arbol.query(cielo, distance_upper_bound=_cuerda(RADIO_CONTEO))
    return np.isfinite(d).reshape(len(Rs), len(q)).sum(axis=1)


def _cuerda(grados: float) -> float:
    """Distancia en línea recta entre dos vectores unitarios separados por ese ángulo (la que usa el árbol KD)."""
    return 2 * math.sin(math.radians(grados) / 2)


def _parejas(R: np.ndarray, camara: Camara, xy: np.ndarray, arbol: cKDTree, ids: np.ndarray,
             radio_deg: float) -> list[tuple[int, int, float]]:
    """Qué punto de la foto cae sobre qué estrella del catálogo (la más cercana, a menos de `radio_deg`). Si dos
    puntos caen sobre la misma estrella, se queda el más cercano."""
    cielo = camara.rayos(xy) @ R.T
    d, j = arbol.query(cielo, distance_upper_bound=_cuerda(radio_deg))
    mejor: dict[int, tuple[int, float]] = {}
    for p, (dist, k) in enumerate(zip(d, j, strict=True)):
        if np.isfinite(dist) and (k not in mejor or dist < mejor[k][1]):
            mejor[int(k)] = (p, float(dist))
    return [(p, int(ids[k]), dist) for k, (p, dist) in mejor.items()]


def _ajustar(R: np.ndarray, camara: Camara, xy: np.ndarray, vec: np.ndarray, con_k1: bool) -> tuple[np.ndarray, Camara]:
    """Mínimos cuadrados: corrige un poco la orientación (3 ángulos), la distancia focal y la distorsión para que
    las estrellas del catálogo, dibujadas con la cámara, caigan donde se detectaron en la foto."""
    f0 = camara.f

    def residuos(p):
        Rp = R @ Rotation.from_rotvec(p[:3]).as_matrix()
        cam = camara.con(f=f0 * math.exp(p[3]), k1=p[4] if con_k1 else 0.0)
        pred, _ = cam.pixeles(vec @ Rp)
        r = (pred - xy).ravel()
        return np.concatenate([r, [p[4] / 0.05]]) if con_k1 else r  # la distorsión de un celular es pequeña

    p0 = np.array([0, 0, 0, 0, camara.k1 if con_k1 else 0.0])
    s = least_squares(residuos, p0, loss="soft_l1", f_scale=1.5, max_nfev=200)
    p = s.x
    return R @ Rotation.from_rotvec(p[:3]).as_matrix(), camara.con(f=f0 * math.exp(p[3]), k1=p[4] if con_k1 else 0.0)


def _afinar(R: np.ndarray, camara: Camara, xy: np.ndarray, cat: Catalogo) -> dict:
    """De una orientación aproximada a la final: empareja, ajusta y vuelve a emparejar con radios cada vez más
    chicos. Al final mide la evidencia con Bayes."""
    arbol, ids = _verificacion(cat)
    for radio in (1.2, 0.6, 0.3):
        pares = _parejas(R, camara, xy, arbol, ids, radio)
        if len(pares) < 4:
            break
        R, camara = _ajustar(R, camara, xy[[p for p, _, _ in pares]], cat.vec[[k for _, k, _ in pares]],
                             con_k1=len(pares) >= 10)
    radio_final = max(0.12, math.degrees(3.0 / camara.f))   # unos 3 píxeles
    pares = _parejas(R, camara, xy, arbol, ids, radio_final)
    n = len(xy)
    k = max(0, len(pares) - 3)                 # las 3 del triángulo inicial no cuentan como prueba
    p0 = min(0.5, len(ids) * math.radians(radio_final) ** 2 / 4)  # casualidad: densidad del catálogo × área
    log_pos = k * math.log(P1 / p0) + (n - 3 - k) * math.log((1 - P1) / (1 - p0))
    error = None
    if pares:
        pred, _ = camara.pixeles(cat.vec[[k for _, k, _ in pares]] @ R)
        error = float(np.sqrt(np.mean(np.sum((pred - xy[[p for p, _, _ in pares]]) ** 2, axis=1))))
    return dict(R=R, camara=camara, pares=[(p, k) for p, k, _ in sorted(pares)], log_pos=log_pos, error=error)


def campos_a_probar(campo: float | None) -> list[float]:
    """Campos del lado largo (grados) a suponer: alrededor del que dice la foto o, si no se sabe, de 30 a 110°
    empezando por los típicos de un celular (unos 70°)."""
    if campo:
        return [campo * s for s in (1.0, 0.96, 1.04, 0.92, 1.08)]
    lista = [30 * 1.045 ** i for i in range(int(math.log(110 / 30) / math.log(1.045)) + 1)]
    return sorted(lista, key=lambda c: abs(math.log(c / 70)))


def reconocer(xy, flujo, ancho: int, alto: int, cat: Catalogo | None = None, campo: float | None = None,
              pista: np.ndarray | None = None) -> Solucion:
    """Reconoce las estrellas de la foto. `xy` y `flujo` son los puntos del detector (paso 3); `campo`, el ángulo del
    lado largo si la foto lo dice; `pista`, la orientación que dieron los sensores del celular (o None)."""
    inicio = time.perf_counter()
    cat = cat or desde_csv()
    modo = "con brújula" if pista is not None else "a ciegas"
    xy = np.asarray(xy, dtype=float).reshape(-1, 2)
    orden = np.argsort(-np.asarray(flujo, dtype=float))
    xy = xy[orden][:N_VERIFICAR]
    if len(xy) < MIN_ESTRELLAS:
        return Solucion(False, f"Se ven {len(xy)} estrellas y hacen falta al menos {MIN_ESTRELLAS}.", modo,
                        segundos=time.perf_counter() - inicio)
    ind = indice(cat)
    arbol, _ = _verificacion(cat)
    umbral = UMBRAL_PISTA if pista is not None else UMBRAL_CIEGAS
    candidatos, hipotesis, mejor = [], 0, None
    for c in campos_a_probar(campo):
        cam = Camara.con_campo(ancho, alto, c)
        q = (xy - np.array(cam.centro)) / cam.f
        Rs, escala = _hipotesis(q[:N_TRIANGULO], ind, cat)
        if pista is not None and len(Rs):
            cerca = np.degrees(np.arccos(np.clip(Rs[:, :, 2] @ pista[:, 2], -1, 1))) <= DISTANCIA_PISTA
            Rs, escala = Rs[cerca], escala[cerca]
        if not len(Rs):
            continue
        hipotesis += len(Rs)
        # Conteo rápido en dos etapas: con cada orientación (y su escala), cuántos puntos de la foto caen a menos de
        # 0.5° de alguna estrella del catálogo. Primero solo con las 12 más brillantes; las orientaciones que no
        # explican ni una estrella además de las 3 de su triángulo se descartan antes de contar con todas.
        cuenta12 = _contar(Rs, q[:N_TRIANGULO], escala, arbol)
        vivas = np.flatnonzero(cuenta12 >= 4)
        if not len(vivas):
            continue
        Rs, escala = Rs[vivas], escala[vivas]
        cuenta = _contar(Rs, q, escala, arbol)
        for t in np.argsort(-cuenta)[:3]:
            candidatos.append((int(cuenta[t]), cam.f / escala[t], Rs[t]))
        # Si una orientación ya explica muchas estrellas, se afina enseguida y, si convence, se termina.
        t = int(np.argmax(cuenta))
        if cuenta[t] >= max(6, 0.5 * len(xy)):
            r = _afinar(Rs[t], cam.con(f=cam.f / escala[t]), xy, cat)
            if mejor is None or r["log_pos"] > mejor["log_pos"]:
                mejor = r
            if mejor["log_pos"] >= umbral + 10:
                break
    if mejor is None or mejor["log_pos"] < umbral:
        for _, f, R in sorted(candidatos, key=lambda x: -x[0])[:12]:
            r = _afinar(R, Camara(ancho, alto, f), xy, cat)
            if mejor is None or r["log_pos"] > mejor["log_pos"]:
                mejor = r
            if mejor["log_pos"] >= umbral + 10:
                break
    segundos = time.perf_counter() - inicio
    if mejor is None:
        return Solucion(False, "Ningún triángulo de la foto se parece a uno del catálogo.", modo, hipotesis=hipotesis,
                        segundos=segundos)
    if pista is not None and angulo_entre(mejor["R"], pista) > DISTANCIA_PISTA:
        umbral = UMBRAL_CIEGAS
    exito = mejor["log_pos"] >= umbral
    motivo = (f"{len(mejor['pares'])} estrellas coinciden con el catálogo." if exito else
              "Las estrellas no alcanzan para estar seguro: puede ser casualidad.")
    return Solucion(exito, motivo, modo, R=mejor["R"] if exito else None, camara=mejor["camara"] if exito else None,
                    pares=mejor["pares"] if exito else [], log_posibilidades=round(mejor["log_pos"], 2),
                    error_px=round(mejor["error"], 2) if exito and mejor["error"] is not None else None,
                    hipotesis=hipotesis, segundos=round(segundos, 3))
