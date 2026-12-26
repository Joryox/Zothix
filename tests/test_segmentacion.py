"""Paso 2 · Separar el cielo (sothix.services.ia.segmentacion): cuadritos, medidas, regla, modelos y métricas.

Pruebas puras: sin base de datos ni red. Las fotos «de entrenamiento» aquí son cielos simulados con un techo,
cuya respuesta correcta se conoce."""
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

from sothix.services.ia import segmentacion as sg
from sothix.services.ia import simulador
from sothix.services.ia.catalogo import desde_csv

FOTOS = Path(__file__).with_name("fotos")


def _rgb(ruta: Path) -> np.ndarray:
    img = Image.open(ruta).convert("RGB")
    img.thumbnail((1024, 1024))
    return np.asarray(img, dtype=np.float32) / 255


def _ejemplo(semilla: int, ancho=512, alto=384) -> sg.Ejemplo:
    """Un cielo simulado en color (azul muy oscuro) con un techo café con textura abajo."""
    rng = np.random.default_rng(semilla)
    sim = simulador.simular(desde_csv(), rng, ancho=ancho, alto=alto)
    gris, cielo = simulador.dibujar(sim, rng, primer_plano=True)
    rgb = np.stack([gris * 0.8, gris * 0.9, gris * 1.15], axis=-1)
    techo = ~cielo
    rgb[techo] = np.array([0.10, 0.06, 0.03]) + rng.normal(0, 0.03, (int(techo.sum()), 3))
    rgb = np.clip(rgb, 0, 1).astype(np.float32)
    return sg.Ejemplo(rgb, sg.etiquetas_desde_mascara(cielo), escena="techo", nombre=f"sim{semilla}")


def test_rejilla_y_mascaras_ida_y_vuelta():
    assert sg.rejilla(768, 1024) == (24, 32)
    assert sg.rejilla(683, 1024) == (22, 32)   # el último cuadrito queda incompleto
    m = np.zeros((683, 1024), dtype=bool)
    m[:400] = True
    bloques = sg.etiquetas_desde_mascara(m)
    assert bloques.shape == (22, 32)
    assert bloques[:12].all() and not bloques[13:].any()
    assert sg.mascara_desde_bloques(bloques, 683, 1024).shape == (683, 1024)


def test_medidas_tienen_la_forma_y_los_nombres():
    e = _ejemplo(1)
    X = sg.medidas(e.rgb)
    assert X.shape == (*e.etiquetas.shape, len(sg.MEDIDAS)) and np.isfinite(X).all()


def test_la_regla_confunde_un_techo_oscuro_con_cielo():
    """Limitación conocida de la regla escrita a mano: un techo oscuro y liso «parece» cielo de noche. Por eso se
    entrena un modelo (la prueba de abajo lo resuelve con más del 90 %)."""
    e = _ejemplo(2)
    m = sg.metricas(e.etiquetas, sg.limpiar(sg.regla(e.rgb)))
    assert m["sensibilidad"] >= 0.95 and m["exactitud"] < 0.85, m


def test_limpieza_quita_islas_y_tapa_huecos():
    p = np.zeros((10, 10))
    p[:5] = 1.0
    p[2, 4] = 0.0          # hueco de 1 cuadrito dentro del cielo
    p[8, 8] = 1.0          # isla de 1 cuadrito abajo
    cielo = sg.limpiar(p)
    assert cielo[2, 4] and not cielo[8, 8] and cielo[:5].all()


def test_metricas_con_numeros_conocidos():
    real = np.array([1, 1, 1, 0, 0, 0, 1, 0])
    pred = np.array([1, 1, 0, 0, 0, 1, 1, 0])
    m = sg.metricas(real, pred)
    assert m["matriz"] == [[3, 1], [1, 3]]
    assert m["exactitud"] == 0.75 and m["precision"] == 0.75 and m["sensibilidad"] == 0.75 and m["iou"] == 0.6


@pytest.mark.parametrize("tipo", ["regresion_logistica", "bosque_aleatorio"])
def test_modelos_aprenden_y_se_guardan_como_bytes(tipo):
    entrenamiento = [_ejemplo(s) for s in range(10, 16)]
    prueba = [_ejemplo(s) for s in range(20, 23)]
    modelo = sg.entrenar(tipo, entrenamiento)
    m = sg.evaluar(modelo, prueba)
    assert m["exactitud"] >= 0.9 and m["fotos"] == 3 and "techo" in m["por_escena"], m
    copia = sg.Modelo.desde_bytes(tipo, modelo.a_bytes())
    assert np.allclose(copia.probabilidad(prueba[0].rgb), modelo.probabilidad(prueba[0].rgb))


def test_red_convolucional_entrena_y_se_guarda():
    entrenamiento = [_ejemplo(s) for s in range(30, 34)]
    red = sg.entrenar("red_convolucional", entrenamiento, epocas=3)
    p = red.probabilidad(entrenamiento[0].rgb)
    assert p.shape == entrenamiento[0].etiquetas.shape and ((p >= 0) & (p <= 1)).all()
    copia = sg.Modelo.desde_bytes("red_convolucional", red.a_bytes())
    assert np.allclose(copia.probabilidad(entrenamiento[0].rgb), p, atol=1e-5)


def test_separar_da_mascara_y_fraccion():
    e = _ejemplo(3)
    sep = sg.separar(e.rgb)
    assert sep.mascara.shape == e.rgb.shape[:2] and 0.5 < sep.fraccion <= 1.0
    d = sep.como_dict()
    assert d["filas"] == len(d["cielo"]) and d["modelo"] == "regla"


@pytest.mark.parametrize("ruta", sorted((FOTOS / "cielo").glob("*.jpg")), ids=lambda p: p.name)
def test_fotos_reales_no_tienen_rectas_perfectas(ruta):
    assert sg.rectas_perfectas(_rgb(ruta)) <= 0.01


@pytest.mark.parametrize("ruta", sorted((FOTOS / "no_cielo").glob("captura_*.png")), ids=lambda p: p.name)
def test_capturas_de_pantalla_si_tienen(ruta):
    assert sg.rectas_perfectas(_rgb(ruta)) > 0.01
