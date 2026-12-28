"""Paso 3 · Encontrar las estrellas: los puntos de luz de la foto, con su posición exacta y su brillo.

Visión por computadora clásica, sin red neuronal:
1. Resaltar los puntos. Se hacen dos copias borrosas de la foto: una apenas desenfocada (filtro gaussiano de 1 píxel) y
   otra más (3 píxeles). Al restarlas, lo que cambia despacio —el resplandor de la ciudad, una nube, la Vía Láctea— sale
   casi igual en las dos y se cancela; un punto de luz no. Es la «diferencia de gaussianas», la misma idea con la que el
   algoritmo SIFT encuentra puntos de interés. Cerca de un techo, la copia más borrosa promedia solo píxeles de cielo.
2. Ruido. Se mide con la MAD (mediana de las desviaciones absolutas): σ ≈ 1.4826 · MAD. A diferencia de la
   desviación estándar, unas cuantas estrellas brillantes no la inflan.
3. Umbral. Todo píxel que sobresale más de 5σ es candidato; los vecinos se agrupan en manchas (componentes conexas).
4. Filtro. Una estrella es una mancha pequeña, redonda y con un solo pico. Se descartan las alargadas (cables, orillas de
   techos, rastros de aviones), las de varios picos (nubes iluminadas) y las que caen fuera del cielo (lo dice el paso
   2). A una mancha grande se le mira el núcleo: si es pequeño y redondo es una estrella muy brillante con su
   resplandor (Sirio, Júpiter); si no, es la Luna o un foco y se descarta.
5. Medida. El centro de cada estrella es el centro de masa de su brillo (con precisión de una fracción de píxel) y su
   brillo es la suma de lo que sobresale. Se ordenan de la más brillante a la más débil.

Las luces grandes se entregan aparte (`luces_grandes`) y no entran a los triángulos del paso 4. Hay de dos clases:
- Las de orilla nítida y redonda: la Luna con zoom o detrás de una nube delgada. Se separan de lo que las rodea con el
  umbral de Otsu y se comprueba que su orilla siga un círculo. La orilla iluminada de la Luna siempre es medio círculo,
  en cualquier fase; por eso también sirve para un creciente.
- Las quemadas: casi blancas y con resplandor, como salen la Luna y los focos en una foto normal.
Qué es cada una lo decide cuerpos.py.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull, QhullError

SIGMA_FINA, SIGMA_ANCHA = 1.0, 3.0   # píxeles: los dos desenfoques que se restan
ORILLA = 6                           # píxeles: no se aceptan puntos tan cerca de un techo o un árbol
ALARGADA = 3.0                       # largo entre ancho a partir del cual una mancha no es una estrella
# --- luces grandes (la Luna o un foco)
SUAVE_LUZ = 2.0                      # píxeles: con este desenfoque una estrella, que es un punto, ya no llega a blanca
CLARO = 0.2                          # una luz grande es al menos así de más clara que el cielo
LUZ_MINIMA = 8                       # píxeles: lo que mide la Luna en la foto de un celular, sin zoom
EN_EL_CIELO = 0.5                    # la mitad o más de lo que hay arriba de la luz debe ser cielo
# las de orilla nítida
REDONDA_MINIMA = 16                  # píxeles: en algo más chico no se distingue si es redondo
ARCO = 120                           # grados seguidos en que su orilla sigue un círculo (un creciente pierde las puntas)
MEDIA_VUELTA = 170                   # los que se piden si el círculo sale solo de una mitad de la orilla
HOLGURA = 0.05                       # qué tanto se puede apartar la orilla del círculo, en partes de su radio
SALTO = 0.15                         # en la orilla el brillo cae de golpe; en una nube o un resplandor, poco a poco
# las quemadas
CASI_BLANCA = 0.9                    # su centro es casi blanco
CORTE_LUZ = 0.6                      # su orilla: al 60 % del camino entre el cielo y el blanco
COMPACTA = 0.5                       # lado corto entre lado largo: con nubes, la Luna quemada tampoco sale redonda


@dataclass
class Deteccion:
    xy: np.ndarray            # (N, 2) centro de cada estrella, de la más brillante a la más débil
    flujo: np.ndarray         # (N,) brillo total
    pico: np.ndarray          # (N,) cuánto sobresale su píxel más alto (0–1)
    snr: np.ndarray           # (N,) cuántas veces el ruido mide el pico
    sigma: float              # ruido, después de restar los dos desenfoques
    umbral: float
    brillo_fondo: float       # mediana del brillo del cielo (0 negro, 1 blanco)
    manchas: int              # manchas que pasaron el umbral (antes del filtro)
    rechazadas: dict[str, int] = field(default_factory=dict)

    def __len__(self) -> int:
        return len(self.flujo)

    def como_lista(self, maximo: int = 300) -> list[dict]:
        return [dict(x=round(float(x), 2), y=round(float(y), 2), flujo=round(float(f), 4), snr=round(float(s), 1))
                for (x, y), f, s in zip(self.xy[:maximo], self.flujo[:maximo], self.snr[:maximo], strict=True)]


@dataclass(frozen=True)
class LuzGrande:
    """Una luz grande: la Luna, un foco o el Sol."""
    x: float
    y: float
    diametro: float   # el del círculo con la misma área (píxeles)
    brillo: float     # su parte más brillante (0–1)
    redonda: float = 1.0             # qué tanto se parece a un círculo completo (1 = círculo perfecto)
    rodeada: float = 1.0             # qué parte de lo que la rodea es cielo (0–1)
    parecido: float | None = None    # qué tanto se parece al Sol (0–1); solo se mide de día (sol.py)


def gris(rgb: np.ndarray) -> np.ndarray:
    """Luminancia (fórmula de la televisión, ITU-R BT.601): 0.299·R + 0.587·G + 0.114·B."""
    return (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.float32)


def resaltar_puntos(imagen: np.ndarray, cielo: np.ndarray) -> np.ndarray:
    """Diferencia de gaussianas: la foto poco desenfocada menos la foto más desenfocada. Fuera del cielo vale 0, y el
    promedio ancho usa solo píxeles de cielo (se divide entre cuánto cielo hay bajo el filtro) para que un techo oscuro
    no haga parecer brillante al cielo que tiene pegado."""
    cuanto = ndimage.gaussian_filter(cielo.astype(np.float32), SIGMA_ANCHA)
    ancha = ndimage.gaussian_filter(np.where(cielo, imagen, 0).astype(np.float32), SIGMA_ANCHA)
    fina = ndimage.gaussian_filter(imagen.astype(np.float32), SIGMA_FINA)
    return np.where(cielo, fina - ancha / np.maximum(cuanto, 1e-3), 0.0)


def _nucleo(mancha: np.ndarray, realce: np.ndarray, area_max: int) -> tuple[float, float] | None:
    """El centro del núcleo de una mancha grande (los píxeles que pasan de la mitad de su pico) si es uno solo, pequeño
    y redondo, como el de una estrella muy brillante; None si no lo es."""
    partes, n = ndimage.label(mancha & (realce > 0.5 * realce[mancha].max()))
    areas = ndimage.sum_labels(partes > 0, partes, np.arange(1, n + 1))
    k = int(np.argmax(areas))
    caja = ndimage.find_objects(partes)[k]
    alto, ancho = caja[0].stop - caja[0].start, caja[1].stop - caja[1].start
    unico = areas.sum() <= 1.35 * areas[k]
    redondo = max(alto, ancho) <= 1.8 * min(alto, ancho) and areas[k] >= 0.55 * alto * ancho
    return ndimage.center_of_mass(partes == k + 1) if unico and redondo and areas[k] <= 2 * area_max else None


def detectar(imagen: np.ndarray, cielo: np.ndarray | None = None, k_sigma: float = 5.0) -> Deteccion:
    """Encuentra las estrellas de una imagen en gris (0–1). `cielo` (opcional) es una máscara del mismo tamaño con
    True donde hay cielo: el fondo y el ruido se miden solo ahí, y se descarta lo que cae fuera del cielo o pegado a su
    orilla."""
    if cielo is None or not cielo.any():
        cielo = np.ones(imagen.shape, dtype=bool)
    realce = resaltar_puntos(imagen, cielo)
    zona = realce[cielo]
    mad = float(np.median(np.abs(zona - np.median(zona))))
    sigma = max(1.4826 * mad, 0.15 / 255)   # piso: una fracción de nivel de gris, para imágenes sin ruido (sintéticas)
    umbral = k_sigma * sigma
    mascara = realce > umbral
    etiquetas, n = ndimage.label(mascara)
    rechazadas = dict(grandes=0, alargadas=0, varios_picos=0, fuera_del_cielo=0)
    brillo_fondo = float(np.median(imagen[cielo]))
    if not n:
        vacio = np.empty(0)
        return Deteccion(np.empty((0, 2)), vacio, vacio, vacio, sigma, umbral, brillo_fondo, 0, rechazadas)
    interior = ndimage.binary_erosion(cielo, iterations=ORILLA)   # tampoco a la orilla de la foto
    indices = np.arange(1, n + 1)
    picos = (realce == ndimage.maximum_filter(realce, size=5)) & mascara
    areas = ndimage.sum_labels(mascara, etiquetas, indices)
    n_picos = ndimage.sum_labels(picos, etiquetas, indices)
    maximos = ndimage.maximum(realce, etiquetas, indices)
    flujos = ndimage.sum_labels(realce, etiquetas, indices)
    centros = np.array(ndimage.center_of_mass(realce, etiquetas, indices)).reshape(-1, 2)
    area_max = max(60, int(imagen.size * 1.5e-4))   # unos 120 px en una imagen de 1024 × 768
    elegidas = []
    for k, caja in enumerate(ndimage.find_objects(etiquetas)):
        alto, ancho = caja[0].stop - caja[0].start, caja[1].stop - caja[1].start
        if areas[k] > area_max or n_picos[k] > 2:
            nucleo = _nucleo(etiquetas[caja] == k + 1, realce[caja], area_max) if areas[k] <= 12 * area_max else None
            if nucleo is None or maximos[k] < 0.1:
                rechazadas["grandes" if areas[k] > area_max else "varios_picos"] += 1
                continue
            centros[k] = nucleo[0] + caja[0].start, nucleo[1] + caja[1].start
        elif areas[k] >= 6 and max(alto, ancho) > ALARGADA * min(alto, ancho):
            rechazadas["alargadas"] += 1
            continue
        fila, columna = (min(int(round(c)), lado - 1) for c, lado in zip(centros[k], imagen.shape, strict=True))
        if interior[fila, columna]:
            elegidas.append(k)
        else:
            rechazadas["fuera_del_cielo"] += 1
    elegidas = np.array(elegidas, dtype=int)
    orden = elegidas[np.argsort(-flujos[elegidas], kind="stable")] if len(elegidas) else elegidas
    xy = centros[orden][:, ::-1] if len(orden) else np.empty((0, 2))   # (fila, columna) → (x, y)
    return Deteccion(xy=xy, flujo=flujos[orden], pico=maximos[orden], snr=maximos[orden] / sigma, sigma=sigma,
                     umbral=umbral, brillo_fondo=brillo_fondo, manchas=int(n), rechazadas=rechazadas)


def _umbral_de_otsu(valores: np.ndarray) -> float:
    """El brillo que mejor separa la parte clara de la oscura (método de Otsu, 1979): prueba 128 cortes y se queda con el
    que deja los dos grupos lo más distintos entre sí."""
    cuantos, bordes = np.histogram(valores, bins=128)
    medios = (bordes[:-1] + bordes[1:]) / 2
    oscuros, suma = np.cumsum(cuantos)[:-1], np.cumsum(cuantos * medios)[:-1]
    claros, total = valores.size - oscuros, float((cuantos * medios).sum())
    valido = (oscuros > 0) & (claros > 0)
    entre = np.zeros(len(oscuros))
    entre[valido] = (total * oscuros[valido] / valores.size - suma[valido]) ** 2 / (oscuros[valido] * claros[valido])
    return float(bordes[1 + int(np.argmax(entre))])


def _circulo(mancha: np.ndarray) -> tuple[float, float, float] | None:
    """El círculo que sigue la orilla de una mancha (fila y columna de su centro, y radio), si alguno la sigue. Se ajusta
    por mínimos cuadrados a toda la orilla de afuera y a cada una de sus mitades, una cada 20°, porque una Luna que no
    está llena solo es redonda del lado iluminado. Vale el que la sigue por más grados seguidos."""
    orilla = np.argwhere(mancha & ~ndimage.binary_erosion(mancha)).astype(float)
    try:
        afuera = orilla[ConvexHull(orilla).vertices]
    except QhullError:   # son muy pocos puntos o están en línea recta
        return None
    desde = afuera - orilla.mean(axis=0)
    mitades = [afuera[desde @ (math.sin(a), math.cos(a)) >= 0] for a in np.radians(range(0, 360, 20))]
    mejor, mas_grados = None, 0
    for lado, minimo in [(afuera, ARCO), *((mitad, MEDIA_VUELTA) for mitad in mitades)]:
        if len(lado) < 3:
            continue
        (fila, columna, k), *_ = np.linalg.lstsq(np.c_[2 * lado, np.ones(len(lado))], (lado ** 2).sum(axis=1), rcond=None)
        radio = math.sqrt(max(0.0, k + fila ** 2 + columna ** 2))
        lejos, holgura = np.hypot(*(orilla - (fila, columna)).T) - radio, max(1.0, HOLGURA * radio)
        sobre = orilla[np.abs(lejos) <= holgura] - (fila, columna)
        faltan = np.setdiff1d(np.arange(36), (np.degrees(np.arctan2(*sobre.T)) // 10).astype(int) % 36)   # de 10 en 10°
        seguidos = 10 * (int(np.diff(np.append(faltan, faltan[0] + 36)).max()) - 1) if len(faltan) else 360
        cabe = lado is afuera or lejos.max() <= holgura     # con una mitad, además, nada se debe salir del círculo
        if seguidos >= minimo and cabe and seguidos > mas_grados:
            mejor, mas_grados = (float(fila), float(columna), radio), seguidos
    return mejor


def _redondez(mancha: np.ndarray) -> float:
    """Cuánto se parece una mancha a un círculo completo (1 = círculo perfecto; un cuadrado da 0.79)."""
    corto, largo = sorted(mancha.shape)
    llena = mancha.sum() / (math.pi * (largo / 2) ** 2)      # su área entre la del círculo que mide lo mismo de largo
    return float(min(corto / largo, llena, 1 / llena))


def _nitida(imagen: np.ndarray, suave: np.ndarray, mancha: np.ndarray, caja: tuple[slice, slice]):
    """Si esta mancha clara es parte de una luz redonda y de orilla nítida, dónde está y cuánto mide. Se separa de lo que
    la rodea con el umbral de Otsu y se rellenan sus partes oscuras (los mares de la Luna)."""
    margen = max(10, max(mancha.shape) // 2)
    zona = tuple(slice(max(0, c.start - margen), min(lado, c.stop + margen)) for c, lado in zip(caja, imagen.shape, strict=True))
    partes, _ = ndimage.label(suave[zona] > _umbral_de_otsu(suave[zona]))
    aqui = partes[tuple(slice(c.start - z.start, c.stop - z.start) for c, z in zip(caja, zona, strict=True))]
    cual = aqui[np.unravel_index(np.argmax(np.where(mancha, suave[caja], -1)), mancha.shape)]
    luz = ndimage.binary_fill_holes(partes == cual)
    circulo = _circulo(luz) if cual else None
    if circulo is None or 2 * circulo[2] < REDONDA_MINIMA:
        return None
    # Dos franjas, a cada lado de la orilla y sin tocarla (en un creciente muy delgado, la de adentro es todo él).
    adentro, afuera = ndimage.distance_transform_edt(luz), ndimage.distance_transform_edt(~luz)
    franja = (adentro > min(2, adentro.max() / 2)) & (adentro <= 6)
    if np.median(imagen[zona][franja]) - np.median(imagen[zona][(afuera > 2) & (afuera <= 6)]) < SALTO:
        return None
    fila, columna, radio = circulo
    recorte = luz[ndimage.find_objects(luz.astype(np.uint8))[0]]
    return fila + zona[0].start, columna + zona[1].start, radio, 2 * radio, float(suave[zona][luz].max()), _redondez(recorte)


def _quemadas(suave: np.ndarray, mancha: np.ndarray, caja: tuple[slice, slice], corte: float):
    """Las luces casi blancas y compactas que hay dentro de una mancha clara."""
    partes, _ = ndimage.label(mancha & (suave[caja] > corte))
    for k, dentro in enumerate(ndimage.find_objects(partes), start=1):
        luz = partes[dentro] == k
        brillo, (corto, largo) = float(suave[caja][dentro][luz].max()), sorted(luz.shape)
        if brillo >= CASI_BLANCA and largo >= LUZ_MINIMA and corto >= COMPACTA * largo:
            fila, columna = (c + a.start + b.start for c, a, b in zip(ndimage.center_of_mass(luz), caja, dentro, strict=True))
            yield fila, columna, largo / 2, 2 * math.sqrt(luz.sum() / math.pi), brillo, _redondez(luz)


def _rodeada(cielo: np.ndarray, fila: float, columna: float, r: float) -> tuple[float, float]:
    """Qué parte de un anillo alrededor de la luz, sin tocarla, es cielo y no un poste, un techo o un árbol: en toda la
    vuelta y solo en la mitad de arriba."""
    a, b = max(0, int(fila - 2 * r - 12)), max(0, int(columna - 2 * r - 12))
    zona = cielo[a:max(a, int(fila + 2 * r + 13)), b:max(b, int(columna + 2 * r + 13))]
    y, x = np.ogrid[a:a + zona.shape[0], b:b + zona.shape[1]]
    lejos = np.hypot(x - columna, y - fila)
    anillo = (lejos > 1.3 * r) & (lejos <= 2 * r + 12)
    if not anillo.any():     # la luz llena la foto: no hay con qué saberlo
        return 0.0, 0.0
    arriba = anillo & (y < fila)
    return float(zona[anillo].mean()), float(zona[arriba if arriba.any() else anillo].mean())


def luces_grandes(imagen: np.ndarray, cielo: np.ndarray | None = None) -> list[LuzGrande]:
    """Las luces grandes que hay dentro del cielo, de la más grande a la más chica. Nada flota en el aire: si el paso 2
    dejó fuera un pedazo rodeado de cielo por todos lados, también es cielo. Suele ser la propia Luna con su
    resplandor."""
    if cielo is None or not cielo.any():
        cielo = np.ones(imagen.shape, dtype=bool)
    cielo = ndimage.binary_fill_holes(cielo)
    suave = ndimage.gaussian_filter(imagen, SUAVE_LUZ)
    fondo = float(np.median(imagen[cielo]))
    corte = fondo + CORTE_LUZ * (1 - fondo)
    manchas, _ = ndimage.label(suave > min(fondo + CLARO, corte))
    luces = []
    for k, caja in enumerate(ndimage.find_objects(manchas), start=1):
        mancha = manchas[caja] == k
        if max(mancha.shape) < LUZ_MINIMA:
            continue
        nitida = _nitida(imagen, suave, mancha, caja)
        for fila, columna, r, diametro, brillo, redonda in [nitida] if nitida else _quemadas(suave, mancha, caja, corte):
            rodeada, arriba = _rodeada(cielo, fila, columna, r)
            if arriba >= EN_EL_CIELO:
                luces.append(LuzGrande(x=round(float(columna), 1), y=round(float(fila), 1), diametro=round(diametro, 1),
                                       brillo=round(brillo, 2), redonda=round(redonda, 2), rodeada=round(rodeada, 2)))
    luces.sort(key=lambda luz: -luz.diametro)
    # Dos pedazos claros de la misma Luna (los separa una mancha oscura o una nube) llevan al mismo círculo: es una sola.
    return [luz for k, luz in enumerate(luces)
            if not any(math.hypot(luz.x - otra.x, luz.y - otra.y) < otra.diametro / 2 for otra in luces[:k])]
