"""Acceso a datos para entrenar: recortes, etiquetas, particiones y curvas de luz."""
from __future__ import annotations

import gzip
import io

import numpy as np
from astropy.io import fits
from sqlalchemy import select
from sqlalchemy.orm import Session

from sothix.models import (
    AstroObject,
    BrokerClassification,
    ClassLabel,
    DatasetSplit,
    Detection,
    Stamp,
)

KINDS = ("science", "template", "difference")
LADO = 63


def leer_fits(blob: bytes) -> np.ndarray:
    raw = gzip.decompress(blob) if blob[:2] == b"\x1f\x8b" else blob
    with fits.open(io.BytesIO(raw)) as h:
        a = np.array(h[0].data, dtype=np.float32)
    return a


def normalizar(a: np.ndarray) -> np.ndarray:
    a = np.nan_to_num(a, nan=0.0, posinf=0.0, neginf=0.0)
    a = a - np.median(a)
    e = np.percentile(np.abs(a), 99) + 1e-6
    out = np.clip(a / e, -3, 3) / 3.0
    if out.shape != (LADO, LADO):
        lienzo = np.zeros((LADO, LADO), np.float32)
        h, w = min(LADO, out.shape[0]), min(LADO, out.shape[1])
        lienzo[:h, :w] = out[:h, :w]
        out = lienzo
    return out.astype(np.float32)


def tripleta(s: Session, object_id: int) -> np.ndarray | None:
    """(3, 63, 63) con ciencia, plantilla y diferencia de la detección de referencia."""
    filas = s.execute(
        select(Stamp.kind, Stamp.fits_gz).join(Detection, Detection.id == Stamp.detection_id)
        .where(Detection.object_id == object_id)).all()
    d = {k: b for k, b in filas}
    if not all(k in d for k in KINDS):
        return None
    return np.stack([normalizar(leer_fits(d[k])) for k in KINDS])


def etiqueta_vision(n_det: int, rb_primera: float | None, clase_stamp: str | None) -> str | None:
    """Etiqueta real/falso (débil, ver docs): falso = una detección con rb < 0.25; real = persiste
    (>= 3 detecciones) o el broker lo clasifica como asteroide con p >= 0.9."""
    if clase_stamp == "asteroid" or n_det >= 3:
        return "real"
    if n_det == 1 and rb_primera is not None and rb_primera < 0.25:
        return "falso"
    return None


def cargar_vision(s: Session):
    """Devuelve ids, X (N,3,63,63), y (0 falso, 1 real), rb (puntaje del survey)."""
    objs = s.scalars(select(AstroObject).order_by(AstroObject.id)).all()
    ast = set(s.scalars(
        select(BrokerClassification.object_id).join(ClassLabel, ClassLabel.id == BrokerClassification.class_id)
        .where(BrokerClassification.classifier.like("stamp_classifier%"),
               ClassLabel.name == "asteroid", BrokerClassification.ranking == 1,
               BrokerClassification.probability >= 0.9)).all())
    ids, X, y, rb = [], [], [], []
    for o in objs:
        prim = s.scalar(select(Detection.broker_rb).where(Detection.object_id == o.id)
                        .order_by(Detection.mjd).limit(1))
        et = etiqueta_vision(o.n_det, prim, "asteroid" if o.id in ast else None)
        if et is None:
            continue
        t = tripleta(s, o.id)
        if t is None:
            continue
        ids.append(o.id)
        X.append(t)
        y.append(1 if et == "real" else 0)
        rb.append(prim if prim is not None else np.nan)
    return np.array(ids), np.stack(X), np.array(y), np.array(rb, dtype=np.float32)


def particion(y: np.ndarray, semilla: int = 7, frac=(0.7, 0.15, 0.15)) -> np.ndarray:
    """Partición estratificada y reproducible: 0 train, 1 val, 2 test."""
    rng = np.random.default_rng(semilla)
    out = np.zeros(len(y), dtype=int)
    for c in np.unique(y):
        idx = rng.permutation(np.where(y == c)[0])
        n1, n2 = int(frac[0] * len(idx)), int((frac[0] + frac[1]) * len(idx))
        out[idx[n1:n2]] = 1
        out[idx[n2:]] = 2
    return out


def guardar_particion(s: Session, tarea: str, ids, parts, etiquetas) -> None:
    s.query(DatasetSplit).filter(DatasetSplit.task == tarea).delete()
    nombre = ("train", "val", "test")
    for i, p, e in zip(ids, parts, etiquetas, strict=True):
        s.add(DatasetSplit(object_id=int(i), task=tarea, split=nombre[int(p)], label=str(e)))
    s.flush()
