"""Paso 5 · Dibujar: en qué píxel de la foto va cada cosa del cielo. El servidor calcula; el navegador solo dibuja.

Con la orientación de la cámara y su lente (paso 4), cualquier dirección del cielo cae en un píxel exacto de la foto.
Así se arman las capas, como en un planetario:
- Líneas de las constelaciones. Cada línea une dos estrellas por el camino más corto en el cielo (un arco); se parte
  en tramos de medio grado para que se curve igual que la imagen del lente.
- Nombres de las constelaciones y de las estrellas más brillantes.
- Planetas y Luna, si se sabe la fecha (astronomia.py).
- Horizonte y puntos cardinales, si se saben la fecha y el lugar.
Todas las coordenadas están en píxeles de la imagen analizada (1024 px de lado largo).
"""
from __future__ import annotations

import math

import numpy as np

from sothix.services.ia.camara import Camara, proyectar
from sothix.services.ia.catalogo import Catalogo, vector

PASO_ARCO = 0.5          # grados entre puntos de cada arco
MARGEN = 0.25            # se conservan puntos hasta un 25 % fuera del cuadro (el navegador recorta en la orilla)
MAG_ESTRELLAS = 5.0      # se dibujan las estrellas hasta esta magnitud
MAG_NOMBRE = 2.5         # y se escribe el nombre de las que tienen nombre propio y son más brillantes que esto
CARDINALES = [("N", 0), ("NE", 45), ("E", 90), ("SE", 135), ("S", 180), ("SO", 225), ("O", 270), ("NO", 315)]


def _arco(u: np.ndarray, v: np.ndarray, paso_deg: float = PASO_ARCO) -> np.ndarray:
    """Puntos del arco más corto entre dos direcciones (interpolación esférica, «slerp»)."""
    ang = math.acos(float(np.clip(u @ v, -1, 1)))
    n = max(2, int(math.ceil(math.degrees(ang) / paso_deg)) + 1)
    if ang < 1e-9:
        return np.stack([u, v])
    t = np.linspace(0, 1, n)[:, None]
    return (np.sin((1 - t) * ang) * u + np.sin(t * ang) * v) / math.sin(ang)


