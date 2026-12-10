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
# Geometría de los recortes por survey: (lado en píxeles, centrar). ZTF: 63×63 a 1″/px.
# Rubin: 31×31 a 0.2″/px (a veces 30×30); se centra en un lienzo de 31×31.
GEOMETRIA = {1: (LADO, False), 2: (31, True)}


def leer_fits(blob: bytes) -> np.ndarray:
    raw = gzip.decompress(blob) if blob[:2] == b"\x1f\x8b" else blob
    with fits.open(io.BytesIO(raw)) as h:
        a = np.array(h[0].data, dtype=np.float32)
    return a


def centrar_en_lienzo(a: np.ndarray, lado: int) -> np.ndarray:
    """Recorta o rellena con ceros alrededor del centro hasta lado×lado."""
    h, w = a.shape
    out = np.zeros((lado, lado), np.float32)
    sy, sx = max(0, (h - lado) // 2), max(0, (w - lado) // 2)
    dy, dx = max(0, (lado - h) // 2), max(0, (lado - w) // 2)
    hh, ww = min(h, lado), min(w, lado)
    out[dy:dy + hh, dx:dx + ww] = a[sy:sy + hh, sx:sx + ww]
    return out


def normalizar(a: np.ndarray, lado: int | None = LADO, centrar: bool = False) -> np.ndarray:
    a = np.nan_to_num(a, nan=0.0, posinf=0.0, neginf=0.0)
    a = a - np.median(a)
    e = np.percentile(np.abs(a), 99) + 1e-6
    out = np.clip(a / e, -3, 3) / 3.0
    if lado is not None and out.shape != (lado, lado):
        if centrar:
            out = centrar_en_lienzo(out, lado)
        else:  # comportamiento original de ZTF (recortes incompletos en el borde del detector)
            lienzo = np.zeros((lado, lado), np.float32)
            h, w = min(lado, out.shape[0]), min(lado, out.shape[1])
            lienzo[:h, :w] = out[:h, :w]
            out = lienzo
    return out.astype(np.float32)


def tripleta(s: Session, object_id: int, survey_id: int = 1) -> np.ndarray | None:
    """(3, lado, lado) con ciencia, plantilla y diferencia de la detección de referencia."""
    filas = s.execute(
        select(Stamp.kind, Stamp.fits_gz).join(Detection, Detection.id == Stamp.detection_id)
        .where(Detection.object_id == object_id)).all()
    d = {k: b for k, b in filas}
    if not all(k in d for k in KINDS):
        return None
    lado, centrar = GEOMETRIA.get(survey_id, GEOMETRIA[1])
    return np.stack([normalizar(leer_fits(d[k]), lado, centrar) for k in KINDS])


def etiqueta_vision(n_det: int, rb_primera: float | None, clase_stamp: str | None) -> str | None:
    """Etiqueta real/falso (débil, ver docs): falso = una detección con rb < 0.25; real = persiste
    (>= 3 detecciones) o el broker lo clasifica como asteroide con p >= 0.9."""
    if clase_stamp == "asteroid" or n_det >= 3:
        return "real"
    if n_det == 1 and rb_primera is not None and rb_primera < 0.25:
        return "falso"
    return None


CLASIFICADOR_RUBIN = "stamp_classifier_rubin_beta_20260421"


def etiqueta_vision_rubin(n_det: int, clase: str | None, p: float | None) -> str | None:
    """Etiqueta real/falso en Rubin (débil, ver rubin.py): ninguna alerta publicada se dispara con reliability < 0.5,
    así que «falso» = UNA detección que el clasificador de ALeRCE para Rubin llama «bogus» con p >= 0.9;
    «real» = asteroide (p >= 0.9) o persiste (>= 3 detecciones) sin que ALeRCE lo llame «bogus»."""
    if clase == "asteroid" and (p or 0) >= 0.9:
        return "real"
    if n_det >= 3 and clase != "bogus":
        return "real"
    if n_det == 1 and clase == "bogus" and (p or 0) >= 0.9:
        return "falso"
    return None


def cargar_vision(s: Session, survey_id: int = 1):
    """Devuelve ids, X (N,3,lado,lado), y (0 falso, 1 real), rb (puntaje real/falso del survey).
    Cada survey por separado: sus recortes tienen otra escala y otro tamaño."""
    objs = s.scalars(select(AstroObject).where(AstroObject.survey_id == survey_id).order_by(AstroObject.id)).all()
    ast = set(s.scalars(
        select(BrokerClassification.object_id).join(ClassLabel, ClassLabel.id == BrokerClassification.class_id)
        .where(BrokerClassification.classifier.like("stamp_classifier%"),
               ClassLabel.name == "asteroid", BrokerClassification.ranking == 1,
               BrokerClassification.probability >= 0.9)).all())
    clase_rubin = {r[0]: (r[1], float(r[2])) for r in s.execute(
        select(BrokerClassification.object_id, ClassLabel.name, BrokerClassification.probability)
        .join(ClassLabel, ClassLabel.id == BrokerClassification.class_id)
        .where(BrokerClassification.classifier == CLASIFICADOR_RUBIN, BrokerClassification.ranking == 1))} \
        if survey_id == 2 else {}
    ids, X, y, rb = [], [], [], []
    for o in objs:
        prim = s.scalar(select(Detection.broker_rb).where(Detection.object_id == o.id)
                        .order_by(Detection.mjd).limit(1))
        if survey_id == 2:
            et = etiqueta_vision_rubin(o.n_det, *clase_rubin.get(o.id, (None, None)))
        else:
            et = etiqueta_vision(o.n_det, prim, "asteroid" if o.id in ast else None)
        if et is None:
            continue
        t = tripleta(s, o.id, survey_id)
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
