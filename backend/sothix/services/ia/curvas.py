"""Parte C · Machine learning: clasificación de curvas de luz y detección de anomalías.

Etiquetas: clase de mayor probabilidad del clasificador de curvas de luz del broker (lc_classifier).
Por eso el modelo es un «estudiante» que aproxima al del broker; ver limitaciones en la documentación.
"""
from __future__ import annotations

import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from astropy.timeseries import LombScargle
from scipy.stats import kurtosis, skew
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sqlalchemy import select

from sothix.core.config import RAIZ, get_settings
from sothix.core.db import session
from sothix.models import (
    BrokerClassification,
    ClassLabel,
    DatasetSplit,
    Detection,
    MLModel,
    Prediction,
)

SALIDA = RAIZ / "modelos" / "resultados"
NOMBRES = ["n_det", "span_d", "mag_media", "mag_std", "amplitud", "asimetria", "curtosis", "mad",
           "pendiente", "von_neumann", "frac_subidas", "pico_rel", "chi_ruido", "ls_periodo",
           "ls_potencia", "color_gr", "n_bandas", "error_mediano"]


def caracteristicas(mjd, mag, err, banda) -> np.ndarray | None:
    ok = np.isfinite(mag) & np.isfinite(mjd)
    mjd, mag, err, banda = mjd[ok], mag[ok], np.nan_to_num(err[ok], nan=0.1), banda[ok]
    if len(mag) < 8:
        return None
    dom = np.bincount(banda.astype(int)).argmax()
    m = banda == dom
    t, y, e = mjd[m], mag[m], err[m]
    if len(y) < 8:
        t, y, e = mjd, mag, err
    o = np.argsort(t)
    t, y, e = t[o], y[o], e[o]
    span = max(t[-1] - t[0], 1e-3)
    amp = np.percentile(y, 95) - np.percentile(y, 5)
    mad = np.median(np.abs(y - np.median(y)))
    pend = np.polyfit(t - t[0], y, 1)[0]
    eta = np.sum(np.diff(y) ** 2) / ((len(y) - 1) * (np.var(y) + 1e-9))
    frac_sub = np.mean(np.diff(y) < 0)  # menor magnitud = más brillante
    pico = (t[np.argmin(y)] - t[0]) / span
    chi = np.std(y) / (np.median(e) + 1e-3)
    try:
        frec = np.linspace(1 / min(span, 400), 5, 3000)
        pot = LombScargle(t, y, e + 1e-3).power(frec)
        per, potm = 1 / frec[np.argmax(pot)], float(pot.max())
    except Exception:
        per, potm = 0.0, 0.0
    color = np.nan
    g, r = mag[banda == 1], mag[banda == 2]
    if len(g) >= 3 and len(r) >= 3:
        color = float(np.mean(g) - np.mean(r))
    v = [len(mag), span, np.mean(y), np.std(y), amp, skew(y), kurtosis(y), mad, pend, eta,
         frac_sub, pico, chi, per, potm, color, len(np.unique(banda)), np.median(e)]
    return np.array(v, dtype=np.float64)


def cargar(s):
    """ids, X, clases (lc_classifier rank 1) para objetos con curva suficiente."""
    clases = {r[0]: r[1] for r in s.execute(
        select(BrokerClassification.object_id, ClassLabel.name)
        .join(ClassLabel, ClassLabel.id == BrokerClassification.class_id)
        .where(BrokerClassification.classifier == "lc_classifier", BrokerClassification.ranking == 1,
               BrokerClassification.probability >= 0.5))}
    ids, X, y = [], [], []
    for oid, cl in clases.items():
        d = s.execute(select(Detection.mjd, Detection.mag, Detection.mag_err, Detection.band_id)
                      .where(Detection.object_id == oid)).all()
        if len(d) < 20:
            continue
        a = np.array([[float(x) if x is not None else np.nan for x in fila] for fila in d])
        f = caracteristicas(a[:, 0], a[:, 1], a[:, 2], a[:, 3])
        if f is None:
            continue
        ids.append(oid); X.append(f); y.append(cl)
    return np.array(ids), np.array(X), np.array(y)


