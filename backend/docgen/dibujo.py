"""Primitivas para dibujar diagramas (cajas, flechas, secuencia, estados) con matplotlib."""
from __future__ import annotations

import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

SALIDA = Path(__file__).resolve().parents[2] / "docs" / "generado" / "diagramas"
ESTILOS = {  # relleno, borde, texto
    "persona": ("#1f4e79", "#1f4e79", "white"), "sistema": ("#2b6cb0", "#1f4e79", "white"),
    "contenedor": ("#dbe8f7", "#2b6cb0", "#10263f"), "componente": ("#eef4fb", "#2b6cb0", "#10263f"),
    "externo": ("#e5e7eb", "#6b7280", "#1f2937"), "datos": ("#fff4d6", "#a16207", "#3b2a04"),
    "neutro": ("#ffffff", "#374151", "#111827"), "acento": ("#d6ecf9", "#0a5c9e", "#04263f"),
}


def lienzo(w=6.0, h=4.2, titulo=None):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100); ax.axis("off")
    if titulo:
        ax.set_title(titulo, fontsize=8.5, fontweight="bold", color="#111827", pad=8)  # fuera del dibujo: nunca se encima
    return fig, ax


def caja(ax, x, y, w, h, texto, estilo="componente", tam=6.6, sub=None):
    f, b, t = ESTILOS[estilo]
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.25,rounding_size=1.2", fc=f, ec=b, lw=1.0))
    ancho = max(7, int(w * 0.9 * 6.6 / tam))  # caracteres por línea que caben dentro de la caja
    cuerpo = "\n".join(textwrap.wrap(texto, ancho, break_long_words=False))
    if sub:
        cuerpo += "\n" + "\n".join(textwrap.wrap(f"[{sub}]", ancho, break_long_words=False))
    ax.text(x + w / 2, y + h / 2, cuerpo, ha="center", va="center", fontsize=tam, color=t, linespacing=1.15)
    return (x, y, w, h)


def _borde(c, hacia):
    x, y, w, h = c
    cx, cy = x + w / 2, y + h / 2
    tx, ty = hacia
    dx, dy = tx - cx, ty - cy
    if abs(dx) * h > abs(dy) * w:
        s = (w / 2) / abs(dx) if dx else 0
    else:
        s = (h / 2) / abs(dy) if dy else 0
    return cx + dx * s, cy + dy * s


def flecha(ax, a, b, texto="", estilo="-|>", curva=0.0, tam=5.6, color="#374151", ls="-", ancho=22):
    ca = (a[0] + a[2] / 2, a[1] + a[3] / 2); cb = (b[0] + b[2] / 2, b[1] + b[3] / 2)
    p, q = _borde(a, cb), _borde(b, ca)
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=estilo, mutation_scale=8, lw=0.9, color=color, ls=ls,
                                 connectionstyle=f"arc3,rad={curva}"))
    if texto:
        mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        ax.text(mx, my + 1.2, "\n".join(textwrap.wrap(texto, ancho)), ha="center", va="bottom", fontsize=tam,
                color="#1f2937", bbox=dict(fc="white", ec="none", pad=0.4, alpha=0.9))


def guardar(fig, nombre):
    SALIDA.mkdir(parents=True, exist_ok=True)
    fig.savefig(SALIDA / f"{nombre}.png", dpi=220, bbox_inches="tight", facecolor="white")
    fig.savefig(SALIDA / f"{nombre}.svg", bbox_inches="tight", facecolor="white")
    plt.close(fig)


def secuencia(nombre, titulo, participantes, mensajes, w=6.0):
    n = len(participantes)
    h = 1.6 + 0.42 * len(mensajes)
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, n); ax.set_ylim(-len(mensajes) - 1.2, 1.2); ax.axis("off")
    ax.text(n / 2, 1.15, titulo, ha="center", fontsize=8.5, fontweight="bold")
    xs = [i + 0.5 for i in range(n)]
    for x, p in zip(xs, participantes, strict=True):
        ax.add_patch(FancyBboxPatch((x - 0.42, 0.1), 0.84, 0.55, boxstyle="round,pad=0.02", fc="#dbe8f7", ec="#2b6cb0"))
        ax.text(x, 0.375, "\n".join(textwrap.wrap(p.replace("/", "/ "), 16)).replace("/ ", "/"), ha="center", va="center", fontsize=5.8)
        ax.plot([x, x], [0.1, -len(mensajes) - 0.8], color="#9ca3af", lw=0.7, ls=(0, (3, 3)))
    for k, (a, b, txt) in enumerate(mensajes):
        y = -k - 0.6
        x0, x1 = xs[a], xs[b]
        if a == b:
            ax.add_patch(FancyArrowPatch((x0, y), (x0 + 0.25, y - 0.2), arrowstyle="-|>", mutation_scale=7,
                                         connectionstyle="arc3,rad=-1.2", lw=0.8, color="#374151"))
            ax.text(x0 + 0.3, y, txt, fontsize=5.6, va="center")
        else:
            ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>", mutation_scale=7, lw=0.9, color="#374151"))
            ax.text((x0 + x1) / 2, y + 0.07, txt, fontsize=5.6, ha="center", va="bottom")
    guardar(fig, nombre)
