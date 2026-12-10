"""Visión en Rubin: ¿sirve tal cual la red entrenada con ZTF? (cambio de dominio) y reentrenamiento.

Etiquetas débiles (ver datos.etiqueta_vision_rubin): ninguna alerta publicada de Rubin se dispara con reliability < 0.5,
así que «falso» = una sola detección que el clasificador de ALeRCE para Rubin llama «bogus» (p ≥ 0.9) y
«real» = asteroide (p ≥ 0.9) o persiste (≥ 3 detecciones) sin que ALeRCE lo llame «bogus».
Candidatos (el principal se elige con VALIDACIÓN; la prueba solo se reporta):
- rubin_vision_regla_rel: la «reliability» de Rubin (línea base justa: aquí no interviene en la etiqueta).
- rubin_vision_logistica: regresión logística sobre los 15×15 píxeles centrales de la diferencia.
- rubin_vision_cnn_ztf: la red de ZTF sin tocar (mide el cambio de dominio).
- rubin_vision_cnn: la misma arquitectura entrenada desde cero con Rubin.
- rubin_vision_cnn_ajustada: la red de ZTF ajustada con Rubin (aprendizaje por transferencia).
"""
from __future__ import annotations

import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sqlalchemy import select

from sothix.core.config import get_settings
from sothix.core.db import session
from sothix.models import AstroObject, MLModel, Prediction
from sothix.services.ia.datos import cargar_vision, guardar_particion, particion, tripleta
from sothix.services.ia.vision import SALIDA, Red, cargar_red, entrenar_red, figura_gradcam, metricas, prob

SURVEY = 2
TAREA = "vision_rubin"
ARTEFACTO = "vision_rubin.joblib"
PESOS = "vision_rubin_cnn.pt"
NOMBRES = ("rubin_vision_regla_rel", "rubin_vision_logistica", "rubin_vision_cnn_ztf", "rubin_vision_cnn",
           "rubin_vision_cnn_ajustada")


def _centro(A: np.ndarray) -> np.ndarray:
    return A[:, 2, 8:23, 8:23].reshape(len(A), -1)