def imputar(X, med=None):
    med = np.nanmedian(X, axis=0) if med is None else med
    out = np.where(np.isfinite(X), X, med)
    return out, med


def met(y, p, clases) -> dict:
    cm = confusion_matrix(y, p, labels=clases)
    return dict(exactitud=float(accuracy_score(y, p)), f1_macro=float(f1_score(y, p, average="macro")),
                matriz=cm.tolist(), clases=list(clases), n=int(len(y)))


def correr() -> dict:
    SALIDA.mkdir(parents=True, exist_ok=True)
    with session() as s:
        ids, X, y = cargar(s)
    cnt = {c: int((y == c).sum()) for c in np.unique(y)}
    ok_cl = [c for c, n in cnt.items() if n >= 10]
    m = np.isin(y, ok_cl)
    ids, X, y = ids[m], X[m], y[m]
    clases = sorted(ok_cl)
    i_tr, i_tmp = train_test_split(np.arange(len(y)), test_size=0.30, stratify=y, random_state=7)
    i_va, i_te = train_test_split(i_tmp, test_size=0.50, stratify=y[i_tmp], random_state=7)
    Xi, med = imputar(X)
    res: dict = dict(n=int(len(y)), por_clase={c: int((y == c).sum()) for c in clases},
                     por_particion=dict(train=len(i_tr), val=len(i_va), test=len(i_te)))
    base = DummyClassifier(strategy="most_frequent").fit(Xi[i_tr], y[i_tr])
    res["mayoritaria"] = met(y[i_te], base.predict(Xi[i_te]), clases)
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=3000, class_weight="balanced")).fit(
        Xi[i_tr], y[i_tr])
    res["logistica"] = met(y[i_te], lr.predict(Xi[i_te]), clases)
    rf = RandomForestClassifier(n_estimators=400, min_samples_leaf=2, class_weight="balanced", random_state=7,
                                n_jobs=4).fit(Xi[i_tr], y[i_tr])
    res["random_forest"] = met(y[i_te], rf.predict(Xi[i_te]), clases)
    # Selección del modelo principal con VALIDACIÓN (la prueba solo se usa para reportar).
    res["validacion"] = {
        "curvas_mayoritaria": float(f1_score(y[i_va], base.predict(Xi[i_va]), average="macro")),
        "curvas_logistica": float(f1_score(y[i_va], lr.predict(Xi[i_va]), average="macro")),
        "curvas_random_forest": float(f1_score(y[i_va], rf.predict(Xi[i_va]), average="macro")),
    }
    elegido = max(("curvas_logistica", "curvas_random_forest"), key=lambda k: res["validacion"][k])
    res["principal"] = elegido
    modelo = lr if elegido == "curvas_logistica" else rf
    res["principal_metricas"] = res["logistica"] if elegido == "curvas_logistica" else res["random_forest"]
    imp = permutation_importance(modelo, Xi[i_te], y[i_te], n_repeats=15, random_state=7, n_jobs=4,
                                 scoring="f1_macro")
    orden = np.argsort(imp.importances_mean)[::-1]
    res["importancia"] = [dict(variable=NOMBRES[i], media=float(imp.importances_mean[i]),
                               desv=float(imp.importances_std[i])) for i in orden]
    # Gráficas
    cm = np.array(res["principal_metricas"]["matriz"])
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    ax.imshow(cm, cmap="Blues")
    ax.set_xticks(range(len(clases)), clases, rotation=45, ha="right", fontsize=8)
    ax.set_yticks(range(len(clases)), clases, fontsize=8)
    for (i, j), v in np.ndenumerate(cm):
        ax.text(j, i, v, ha="center", va="center", fontsize=8)
    ax.set_xlabel("predicha"); ax.set_ylabel("real (según el broker)")
    fig.tight_layout(); fig.savefig(SALIDA / "curvas_matriz_confusion.png", dpi=160); plt.close(fig)
    fig, ax = plt.subplots(figsize=(5.4, 3.6))
    top = orden[:10][::-1]
    ax.barh([NOMBRES[i] for i in top], imp.importances_mean[top], xerr=imp.importances_std[top])
    ax.set_xlabel("caída de F1 al barajar la variable (prueba)")
    fig.tight_layout(); fig.savefig(SALIDA / "curvas_importancia.png", dpi=160); plt.close(fig)

    # Anomalías, protocolo de clases retenidas: se entrena solo con «lo normal» y se mide si
    # detecta como raras las clases que el modelo nunca vio.
    transit = [c for c in clases if c in ("SNIa", "SNII")] or sorted(clases, key=lambda c: cnt[c])[:2]
    if len(clases) >= 4:
        normal = ~np.isin(y, transit)
        sc = StandardScaler().fit(Xi[normal])
        iso = IsolationForest(n_estimators=300, random_state=7, contamination="auto").fit(sc.transform(Xi[normal]))
        puntaje = -iso.score_samples(sc.transform(Xi))
        es_raro = np.isin(y, transit).astype(int)
        res["anomalias_clases_retenidas"] = dict(
            auc=float(roc_auc_score(es_raro, puntaje)), clases_retenidas=transit,
            n_raros=int(es_raro.sum()), n_normales=int((1 - es_raro).sum()))
    sc = StandardScaler().fit(Xi)
    iso = IsolationForest(n_estimators=300, random_state=7).fit(sc.transform(Xi))
    anom = -iso.score_samples(sc.transform(Xi))
    anom_n = (anom - anom.min()) / (anom.max() - anom.min() + 1e-9)
    p_rf = modelo.predict_proba(Xi)
    tr = ["train"] * len(y)
    for i in i_va:
        tr[i] = "val"
    for i in i_te:
        tr[i] = "test"
    joblib.dump(dict(modelo=modelo, principal=elegido, rf=rf, lr=lr, med=med, iso=iso, sc=sc, nombres=NOMBRES, clases=clases,
                     anom_min=float(anom.min()), anom_max=float(anom.max())),
                get_settings().models_path / "curvas_rf_iso.joblib")
    with session() as s:
        s.query(DatasetSplit).filter(DatasetSplit.task == "curvas").delete()
        for oid, sp, cl in zip(ids, tr, y, strict=True):
            s.add(DatasetSplit(object_id=int(oid), task="curvas", split=sp, label=str(cl)))
        viejos = s.scalars(select(MLModel.id).where(MLModel.task.in_(("curvas", "anomalias")))).all()
        if viejos:
            s.query(Prediction).filter(Prediction.model_id.in_(viejos)).delete(synchronize_session=False)
            s.query(MLModel).filter(MLModel.id.in_(viejos)).delete(synchronize_session=False)
        mods = {}
        for nombre, task, base_, mt in (
                ("curvas_mayoritaria", "curvas", True, res["mayoritaria"]),
                ("curvas_logistica", "curvas", False, res["logistica"]),
                ("curvas_random_forest", "curvas", False, res["random_forest"]),
                ("anomalias_isolation_forest", "anomalias", False, res.get("anomalias_clases_retenidas", {}))):
            mt = dict(mt, val_f1_macro=res["validacion"].get(nombre))
            mm = MLModel(name=nombre, version="2.0", task=task, is_baseline=base_, metrics=mt,
                         params=dict(semilla=7, particion="70/15/15 estratificada",
                                     principal=(nombre == elegido or task == "anomalias")))
            s.add(mm); s.flush(); mods[nombre] = mm.id
        for k, oid in enumerate(ids):
            j = int(np.argmax(p_rf[k]))
            s.add(Prediction(object_id=int(oid), model_id=mods[elegido],
                             label=str(modelo.classes_[j]), score=float(p_rf[k][j])))
            s.add(Prediction(object_id=int(oid), model_id=mods["anomalias_isolation_forest"],
                             label=None, score=float(anom_n[k])))
    (SALIDA / "curvas_metricas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    return res


if __name__ == "__main__":
    r = correr()
    for k in ("mayoritaria", "logistica", "random_forest"):
        print(k, "prueba", round(r[k]["exactitud"], 3), round(r[k]["f1_macro"], 3))
    print("validación:", {k: round(v, 3) for k, v in r["validacion"].items()}, "→ principal:", r["principal"])
    print("anomalías:", r.get("anomalias_clases_retenidas"))
