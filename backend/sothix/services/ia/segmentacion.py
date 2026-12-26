"""Paso 2 · Separar el cielo: qué parte de la foto es cielo y qué parte es techo, árbol, edificio, poste o foco.

Es aprendizaje automático supervisado. La foto (de 1024 px de lado largo) se parte en cuadritos de 32 × 32 píxeles
—32 columnas por 24 filas en una foto de 4:3— y un modelo decide, para cada cuadrito, si es «cielo» o «no es cielo».
Las respuestas correctas son las marcas de la tabla bloque_etiquetado, que se corrigen en la página «Fotos de
entrenamiento».

Se comparan, con las mismas fotos de prueba que ninguno vio al entrenar:
0. Una regla escrita a mano, sin aprendizaje (liso, con color de cielo y unido al borde de arriba): la línea base.
1. Regresión logística: una suma pesada de las medidas del cuadrito, pasada por una curva en forma de S.
2. Bosque aleatorio: cientos de árboles de decisión, cada uno entrenado con una parte de los datos, que votan.
3. Red neuronal convolucional: aprende sola qué mirar en la foto reducida, incluyendo lo que rodea a cada cuadrito.

Las medidas de cada cuadrito (para los modelos 1 y 2) son de color, brillo, textura, cuántos puntos de luz tiene (las
estrellas delatan al cielo), a qué altura de la foto está y cómo son sus vecinos. Al final una limpieza quita islas de
cielo sueltas y tapa huecos de un cuadrito (un foco o una estrella muy brillante).
"""
from __future__ import annotations

import io
from dataclasses import dataclass

import numpy as np
from scipy import ndimage

BLOQUE = 32
TIPOS = ("regla", "regresion_logistica", "bosque_aleatorio", "red_convolucional")
NOMBRES = {"regla": "Regla escrita a mano", "regresion_logistica": "Regresión logística",
           "bosque_aleatorio": "Bosque aleatorio", "red_convolucional": "Red neuronal convolucional"}
CIELO, NO_CIELO = 1, 0
MIN_CIELO = 0.08          # si menos del 8 % de la foto es cielo, no se buscan estrellas
LISO = 0.03               # cambio de brillo entre vecinos por debajo del cual un píxel es «liso»
BORDE = 0.06              # cambio por encima del cual hay un borde
REDUCCION_RED = 4         # la red ve la foto reducida 4 veces: cada cuadrito son 8 × 8 píxeles

MEDIDAS = [
    "rojo", "verde", "azul", "brillo", "brillo_desviacion", "brillo_p10", "brillo_mediana", "brillo_p90",
    "saturacion", "fraccion_azul", "rojo_entre_azul", "textura", "textura_relativa", "liso", "bordes",
    "detalle_fino", "puntos_de_luz", "altura_en_foto", "brillo_relativo", "diferencia_con_arriba",
    "bordes_arriba", "vecinos_brillo", "vecinos_textura", "vecinos_liso", "vecinos_puntos", "region_brillo",
    "region_textura", "region_fraccion_azul", "foto_brillo", "foto_brillo_p90",
]


# ---------------------------------------------------------------- rejilla de cuadritos