def _visibles(R: np.ndarray, camara: Camara, vecs: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Píxeles de varias direcciones y cuáles se pueden dibujar (delante y cerca del cuadro)."""
    d = np.atleast_2d(vecs) @ R
    xy, ok = camara.pixeles(d)
    mx, my = camara.ancho * MARGEN, camara.alto * MARGEN
    ok &= (xy[:, 0] > -mx) & (xy[:, 0] < camara.ancho + mx) & (xy[:, 1] > -my) & (xy[:, 1] < camara.alto + my)
    return xy, ok


def _polilineas(xy: np.ndarray, ok: np.ndarray) -> list[list[list[float]]]:
    """Corta una serie de puntos donde deja de verse: cada tramo continuo es una polilínea."""
    tramos, actual = [], []
    for p, v in zip(xy, ok, strict=True):
        if v:
            actual.append([round(float(p[0]), 1), round(float(p[1]), 1)])
        elif actual:
            tramos.append(actual)
            actual = []
    if actual:
        tramos.append(actual)
    return [t for t in tramos if len(t) >= 2]


def _cerca_del_eje(R: np.ndarray, camara: Camara, vecs: np.ndarray, extra_deg: float = 25.0) -> np.ndarray:
    """Qué direcciones caen a menos de (media diagonal del campo + extra) del centro de la foto."""
    media_diagonal = math.degrees(math.atan(math.hypot(camara.ancho, camara.alto) / 2 / camara.f))
    return vecs @ R[:, 2] >= math.cos(math.radians(min(179.0, media_diagonal + extra_deg)))


def _punto(R: np.ndarray, camara: Camara, ra: float, dec: float) -> tuple[float, float] | None:
    xy, dentro = proyectar(R, camara, vector(ra, dec))
    return (round(float(xy[0, 0]), 1), round(float(xy[0, 1]), 1)) if dentro[0] else None


def capas(R: np.ndarray, camara: Camara, cat: Catalogo, cuerpos: dict | None = None,
          local: np.ndarray | None = None) -> dict:
    """Todo lo que se dibuja sobre la foto. `cuerpos` viene de astronomia.cielo (Sol, Luna y planetas) y `local` es la
    rotación del marco del lugar (este, norte, arriba) al cielo, para el horizonte y los puntos cardinales."""
    # Líneas de constelaciones (solo las cercanas a la foto, para no calcular las 741).
    cerca = _cerca_del_eje(R, camara, cat.vec)
    lineas, vertices = [], {}
    for (a, b), ab in zip(cat.lineas, cat.linea_constelacion, strict=True):
        if not (cerca[a] or cerca[b]):
            continue
        xy, ok = _visibles(R, camara, _arco(cat.vec[a], cat.vec[b]))
        tramos = _polilineas(xy, ok)
        if tramos:
            lineas.append(dict(constelacion=str(ab), tramos=tramos))
            dentro = [p for t in tramos for p in t if 0 <= p[0] <= camara.ancho and 0 <= p[1] <= camara.alto]
            vertices.setdefault(str(ab), []).extend(dentro)

    # Nombre de cada constelación: en el centro de sus líneas que caen dentro de la foto.
    constelaciones = []
    for ab, pts in vertices.items():
        if len(pts) < 3:
            continue
        p = np.array(pts)
        info = cat.constelaciones.get(ab, {})
        constelaciones.append(dict(abreviatura=ab, nombre=info.get("nombre", ab), x=round(float(p[:, 0].mean()), 1),
                                   y=round(float(p[:, 1].mean()), 1), rango=info.get("rango", 3)))

    # Estrellas del catálogo dentro de la foto.
    indices = cat.hasta_magnitud(MAG_ESTRELLAS)
    xy, dentro = proyectar(R, camara, cat.vec[indices])
    estrellas = []
    for k, (x, y), d in zip(indices, xy, dentro, strict=True):
        if d:
            nombre = cat.nombre[k] if cat.nombre[k] and cat.magnitud[k] <= MAG_NOMBRE else None
            estrellas.append(dict(hip=int(cat.hip[k]), x=round(float(x), 1), y=round(float(y), 1),
                                  magnitud=round(float(cat.magnitud[k]), 2), color_bv=round(float(cat.color_bv[k]), 2),
                                  nombre=nombre, designacion=cat.designacion[k] or None))

    salida: dict = dict(lineas=lineas, constelaciones=constelaciones, estrellas=estrellas, planetas=[], luna=None,
                        sol=None, horizonte=None, cardinales=[])
    if cuerpos:
        for p in cuerpos["planetas"]:
            punto = _punto(R, camara, p["ra"], p["dec"])
            if punto:
                salida["planetas"].append(dict(nombre=p["nombre"], x=punto[0], y=punto[1], magnitud=p["magnitud"]))
        for clave in ("luna", "sol"):
            c = cuerpos[clave]
            punto = _punto(R, camara, c["ra"], c["dec"])
            if punto:
                salida[clave] = dict(nombre=c["nombre"], x=punto[0], y=punto[1],
                                     **({"iluminacion": c["iluminacion"], "fase_lunar": c["fase_lunar"]}
                                        if clave == "luna" else {}))
    if local is not None:
        az = np.radians(np.arange(0, 361, 1.0))
        horizonte = np.stack([np.sin(az), np.cos(az), np.zeros_like(az)], axis=1) @ local.T  # (este, norte, arriba) → cielo
        xy, ok = _visibles(R, camara, horizonte)
        salida["horizonte"] = _polilineas(xy, ok) or None
        for letra, grados in CARDINALES:
            a = math.radians(grados)
            p, d = proyectar(R, camara, local @ np.array([math.sin(a), math.cos(a), 0.0]))
            if d[0]:
                salida["cardinales"].append(dict(texto=letra, x=round(float(p[0, 0]), 1), y=round(float(p[0, 1]), 1)))
    return salida