def correr() -> dict:
    import time
    t0 = time.monotonic()
    SALIDA.mkdir(parents=True, exist_ok=True)
    with session() as s:
        ids, X, y, rel = cargar_vision(s, SURVEY)
        parts = particion(y)
        guardar_particion(s, TAREA, ids, parts, ["real" if v else "falso" for v in y])
    tr, va, te = parts == 0, parts == 1, parts == 2
    res: dict = dict(n=int(len(y)), reales=int(y.sum()), falsos=int((1 - y).sum()), lado=int(X.shape[-1]),
                     por_particion={k: int(m.sum()) for k, m in zip(("train", "val", "test"), (tr, va, te), strict=True)})
    relf = np.nan_to_num(rel, nan=0.0)
    p: dict[str, np.ndarray] = {"rubin_vision_regla_rel": relf}
    lr = LogisticRegression(max_iter=2000, class_weight="balanced", C=0.5).fit(_centro(X[tr]), y[tr])
    p["rubin_vision_logistica"] = lr.predict_proba(_centro(X))[:, 1]
    red_ztf = cargar_red()
    p["rubin_vision_cnn_ztf"] = prob(red_ztf, X)
    red_cero, hist_cero = entrenar_red(X[tr], y[tr], X[va], y[va], epocas=40)
    p["rubin_vision_cnn"] = prob(red_cero, X)
    inicial = {k: v.clone() for k, v in red_ztf.state_dict().items()}
    red_aj, hist_aj = entrenar_red(X[tr], y[tr], X[va], y[va], epocas=30, inicial=inicial, lr=5e-4)
    p["rubin_vision_cnn_ajustada"] = prob(red_aj, X)
    res["prueba"] = {k: metricas(y[te], v[te]) for k, v in p.items()}
    res["validacion"] = {k: float(roc_auc_score(y[va], v[va])) for k, v in p.items()}
    res["historial"] = dict(desde_cero=hist_cero, ajustada=hist_aj)
    elegibles = ("rubin_vision_logistica", "rubin_vision_cnn_ztf", "rubin_vision_cnn", "rubin_vision_cnn_ajustada")
    elegido = max(elegibles, key=lambda k: res["validacion"][k])
    res["principal"] = elegido
    res["cambio_de_dominio"] = dict(
        auc_red_ztf_en_ztf=_auc_ztf(), auc_red_ztf_en_rubin=res["prueba"]["rubin_vision_cnn_ztf"]["auc_roc"],
        auc_reentrenada=res["prueba"][elegido]["auc_roc"])
    redes = {"rubin_vision_cnn_ztf": red_ztf, "rubin_vision_cnn": red_cero, "rubin_vision_cnn_ajustada": red_aj}
    if elegido in redes:
        torch.save(redes[elegido].state_dict(), get_settings().models_path / PESOS)
        joblib.dump(dict(tipo="cnn", nombre=elegido), get_settings().models_path / ARTEFACTO)
        figura_gradcam(redes[elegido], X[te], y[te], p[elegido][te], ids[te], SALIDA / "rubin_gradcam.png",
                       "Grad-CAM en recortes de Rubin (arriba: diferencia; abajo: atención)")
    else:
        joblib.dump(dict(tipo="logistica", nombre=elegido, modelo=lr), get_settings().models_path / ARTEFACTO)
    err = np.where(te & ((p[elegido] >= 0.5) != (y == 1)))[0]
    res["errores_prueba"] = [dict(object_id=int(ids[i]), etiqueta="real" if y[i] else "falso",
                                  p_real=float(p[elegido][i]), reliability=float(relf[i])) for i in err]
    _figura_comparacion(res)
    with session() as s:
        viejos = s.scalars(select(MLModel.id).where(MLModel.task == TAREA)).all()
        if viejos:
            s.query(Prediction).filter(Prediction.model_id.in_(viejos)).delete(synchronize_session=False)
            s.query(MLModel).filter(MLModel.id.in_(viejos)).delete(synchronize_session=False)
        mod_id = None
        for nombre in NOMBRES:
            m = MLModel(name=nombre, version="3.1", task=TAREA, is_baseline=nombre in ("rubin_vision_regla_rel",
                                                                                      "rubin_vision_cnn_ztf"),
                        metrics=dict(res["prueba"][nombre], val_auc=res["validacion"][nombre]),
                        params=dict(semilla=7, particion="70/15/15 estratificada por objeto", survey="Rubin (LSST)",
                                    lado=res["lado"], prevalencia_real=float(y.mean()), principal=(nombre == elegido)))
            s.add(m)
            s.flush()
            if nombre == elegido:
                mod_id = m.id
        n_pred = predecir_todos(s, mod_id)
        res["predicciones_guardadas"] = n_pred
    res["segundos_entrenamiento"] = round(time.monotonic() - t0, 1)  # medido, para reportar el costo real
    (SALIDA / "vision_rubin_metricas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    return res


def _auc_ztf() -> float | None:
    f = SALIDA / "vision_metricas.json"
    return json.loads(f.read_text())["cnn"]["auc_roc"] if f.exists() else None


def _figura_comparacion(res: dict) -> None:
    etiquetas = {"rubin_vision_regla_rel": "reliability\n(Rubin)", "rubin_vision_logistica": "logística",
                 "rubin_vision_cnn_ztf": "red de ZTF\nsin reentrenar", "rubin_vision_cnn": "red desde\ncero",
                 "rubin_vision_cnn_ajustada": "red de ZTF\najustada"}
    fig, ax = plt.subplots(figsize=(6.2, 3.2))
    ks = list(etiquetas)
    vals = [res["prueba"][k]["auc_roc"] for k in ks]
    barras = ax.bar([etiquetas[k] for k in ks], vals, color=["#9aa4b2" if k != res["principal"] else "#2f6fb0" for k in ks])
    for b, v in zip(barras, vals, strict=True):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.3f}", ha="center", fontsize=8)
    ax.set_ylim(0, 1.08)
    ax.set_ylabel("AUC-ROC en prueba (Rubin)")
    ax.tick_params(axis="x", labelsize=8)
    fig.tight_layout()
    fig.savefig(SALIDA / "rubin_comparacion.png", dpi=160)
    plt.close(fig)


# ---------- uso en línea ----------
_MODELO: dict | None = None


def cargar() -> dict:
    """Artefacto del modelo principal de Rubin (se carga una vez por proceso)."""
    global _MODELO
    if _MODELO is None:
        art = joblib.load(get_settings().models_path / ARTEFACTO)
        if art["tipo"] == "cnn":
            r = Red()
            r.load_state_dict(torch.load(get_settings().models_path / PESOS, map_location="cpu"))
            art["red"] = r.eval()
        _MODELO = art
    return _MODELO


def p_real(x: np.ndarray) -> float:
    art = cargar()
    if art["tipo"] == "cnn":
        with torch.no_grad():
            return float(torch.sigmoid(art["red"](torch.tensor(x[None]))).item())
    return float(art["modelo"].predict_proba(_centro(x[None]))[0, 1])


def red() -> Red | None:
    art = cargar()
    return art.get("red")


def predecir_todos(s, model_id: int | None) -> int:
    """Predicción del modelo principal para TODOS los objetos de Rubin con recortes (con o sin etiqueta)."""
    global _MODELO
    _MODELO = None
    if model_id is None:
        return 0
    ids = s.scalars(select(AstroObject.id).where(AstroObject.survey_id == SURVEY).order_by(AstroObject.id)).all()
    n = 0
    for oid in ids:
        x = tripleta(s, oid, SURVEY)
        if x is None:
            continue
        pr = p_real(x)
        s.add(Prediction(object_id=int(oid), model_id=model_id, label="real" if pr >= 0.5 else "falso", score=pr))
        n += 1
    s.flush()
    return n


if __name__ == "__main__":
    r = correr()
    for k, m in r["prueba"].items():
        print(k, {a: round(b, 3) for a, b in m.items() if isinstance(b, float)})
    print("validación:", {k: round(x, 3) for k, x in r["validacion"].items()}, "→ principal:", r["principal"])
    print("cambio de dominio:", r["cambio_de_dominio"], "predicciones:", r["predicciones_guardadas"])
