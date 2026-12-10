"""Parte B · Visión por computadora: real vs. falso en recortes (ciencia, plantilla, diferencia).

Modelos: (1) regla con el puntaje del survey, (2) regresión logística sobre píxeles, (3) CNN pequeña.
Explicación visual con Grad-CAM. Métricas medidas sobre el conjunto de prueba.
"""
from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from torch import nn

from sothix.core.config import RAIZ, get_settings
from sothix.core.db import session
from sothix.models import MLModel, Prediction
from sothix.services.ia.datos import cargar_vision, guardar_particion, particion

torch.set_num_threads(4)
SALIDA = RAIZ / "modelos" / "resultados"


class Red(nn.Module):
    def __init__(self) -> None:
        super().__init__()
        def bloque(i, o):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.BatchNorm2d(o), nn.ReLU(),
                                 nn.MaxPool2d(2))
        self.c1, self.c2, self.c3 = bloque(3, 16), bloque(16, 32), bloque(32, 64)
        self.c4 = nn.Sequential(nn.Conv2d(64, 64, 3, padding=1), nn.BatchNorm2d(64), nn.ReLU())
        self.fc = nn.Sequential(nn.Dropout(0.3), nn.Linear(64, 1))

    def forward(self, x):
        h = self.c4(self.c3(self.c2(self.c1(x))))
        self.mapas = h
        return self.fc(h.mean((2, 3))).squeeze(1)


def metricas(y, p, umbral=0.5) -> dict:
    pred = (p >= umbral).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return dict(
        exactitud=float((pred == y).mean()), precision=float(precision_score(y, pred, zero_division=0)),
        recall=float(recall_score(y, pred, zero_division=0)), f1=float(f1_score(y, pred, zero_division=0)),
        auc_roc=float(roc_auc_score(y, p)), auc_pr=float(average_precision_score(y, p)),
        matriz=[[int(tn), int(fp)], [int(fn), int(tp)]], n=int(len(y)),
    )


def aumentar(xb: torch.Tensor) -> torch.Tensor:
    if np.random.rand() < 0.5:
        xb = torch.flip(xb, [3])
    if np.random.rand() < 0.5:
        xb = torch.flip(xb, [2])
    return torch.rot90(xb, int(np.random.randint(4)), [2, 3])


def entrenar_red(Xtr, ytr, Xva, yva, epocas=40, semilla=7, inicial: dict | None = None, lr: float = 2e-3):
    """Entrena la CNN; con `inicial` parte de pesos ya entrenados (aprendizaje por transferencia)."""
    torch.manual_seed(semilla)
    np.random.seed(semilla)
    red = Red()
    if inicial is not None:
        red.load_state_dict(inicial)
    pos = ytr.mean()
    lossf = nn.BCEWithLogitsLoss(pos_weight=torch.tensor((1 - pos) / pos))
    opt = torch.optim.AdamW(red.parameters(), lr, weight_decay=1e-3)
    Xt, yt = torch.tensor(Xtr), torch.tensor(ytr, dtype=torch.float32)
    Xv = torch.tensor(Xva)
    mejor, mejor_estado, hist = -1.0, None, []
    for ep in range(epocas):
        red.train()
        perm = torch.randperm(len(Xt))
        tot = 0.0
        for i in range(0, len(Xt), 32):
            idx = perm[i:i + 32]
            opt.zero_grad()
            loss = lossf(red(aumentar(Xt[idx])), yt[idx])
            loss.backward()
            opt.step()
            tot += float(loss.detach()) * len(idx)
        red.eval()
        with torch.no_grad():
            pv = torch.sigmoid(red(Xv)).numpy()
        auc = roc_auc_score(yva, pv)
        hist.append(dict(epoca=ep + 1, perdida=tot / len(Xt), auc_val=float(auc)))
        if auc > mejor:
            mejor, mejor_estado = auc, {k: v.clone() for k, v in red.state_dict().items()}
    red.load_state_dict(mejor_estado)
    return red.eval(), hist


def prob(red, X) -> np.ndarray:
    with torch.no_grad():
        return torch.sigmoid(red(torch.tensor(X))).numpy()


def gradcam(red: Red, x: np.ndarray) -> np.ndarray:
    """Mapa 63x63 de dónde se fija la red para decir «real»."""
    xt = torch.tensor(x[None]).requires_grad_(False)
    red.zero_grad()
    h = red.c4(red.c3(red.c2(red.c1(xt))))
    h.retain_grad()
    out = red.fc(h.mean((2, 3))).squeeze(1)
    out.backward()
    w = h.grad.mean((2, 3), keepdim=True)
    cam = torch.relu((w * h).sum(1, keepdim=True))
    cam = torch.nn.functional.interpolate(cam, size=x.shape[1:], mode="bilinear", align_corners=False)
    cam = cam[0, 0].detach().numpy()
    return cam / (cam.max() + 1e-9)


def figura_gradcam(red, X, y, p, ids, ruta, titulo):
    sel = []
    for clase in (1, 0):
        for ok in (True, False):
            m = np.where((y == clase) & ((p >= 0.5) == (clase == 1)) == ok)[0]
            sel += list(m[:2])
    sel = sel[:8]
    if not sel:
        return
    fig, ax = plt.subplots(2, len(sel), figsize=(2.2 * len(sel), 4.6), squeeze=False)
    for j, i in enumerate(sel):
        ax[0, j].imshow(X[i, 2], cmap="gray")
        ax[1, j].imshow(X[i, 2], cmap="gray")
        ax[1, j].imshow(gradcam(red, X[i]), cmap="magma", alpha=0.55)
        et = "real" if y[i] else "falso"
        ax[0, j].set_title(f"{et} · p={p[i]:.2f}", fontsize=8)
        for r in (0, 1):
            ax[r, j].axis("off")
    fig.suptitle(titulo, fontsize=9)
    fig.tight_layout()
    fig.savefig(ruta, dpi=160)
    plt.close(fig)


