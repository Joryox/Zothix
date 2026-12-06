"""Plan de observación de una noche como problema de satisfacción de restricciones con optimización.

Variables: una ranura de tiempo por candidato (o ninguna). Restricciones: altura mínima, separación de la
Luna, noche astronómica, una sola observación por ranura. Objetivo: maximizar la suma de utilidades.
Búsqueda: ramificación y acotamiento (DFS con cota optimista) y, como base de comparación, voraz.
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

import numpy as np
from astropy import units as u
from astropy.coordinates import AltAz, EarthLocation, SkyCoord, get_body, get_sun
from astropy.time import Time
from astropy.utils import iers

iers.conf.auto_download = False
iers.conf.iers_degraded_accuracy = "ignore"
# Sin descarga, los datos IERS del paquete envejecen; sin este límite astropy falla pasados 30 días.
iers.conf.auto_max_age = None


@dataclass
class Cand:
    candidate_id: int
    oid: str
    ra: float
    dec: float
    utilidad: float


def ranuras_noche(lat: float, lon: float, elev: float, fecha: dt.date, p: dict):
    """Ranuras de `ranura_min` minutos dentro de la noche astronómica que empieza en `fecha`."""
    loc = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=elev * u.m)
    t0 = Time(dt.datetime.combine(fecha, dt.time(12, 0)), scale="utc") + (-lon / 15.0) * u.hour
    malla = t0 + np.arange(0, 24 * 60, 5) * u.min
    sol = get_sun(malla).transform_to(AltAz(obstime=malla, location=loc)).alt.deg
    noche = sol <= p["sol_max_deg"]
    if not noche.any():
        return loc, []
    i0, i1 = np.where(noche)[0][[0, -1]]
    paso = p["ranura_min"]
    ini = malla[i0]
    n = int(((malla[i1] - malla[i0]).to(u.min).value) // paso)
    return loc, [ini + k * paso * u.min for k in range(n)]


def visibilidad(loc, ranuras, cands: list[Cand], p: dict):
    """Matriz booleana (cand × ranura) y arreglos de altura y separación lunar."""
    if not ranuras:
        return np.zeros((len(cands), 0), bool), np.zeros((len(cands), 0)), np.zeros((len(cands), 0))
    medio = Time([r + 0.5 * p["ranura_min"] * u.min for r in ranuras])
    altaz = AltAz(obstime=medio, location=loc)
    luna = get_body("moon", medio, loc).transform_to(altaz)
    alt = np.zeros((len(cands), len(ranuras)))
    sep = np.zeros_like(alt)
    for i, c in enumerate(cands):
        s = SkyCoord(c.ra * u.deg, c.dec * u.deg)
        sa = s.transform_to(altaz)
        alt[i] = sa.alt.deg
        sep[i] = sa.separation(luna).deg
    ok = (alt >= p["altitud_min_deg"]) & (sep >= p["separacion_luna_min_deg"])
    return ok, alt, sep


def voraz(util: np.ndarray, ok: np.ndarray) -> list[int]:
    """Base de comparación: cada candidato, de mayor a menor utilidad, toma su primera ranura libre."""
    asign = [-1] * len(util)
    ocupada = set()
    for i in np.argsort(-util):
        for j in np.where(ok[i])[0]:
            if j not in ocupada:
                asign[i] = int(j); ocupada.add(int(j)); break
    return asign


def ramificar_acotar(util: np.ndarray, ok: np.ndarray, limite: int) -> tuple[list[int], int, bool]:
    """DFS con cota optimista (suma de utilidades pendientes). Devuelve (asignación, nodos, óptimo)."""
    n = len(util)
    orden = list(np.argsort(-util))
    alcanzable = util * ok.any(axis=1)  # cota optimista: solo cuentan los candidatos con alguna ranura posible
    sufijo = np.concatenate([np.cumsum(alcanzable[orden][::-1])[::-1], [0.0]])
    inicial = voraz(util, ok)  # solución inicial: la voraz (poda desde el primer nodo)
    mejor = {"v": float(sum(util[i] for i, j in enumerate(inicial) if j >= 0)), "a": list(inicial)}
    nodos = 0
    agotado = False

    def dfs(k: int, ocupadas: set, valor: float, asign: list[int]):
        nonlocal nodos, agotado
        nodos += 1
        if nodos > limite:
            agotado = True
            return
        if valor > mejor["v"]:
            mejor["v"], mejor["a"] = valor, asign.copy()
        if k == n or valor + sufijo[k] <= mejor["v"] + 1e-12:
            return
        i = orden[k]
        for j in np.where(ok[i])[0]:
            if j not in ocupadas:
                ocupadas.add(int(j)); asign[i] = int(j)
                dfs(k + 1, ocupadas, valor + util[i], asign)
                ocupadas.discard(int(j)); asign[i] = -1
        dfs(k + 1, ocupadas, valor, asign)  # omitir este candidato

    dfs(0, set(), 0.0, [-1] * n)
    return mejor["a"], nodos, not agotado


def planear(lat, lon, elev, fecha: dt.date, cands: list[Cand], p: dict) -> dict:
    cands = sorted(cands, key=lambda c: -c.utilidad)[: p["max_candidatos"]]
    loc, ranuras = ranuras_noche(lat, lon, elev, fecha, p)
    ok, alt, sep = visibilidad(loc, ranuras, cands, p)
    util = np.array([c.utilidad for c in cands])
    if not len(cands) or not ranuras:
        return dict(items=[], ranuras=len(ranuras), voraz=0.0, optimo=0.0, nodos=0, exacto=True)
    av = voraz(util, ok)
    ab, nodos, exacto = ramificar_acotar(util, ok, p["limite_nodos"])
    items = []
    for i, j in enumerate(ab):
        if j >= 0:
            ini = ranuras[j].utc.datetime
            items.append(dict(candidate_id=cands[i].candidate_id, oid=cands[i].oid,
                              inicio_utc=ini, fin_utc=ini + dt.timedelta(minutes=p["ranura_min"]),
                              altitud_deg=float(alt[i, j]), sep_luna_deg=float(sep[i, j]),
                              utilidad=float(cands[i].utilidad)))
    items.sort(key=lambda x: x["inicio_utc"])
    fin = ranuras[-1] + p["ranura_min"] * u.min
    return dict(items=items, ranuras=len(ranuras), inicio_noche=ranuras[0].utc.isot + "Z", fin_noche=fin.utc.isot + "Z",
                voraz=float(sum(util[i] for i, j in enumerate(av) if j >= 0)),
                optimo=float(sum(util[i] for i, j in enumerate(ab) if j >= 0)),
                nodos=nodos, exacto=exacto,
                visibles=int(ok.any(axis=1).sum()), considerados=len(cands))