def rejilla(alto: int, ancho: int, bloque: int = BLOQUE) -> tuple[int, int]:
    """Cuántas filas y columnas de cuadritos cubren la foto (el último puede quedar incompleto)."""
    return -(-alto // bloque), -(-ancho // bloque)


def _cuadros(img: np.ndarray, bloque: int = BLOQUE) -> np.ndarray:
    """(alto, ancho) → (filas, columnas, bloque²): los píxeles de cada cuadrito. Se rellena repitiendo la orilla."""
    h, w = img.shape
    filas, cols = rejilla(h, w, bloque)
    ext = np.pad(img, ((0, filas * bloque - h), (0, cols * bloque - w)), mode="edge")
    return ext.reshape(filas, bloque, cols, bloque).transpose(0, 2, 1, 3).reshape(filas, cols, bloque * bloque)


def etiquetas_desde_mascara(mascara: np.ndarray, bloque: int = BLOQUE) -> np.ndarray:
    """Máscara de píxeles (True = cielo) → etiqueta de cada cuadrito: cielo si al menos la mitad de sus píxeles
    (de los que existen; el último cuadrito puede quedar incompleto) son cielo."""
    h, w = mascara.shape
    filas, cols = rejilla(h, w, bloque)
    pad = ((0, filas * bloque - h), (0, cols * bloque - w))
    suma = np.pad(mascara.astype(np.float32), pad).reshape(filas, bloque, cols, bloque).sum(axis=(1, 3))
    n = np.pad(np.ones_like(mascara, dtype=np.float32), pad).reshape(filas, bloque, cols, bloque).sum(axis=(1, 3))
    return (suma / n >= 0.5).astype(np.int8)


def mascara_desde_bloques(bloques: np.ndarray, alto: int, ancho: int, bloque: int = BLOQUE) -> np.ndarray:
    """Cuadritos (filas, columnas) → máscara de píxeles (alto, ancho)."""
    return np.kron(bloques.astype(np.uint8), np.ones((bloque, bloque), dtype=np.uint8))[:alto, :ancho].astype(bool)


# ---------------------------------------------------------------- medidas de cada cuadrito


def _gris(rgb: np.ndarray) -> np.ndarray:
    return (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.float32)


def medidas(rgb: np.ndarray) -> np.ndarray:
    """Las 30 medidas (MEDIDAS) de cada cuadrito: arreglo (filas, columnas, 30)."""
    rgb = rgb.astype(np.float32)
    L = _gris(rgb)
    filas, cols = rejilla(*L.shape)
    cR, cG, cB, cL = (_cuadros(c) for c in (rgb[..., 0], rgb[..., 1], rgb[..., 2], L))
    mR, mG, mB, mL = (c.mean(axis=2) for c in (cR, cG, cB, cL))
    p10, p50, p90 = np.percentile(cL, [10, 50, 90], axis=2)
    maximo, minimo = rgb.max(axis=-1), rgb.min(axis=-1)
    saturacion = _cuadros((maximo - minimo) / (maximo + 1e-3)).mean(axis=2)
    # Textura sin estrellas: la mediana de 3 × 3 borra los puntos de luz y deja las orillas de techos y hojas.
    Lm = ndimage.median_filter(L, size=3)
    g = np.hypot(ndimage.sobel(Lm, axis=1), ndimage.sobel(Lm, axis=0)) / 8
    cg = _cuadros(g)
    textura, liso, bordes = cg.mean(axis=2), (cg < LISO).mean(axis=2), (cg > BORDE).mean(axis=2)
    detalle = _cuadros(np.abs(ndimage.laplace(L))).mean(axis=2)
    # Puntos de luz: píxeles que sobresalen 5 veces el ruido de su vecindad y son el máximo de su zona.
    residuo = L - ndimage.median_filter(L, size=5)
    sigma = max(1.4826 * float(np.median(np.abs(residuo - np.median(residuo)))), 1 / 255)
    puntos = (residuo > 5 * sigma) & (residuo == ndimage.maximum_filter(residuo, size=3))
    n_puntos = _cuadros(puntos.astype(np.float32)).sum(axis=2)
    altura = np.repeat(((np.arange(filas) + 0.5) / filas)[:, None], cols, axis=1)
    mediana_foto = float(np.median(mL))
    arriba = np.vstack([mL[:1], mL[:-1]])
    bordes_arriba = np.maximum.accumulate(bordes, axis=0)  # el borde más fuerte de los cuadritos de arriba

    def vecinos(m, k):
        return ndimage.uniform_filter(m, size=k, mode="nearest")

    columnas = [
        mR, mG, mB, mL, cL.std(axis=2), p10, p50, p90, saturacion, mB / (mR + mG + mB + 1e-3), mR / (mB + 1e-3),
        textura, textura / (mL + 0.02), liso, bordes, detalle, n_puntos, altura, mL / (mediana_foto + 1e-3),
        mL - arriba, bordes_arriba, vecinos(mL, 3), vecinos(textura, 3), vecinos(liso, 3), vecinos(n_puntos, 3),
        vecinos(mL, 7), vecinos(textura, 7), vecinos(mB / (mR + mG + mB + 1e-3), 7),
        np.full((filas, cols), mediana_foto), np.full((filas, cols), float(np.percentile(L, 90))),
    ]
    return np.stack(columnas, axis=-1).astype(np.float32)


# ---------------------------------------------------------------- regla escrita a mano (línea base)

# Colores de cielo (brillo de 0 a 1), calibrados con fotos reales de Wikimedia Commons (tests/fotos).
OSCURO = 0.25            # canal más brillante por debajo de esto: cielo de noche
GRIS = 0.15              # saturación por debajo de esto: nublado, nubes, neblina
CALIDO_TENUE = 0.50      # anaranjado más oscuro que esto: resplandor del alumbrado de noche
CALIDO_VIVO = 0.45       # anaranjado más saturado que esto: atardecer


def color_de_cielo(rgb: np.ndarray) -> np.ndarray:
    """Píxeles con color de cielo, según qué canal manda y cuánta saturación hay: oscuros, grises, azulados o
    anaranjados (alumbrado, atardecer). Fuera quedan los verdes, amarillos y los tonos de piel, madera o papel."""
    maximo, minimo = rgb.max(axis=-1), rgb.min(axis=-1)
    saturacion = maximo - minimo
    oscuro = maximo < OSCURO
    gris = saturacion < GRIS * maximo
    azulado = rgb[..., 2] >= maximo
    calido = (rgb[..., 0] >= maximo) & ((maximo < CALIDO_TENUE) | (saturacion > CALIDO_VIVO * maximo))
    return oscuro | gris | azulado | calido


def regla(rgb: np.ndarray) -> np.ndarray:
    """Probabilidad de cielo de cada cuadrito sin aprendizaje: la fracción de píxeles lisos y con color de cielo, y
    solo para las zonas unidas al borde de arriba (el cielo es una sola zona que empieza arriba)."""
    L = _gris(rgb)
    Lm = ndimage.median_filter(L, size=3)
    g = np.hypot(ndimage.sobel(Lm, axis=1), ndimage.sobel(Lm, axis=0)) / 8
    parece = (g < LISO) & color_de_cielo(rgb)
    fraccion = _cuadros(parece.astype(np.float32)).mean(axis=2)
    candidato = fraccion >= 0.6
    zonas, _ = ndimage.label(candidato)
    arriba = np.unique(zonas[0][zonas[0] > 0])
    return np.where(np.isin(zonas, arriba), fraccion, fraccion * 0.3).astype(np.float32)


def rectas_perfectas(rgb: np.ndarray, tramo: int = 15) -> float:
    """Fracción de los bordes fuertes que son perfectamente horizontales o verticales en tramos de 15 px o más.
    En una captura de pantalla el borde de un botón es una fila de píxeles idénticos; en una foto real el ruido de la
    cámara lo impide, incluso en un edificio. Las fotos reales dan 0.000; las capturas, más de 0.03."""
    L = _gris(rgb)
    gx, gy = ndimage.sobel(L, axis=1) / 8, ndimage.sobel(L, axis=0) / 8
    fuertes = np.hypot(gx, gy) > 0.04
    horizontales = (fuertes & (np.abs(gx) < 1e-6)).astype(np.uint8)
    verticales = (fuertes & (np.abs(gy) < 1e-6)).astype(np.uint8)
    # Apertura morfológica con una línea de 15 px: solo quedan los tramos rectos de 15 px o más.
    horizontales = ndimage.maximum_filter1d(ndimage.minimum_filter1d(horizontales, tramo, axis=1), tramo, axis=1)
    verticales = ndimage.maximum_filter1d(ndimage.minimum_filter1d(verticales, tramo, axis=0), tramo, axis=0)
    return float((horizontales | verticales).sum() / max(int(fuertes.sum()), 1))


# ---------------------------------------------------------------- red neuronal convolucional


def _red():
    """Red totalmente convolucional pequeña (132 977 parámetros). Entra la foto reducida 4 veces con 4 canales (rojo,
    verde, azul normalizados y la altura en la foto); tres reducciones de 2 × 2 dejan una celda por cuadrito y tres
    capas con dilatación (huecos de 2, 4 y 8) hacen que cada decisión mire una ventana de unos 31 × 31 cuadritos: el
    contexto."""
    from torch import nn

    def capa(entrada: int, salida: int, dilatacion: int = 1) -> nn.Sequential:
        return nn.Sequential(nn.Conv2d(entrada, salida, 3, padding=dilatacion, dilation=dilatacion),
                             nn.BatchNorm2d(salida), nn.ReLU(inplace=True))

    return nn.Sequential(
        capa(4, 16), capa(16, 16), nn.MaxPool2d(2),
        capa(16, 32), capa(32, 32), nn.MaxPool2d(2),
        capa(32, 48), nn.MaxPool2d(2),
        capa(48, 64, 2), capa(64, 64, 4), capa(64, 64, 8),
        nn.Conv2d(64, 1, 1),
    )


def _entrada_red(rgb: np.ndarray) -> np.ndarray:
    """(4, filas·8, columnas·8): la foto reducida 4 veces, cada canal con media 0 y desviación 1, más la altura."""
    h, w = rgb.shape[:2]
    filas, cols = rejilla(h, w)
    lado = BLOQUE // REDUCCION_RED
    ext = np.pad(rgb, ((0, filas * BLOQUE - h), (0, cols * BLOQUE - w), (0, 0)), mode="edge")
    peq = ext.reshape(filas * lado, REDUCCION_RED, cols * lado, REDUCCION_RED, 3).mean(axis=(1, 3))
    peq = np.sqrt(np.clip(peq, 0, 1))  # raíz: abre los tonos oscuros, donde está casi todo en una foto de noche
    peq = (peq - peq.mean(axis=(0, 1))) / (peq.std(axis=(0, 1)) + 1e-3)
    altura = np.repeat(np.linspace(0, 1, filas * lado, dtype=np.float32)[:, None], cols * lado, axis=1)
    return np.concatenate([peq.transpose(2, 0, 1), altura[None]], axis=0).astype(np.float32)


# ---------------------------------------------------------------- el modelo


@dataclass
class Modelo:
    """Un modelo de separación del cielo listo para usarse: su tipo y el objeto entrenado (None para la regla)."""
    tipo: str
    objeto: object = None
    version: str = "1"
    id: int | None = None
    perdidas: list[float] | None = None   # solo recién entrenada la red: su error medio en cada época

    @property
    def nombre(self) -> str:
        return NOMBRES[self.tipo]

    def probabilidad(self, rgb: np.ndarray) -> np.ndarray:
        """Probabilidad de que cada cuadrito sea cielo, arreglo (filas, columnas) con valores de 0 a 1."""
        if self.tipo == "regla" or self.objeto is None:
            return regla(rgb)
        if self.tipo == "red_convolucional":
            import torch

            self.objeto.eval()
            with torch.no_grad():
                logit = self.objeto(torch.from_numpy(_entrada_red(rgb))[None])[0, 0].numpy()
            return (1 / (1 + np.exp(-logit))).astype(np.float32)
        X = medidas(rgb)
        filas, cols = X.shape[:2]
        return self.objeto.predict_proba(X.reshape(-1, X.shape[-1]))[:, 1].reshape(filas, cols).astype(np.float32)

    def a_bytes(self) -> bytes:
        """El modelo entrenado como bytes, para guardarlo en Oracle (columna modelo.parametros)."""
        buf = io.BytesIO()
        if self.tipo == "red_convolucional":
            import torch

            torch.save(self.objeto.state_dict(), buf)
        elif self.objeto is not None:
            import joblib

            joblib.dump(self.objeto, buf, compress=3)
        return buf.getvalue()

    @classmethod
    def desde_bytes(cls, tipo: str, datos: bytes | None, version: str = "1", id_: int | None = None) -> Modelo:
        if tipo == "regla" or not datos:
            return cls("regla", None, version, id_)
        if tipo == "red_convolucional":
            import torch

            red = _red()
            red.load_state_dict(torch.load(io.BytesIO(datos), weights_only=True))  # solo pesos: no ejecuta código
            red.eval()
            return cls(tipo, red, version, id_)
        import joblib

        return cls(tipo, joblib.load(io.BytesIO(datos)), version, id_)


# ---------------------------------------------------------------- usar el modelo


@dataclass
class Separacion:
    probabilidad: np.ndarray   # (filas, columnas) de 0 a 1
    bloques: np.ndarray        # (filas, columnas) True = cielo, ya limpio
    mascara: np.ndarray        # (alto, ancho) True = cielo
    fraccion: float            # parte de la foto que es cielo
    modelo: str                # tipo de modelo usado

    def como_dict(self) -> dict:
        return dict(filas=int(self.bloques.shape[0]), columnas=int(self.bloques.shape[1]), bloque=BLOQUE,
                    cielo=self.bloques.astype(int).tolist(), probabilidad=np.round(self.probabilidad, 2).tolist(),
                    fraccion=round(self.fraccion, 3), modelo=self.modelo, modelo_nombre=NOMBRES[self.modelo])


def limpiar(probabilidad: np.ndarray, umbral: float = 0.5) -> np.ndarray:
    """Decide cielo / no cielo y limpia: suaviza un poco con los vecinos, quita islas de cielo de menos de 3 cuadritos
    que no tocan el borde de arriba y tapa huecos de 1 o 2 cuadritos rodeados de cielo."""
    p = 0.5 * probabilidad + 0.5 * ndimage.uniform_filter(probabilidad, size=3, mode="nearest")
    cielo = p >= umbral
    zonas, n = ndimage.label(cielo)
    for k in range(1, n + 1):
        zona = zonas == k
        if zona.sum() < 3 and not zona[0].any():
            cielo[zona] = False
    huecos, n = ndimage.label(~cielo)
    for k in range(1, n + 1):
        hueco = huecos == k
        if hueco.sum() <= 2 and not hueco[-1].any():
            cielo[hueco] = True
    return cielo


def separar(rgb: np.ndarray, modelo: Modelo | None = None) -> Separacion:
    modelo = modelo or Modelo("regla")
    p = modelo.probabilidad(rgb)
    bloques = limpiar(p)
    h, w = rgb.shape[:2]
    mascara = mascara_desde_bloques(bloques, h, w)
    return Separacion(p, bloques, mascara, float(mascara.mean()), modelo.tipo)


def todo_cielo(sep: Separacion) -> Separacion:
    """La misma separación, pero con toda la foto como cielo (para una foto casi negra en la que no se ve nada más)."""
    return Separacion(sep.probabilidad, np.ones_like(sep.bloques), np.ones_like(sep.mascara), 1.0, sep.modelo)


# ---------------------------------------------------------------- entrenar y evaluar


@dataclass
class Ejemplo:
    """Una foto etiquetada: sus píxeles, la etiqueta de cada cuadrito (1 cielo, 0 no cielo), su tipo de escena y su grupo
    (las fotos parecidas, del mismo autor o de la misma noche, comparten grupo)."""
    rgb: np.ndarray
    etiquetas: np.ndarray
    escena: str = "otra"
    nombre: str = ""
    grupo: str = ""


def _xy(ejemplos: list[Ejemplo]) -> tuple[np.ndarray, np.ndarray]:
    X = [medidas(e.rgb).reshape(-1, len(MEDIDAS)) for e in ejemplos]
    y = [e.etiquetas.reshape(-1) for e in ejemplos]
    return np.concatenate(X), np.concatenate(y).astype(int)


def entrenar(tipo: str, ejemplos: list[Ejemplo], semilla: int = 0, epocas: int = 40) -> Modelo:
    """Entrena un modelo con las fotos de entrenamiento. Las clases se pesan para que el cielo y el «no cielo» cuenten
    igual aunque haya más cuadritos de uno que del otro."""
    if tipo == "regla":
        return Modelo("regla")
    if tipo == "red_convolucional":
        red, perdidas = _entrenar_red(ejemplos, semilla, epocas)
        return Modelo(tipo, red, perdidas=perdidas)
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    X, y = _xy(ejemplos)
    if tipo == "regresion_logistica":
        objeto = make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=3000, class_weight="balanced"))
    elif tipo == "bosque_aleatorio":
        objeto = RandomForestClassifier(n_estimators=200, max_depth=16, min_samples_leaf=3, n_jobs=-1,
                                        class_weight="balanced_subsample", random_state=semilla)
    else:
        raise ValueError(f"Tipo de modelo desconocido: {tipo}")
    objeto.fit(X, y)
    return Modelo(tipo, objeto)


