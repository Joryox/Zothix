import numpy as np

from sothix.services.ia.curvas import caracteristicas
from sothix.services.ia.datos import etiqueta_vision, normalizar, particion


def test_normalizar_forma_y_rango():
    a = np.random.default_rng(0).normal(size=(63, 63)).astype("float32")
    a[0, 0] = np.nan
    n = normalizar(a)
    assert n.shape == (63, 63) and np.isfinite(n).all() and abs(n).max() <= 1.0


def test_etiquetas_debiles_documentadas():
    assert etiqueta_vision(1, 0.1, None) == "falso"
    assert etiqueta_vision(1, 0.9, None) is None  # ambigua: no se usa
    assert etiqueta_vision(5, 0.1, None) == "real"
    assert etiqueta_vision(1, 0.9, "asteroid") == "real"


def test_particion_estratificada_y_reproducible():
    y = np.array([0] * 100 + [1] * 200)
    p1, p2 = particion(y), particion(y)
    assert (p1 == p2).all()
    for c in (0, 1):
        for k in (0, 1, 2):
            assert ((y == c) & (p1 == k)).sum() > 0
    assert set(np.unique(p1)) == {0, 1, 2}


def test_caracteristicas_encuentran_el_periodo():
    t = np.sort(np.random.default_rng(2).uniform(0, 120, 150))
    mag = 15 + 0.5 * np.sin(2 * np.pi * t / 0.6) + np.random.default_rng(3).normal(0, 0.02, 150)
    f = caracteristicas(t, mag, np.full(150, 0.02), np.full(150, 1))
    from sothix.services.ia.curvas import NOMBRES
    assert abs(f[NOMBRES.index("ls_periodo")] - 0.6) < 0.02
    assert f[NOMBRES.index("amplitud")] > 0.6