def correr() -> dict:
    SALIDA.mkdir(parents=True, exist_ok=True)
    with session() as s:
        ids, X, y, rb = cargar_vision(s)
        parts = particion(y)
        guardar_particion(s, "vision", ids, parts, ["real" if v else "falso" for v in y])
    tr, va, te = parts == 0, parts == 1, parts == 2
    res: dict = dict(n=int(len(y)), reales=int(y.sum()), falsos=int((1 - y).sum()),
                     por_particion={k: int(m.sum()) for k, m in zip(("train", "val", "test"), (tr, va, te), strict=True)})

    # Modelo base 1: regla con el puntaje real/falso del propio survey (rb >= 0.5)
    rbf = np.nan_to_num(rb, nan=0.0)
    res["base_rb"] = metricas(y[te], rbf[te])
    # Modelo base 2: regresión logística sobre la diferencia reducida a 21x21
    def peq(A):
        return A[:, 2, 21:42, 21:42].reshape(len(A), -1)
    lr = LogisticRegression(max_iter=2000, class_weight="balanced", C=0.5).fit(peq(X[tr]), y[tr])
    p_lr = lr.predict_proba(peq(X[te]))[:, 1]
    res["base_logistica"] = metricas(y[te], p_lr)
    # Red convolucional
    red, hist = entrenar_red(X[tr], y[tr], X[va], y[va])
    p_all = prob(red, X)
    res["cnn"] = metricas(y[te], p_all[te])
    res["historial"] = hist
    # Selección con VALIDACIÓN: AUC en val de cada modelo; la prueba solo se reporta.
    p_lr_all = lr.predict_proba(peq(X))[:, 1]
    res["validacion"] = {"vision_regla_rb": float(roc_auc_score(y[va], rbf[va])),
                         "vision_logistica": float(roc_auc_score(y[va], p_lr_all[va])),
                         "vision_cnn": float(roc_auc_score(y[va], p_all[va]))}
    elegido = max(("vision_logistica", "vision_cnn"), key=lambda k: res["validacion"][k])
    res["principal"] = elegido
    p_principal = p_all if elegido == "vision_cnn" else p_lr_all
    # Dónde falla (prueba)
    err = np.where(te & ((p_all >= 0.5) != (y == 1)))[0]
    res["errores_prueba"] = [dict(object_id=int(ids[i]), etiqueta="real" if y[i] else "falso",
                                  p_real=float(p_all[i]), rb=float(rbf[i])) for i in err]
    figura_gradcam(red, X[te], y[te], p_all[te], ids[te], SALIDA / "vision_gradcam.png",
                   "Grad-CAM de la CNN sobre la imagen diferencia (arriba: recorte; abajo: atención)")
    # Curva de aprendizaje
    fig, ax = plt.subplots(figsize=(5, 3))
    ax.plot([h["epoca"] for h in hist], [h["perdida"] for h in hist], label="pérdida entrenamiento")
    ax.plot([h["epoca"] for h in hist], [h["auc_val"] for h in hist], label="AUC validación")
    ax.set_xlabel("época"); ax.legend(); fig.tight_layout()
    fig.savefig(SALIDA / "vision_curva_aprendizaje.png", dpi=160); plt.close(fig)
    torch.save(red.state_dict(), get_settings().models_path / "vision_cnn.pt")
    with session() as s:
        s.query(Prediction).filter(Prediction.model_id.in_(
            s.query(MLModel.id).filter(MLModel.name.like("vision_%")))).delete(synchronize_session=False)
        s.query(MLModel).filter(MLModel.name.like("vision_%")).delete(synchronize_session=False)
        for nombre, base, m in (("vision_regla_rb", True, res["base_rb"]),
                                ("vision_logistica", False, res["base_logistica"]),
                                ("vision_cnn", False, res["cnn"])):
            mod = MLModel(name=nombre, version="2.0", task="vision", is_baseline=base,
                          metrics=dict(m, val_auc=res["validacion"][nombre]),
                          params=dict(semilla=7, particion="70/15/15 estratificada por objeto",
                                      prevalencia_real=float(y.mean()), principal=(nombre == elegido)))
            s.add(mod)
            s.flush()
            if nombre == elegido:
                for i, pp in zip(ids, p_principal, strict=True):
                    s.add(Prediction(object_id=int(i), model_id=mod.id,
                                     label="real" if pp >= 0.5 else "falso", score=float(pp)))
    (SALIDA / "vision_metricas.json").write_text(json.dumps(res, indent=2, ensure_ascii=False))
    return res


if __name__ == "__main__":
    r = correr()
    for k in ("base_rb", "base_logistica", "cnn"):
        print(k, {a: round(b, 3) for a, b in r[k].items() if isinstance(b, float)})
    print("validación:", {k: round(x, 3) for k, x in r["validacion"].items()}, "→ principal:", r["principal"])


_RED = None


def cargar_red() -> Red:
    """Red entrenada (se carga una vez por proceso)."""
    global _RED
    if _RED is None:
        r = Red()
        r.load_state_dict(torch.load(get_settings().models_path / "vision_cnn.pt", map_location="cpu"))
        _RED = r.eval()
    return _RED