def variar(rgb: np.ndarray, y: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Aumento de datos: una versión distinta de la foto, con sus etiquetas, para que la red no se aprenda las fotos de
    memoria sino lo que tienen en común.
    - La mitad de las veces, volteada de izquierda a derecha.
    - La mitad de las veces, un recorte al azar de 40 a 100 % de cada lado: algunos quedan de puro cielo, como cuando se
      apunta el celular hacia arriba y no sale ningún techo.
    - Una de cada cuatro veces, con el cielo oscurecido hasta casi negro, como en las fotos de lugares sin luz.
    - Siempre, con el brillo y el contraste cambiados: un techo es techo aunque la foto salga más clara o más oscura."""
    if rng.random() < 0.5:
        rgb, y = rgb[:, ::-1], y[:, ::-1]
    if rng.random() < 0.5:
        filas, cols = y.shape
        n, m = (max(4, int(round(lado * rng.uniform(0.4, 1.0)))) for lado in (filas, cols))
        i, j = int(rng.integers(0, max(1, filas - n + 1))), int(rng.integers(0, max(1, cols - m + 1)))
        rgb = rgb[i * BLOQUE:(i + n) * BLOQUE, j * BLOQUE:(j + m) * BLOQUE]
        y = y[i:i + n, j:j + m]
    if rng.random() < 0.25:
        negro = float(np.quantile(rgb[::4, ::4], rng.uniform(0.3, 0.7)))
        rgb = np.clip((rgb - negro) * rng.uniform(1.0, 2.0), 0, 1)
    rgb = np.clip(rgb * rng.uniform(0.6, 1.6), 0, 1) ** rng.uniform(0.75, 1.35)
    return np.ascontiguousarray(rgb.astype(np.float32)), np.ascontiguousarray(y.astype(np.float32))


def _entrenar_red(ejemplos: list[Ejemplo], semilla: int, epocas: int) -> tuple[object, list[float]]:
    """Descenso de gradiente (Adam) con entropía cruzada binaria. Cada época ve todas las fotos, cada vez en una versión
    distinta (`variar`). Devuelve la red y su pérdida media en cada época."""
    import torch

    torch.manual_seed(semilla)
    rng = np.random.default_rng(semilla)
    red = _red()
    opt = torch.optim.Adam(red.parameters(), lr=2e-3, weight_decay=1e-4)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epocas)
    n_cielo = sum(int(e.etiquetas.sum()) for e in ejemplos)
    n_total = sum(e.etiquetas.size for e in ejemplos)
    peso = torch.tensor((n_total - n_cielo) / max(n_cielo, 1), dtype=torch.float32)  # equilibra las dos clases
    entropia = torch.nn.BCEWithLogitsLoss(pos_weight=peso)
    perdidas = []
    for _ in range(epocas):
        red.train()
        suma = 0.0
        for k in rng.permutation(len(ejemplos)):
            rgb, y = variar(ejemplos[k].rgb, ejemplos[k].etiquetas, rng)
            salida = red(torch.from_numpy(_entrada_red(rgb))[None])[0, 0]
            opt.zero_grad()
            perdida = entropia(salida, torch.from_numpy(y))
            perdida.backward()
            opt.step()
            suma += perdida.item()
        sched.step()
        perdidas.append(round(suma / len(ejemplos), 4))
    red.eval()
    return red, perdidas


def repartir(ejemplos: list[Ejemplo], partes: int, semilla: int = 0) -> list[list[Ejemplo]]:
    """Reparte las fotos en `partes` partes casi iguales sin separar las de un mismo grupo: del grupo más grande al más
    chico, cada uno va a la parte que lleva menos fotos (los empates se deciden al azar, con la semilla)."""
    grupos: dict[str, list[Ejemplo]] = {}
    for e in ejemplos:
        grupos.setdefault(e.grupo or e.nombre, []).append(e)
    al_azar = np.random.default_rng(semilla).permutation(len(grupos))
    en_orden = [list(grupos.values())[i] for i in al_azar]
    salida: list[list[Ejemplo]] = [[] for _ in range(partes)]
    for fotos in sorted(en_orden, key=len, reverse=True):
        min(salida, key=len).extend(fotos)
    return salida


def validacion_cruzada(tipo: str, ejemplos: list[Ejemplo], partes: int = 4, semilla: int = 0,
                       epocas: int = 40) -> list[float]:
    """Qué tan bueno es un tipo de modelo, sin gastar las fotos de prueba. Las fotos de entrenamiento se reparten en
    `partes`; se entrena con todas menos una parte, se mide con la que quedó fuera y se repite hasta que cada parte quedó
    fuera una vez. Devuelve la exactitud de cada vuelta; con su promedio se elige el modelo que usa el sistema."""
    reparto = repartir(ejemplos, partes, semilla)
    exactitudes = []
    for k, fuera in enumerate(reparto):
        dentro = [e for otra in reparto[:k] + reparto[k + 1:] for e in otra]
        exactitudes.append(evaluar(entrenar(tipo, dentro, semilla, epocas), fuera)["exactitud"])
    return exactitudes


def metricas(real: np.ndarray, predicho: np.ndarray) -> dict:
    """Métricas con «cielo» como clase positiva. Exactitud: cuadritos bien clasificados. Precisión: de lo que el
    modelo llamó cielo, cuánto lo era. Sensibilidad: del cielo real, cuánto encontró. IoU: intersección entre unión
    del cielo real y el predicho (1 = idénticos)."""
    r, p = np.asarray(real).ravel().astype(bool), np.asarray(predicho).ravel().astype(bool)
    vp, fp = int((r & p).sum()), int((~r & p).sum())
    fn, vn = int((r & ~p).sum()), int((~r & ~p).sum())
    total = max(vp + fp + fn + vn, 1)
    precision = vp / (vp + fp) if vp + fp else 0.0
    sensibilidad = vp / (vp + fn) if vp + fn else 0.0
    return dict(exactitud=round((vp + vn) / total, 4), precision=round(precision, 4),
                sensibilidad=round(sensibilidad, 4),
                f1=round(2 * precision * sensibilidad / (precision + sensibilidad), 4) if precision + sensibilidad else 0.0,
                iou=round(vp / (vp + fp + fn), 4) if vp + fp + fn else 1.0,
                matriz=[[vn, fp], [fn, vp]], cuadritos=total)


def evaluar(modelo: Modelo, ejemplos: list[Ejemplo]) -> dict:
    """Mide el modelo con fotos que no vio. Da las métricas de todos los cuadritos juntos, sin y con la limpieza, y
    la exactitud por tipo de escena (techos, árboles, edificios, nubes, despejado)."""
    reales, crudos, limpios, por_escena = [], [], [], {}
    for e in ejemplos:
        p = modelo.probabilidad(e.rgb)
        reales.append(e.etiquetas.ravel())
        crudos.append((p >= 0.5).ravel())
        limpio = limpiar(p)
        limpios.append(limpio.ravel())
        por_escena.setdefault(e.escena, []).append((e.etiquetas.ravel(), limpio.ravel()))
    r = np.concatenate(reales)
    salida = metricas(r, np.concatenate(limpios))
    salida["sin_limpieza"] = metricas(r, np.concatenate(crudos))
    salida["por_escena"] = {esc: dict(fotos=len(v), **{k: m[k] for k in ("exactitud", "iou")})
                            for esc, v in sorted(por_escena.items())
                            for m in [metricas(np.concatenate([a for a, _ in v]), np.concatenate([b for _, b in v]))]}
    salida["fotos"] = len(ejemplos)
    return salida
