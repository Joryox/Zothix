"""Pasos 3 y 4: encontrar y reconocer las estrellas (catálogo, cámara, simulador, detección y reconocimiento).

Las pruebas usan cielos simulados: como se elige a propósito hacia dónde apunta la cámara, se sabe la respuesta."""
import math
from datetime import datetime, timedelta, timezone

import numpy as np
import pytest

from sothix.services.ia import catalogo, deteccion, simulador
from sothix.services.ia import reconocimiento as rc
from sothix.services.ia.camara import Camara, angulo_entre, orientacion_desde_sensores, proyectar, rotacion

CAT = catalogo.desde_csv()
TESH = (19.36, -99.35)
NOCHE = datetime(2027, 1, 5, 21, 0, tzinfo=timezone(timedelta(hours=-6)))


def test_catalogo_completo_y_ordenado():
    assert len(CAT) == 5044 and len(CAT.constelaciones) == 88 and len(CAT.lineas) == 741
    assert np.all(np.diff(CAT.magnitud) >= 0)                      # de la más brillante a la más débil
    assert CAT.etiqueta(0) == "Sirio" and CAT.magnitud[0] == pytest.approx(-1.44)
    assert CAT.constelaciones["Ori"]["nombre"] == "Orión" and CAT.constelaciones["Psc"]["nombre"] == "Piscis"
    k = {CAT.nombre[i]: i for i in range(60) if CAT.nombre[i]}
    lineas = {tuple(sorted(p)) for p in CAT.lineas.tolist()}
    assert tuple(sorted((k["Betelgeuse"], k["Bellatrix"]))) in lineas   # el hombro de Orión
    assert CAT.constelacion[k["Rigel"]] == "Ori" and CAT.designacion[k["Rigel"]] == "β Ori"


def test_camara_ida_y_vuelta_con_distorsion():
    cam = Camara.con_campo(1024, 768, 70, k1=-0.05)
    assert cam.campo()[0] == pytest.approx(70, abs=0.01)
    xy = np.array([[0, 0], [512, 384], [1000, 700], [300, 600]], dtype=float)
    regreso, delante = cam.pixeles(cam.rayos(xy))
    assert delante.all() and np.allclose(regreso, xy, atol=1e-3)


def test_orientacion_desde_sensores():
    """Apuntando al cenit, el centro de la foto está en declinación = latitud; apuntando al norte a la altura de la
    latitud, la Estrella Polar cae casi en el centro de la foto."""
    R = orientacion_desde_sensores(0, 90, 0, NOCHE, *TESH)
    assert np.allclose(R @ R.T, np.eye(3), atol=1e-9)
    assert catalogo.ra_dec(R[:, 2])[1] == pytest.approx(TESH[0], abs=0.3)
    R = orientacion_desde_sensores(0, TESH[0], 0, NOCHE, *TESH)
    polar = CAT.nombre.index("Estrella Polar")
    xy, dentro = proyectar(R, Camara.con_campo(1024, 768, 60), CAT.vec[[polar]])
    assert dentro[0] and abs(xy[0, 0] - 512) < 20 and abs(xy[0, 1] - 384) < 20


def test_reconoce_cielos_simulados_sin_equivocarse():
    rng = np.random.default_rng(2027)
    bien = mal = 0
    for _ in range(12):
        sim = simulador.simular(CAT, rng, m_lim=float(rng.uniform(3.8, 5.5)))
        sol = rc.reconocer(sim.xy, sim.flujo, 1024, 768, CAT)
        if sol.exito:
            if angulo_entre(sol.R, sim.R) < 0.5:
                bien += 1
                assert sol.error_px < 1.0 and sol.veces_mas_probable > 1e9
            else:
                mal += 1
    assert mal == 0 and bien >= 11


def test_no_inventa_con_puntos_al_azar():
    """Si en la foto no hay estrellas de verdad (puntos al azar), dice que no pudo: nunca inventa una respuesta."""
    rng = np.random.default_rng(1)
    for _ in range(3):
        n = int(rng.integers(10, 31))
        sol = rc.reconocer(rng.uniform([0, 0], [1024, 768], (n, 2)), rng.uniform(1, 50, n), 1024, 768, CAT)
        assert not sol.exito and sol.R is None


def test_con_pocas_estrellas_dice_que_no():
    sol = rc.reconocer([[10, 10], [500, 300], [900, 700]], [5, 4, 3], 1024, 768, CAT)
    assert not sol.exito and "al menos" in sol.motivo


def test_con_brujula_corrige_su_error():
    """La brújula se equivoca 15°: el reconocimiento encuentra la orientación verdadera y es rápido."""
    rng = np.random.default_rng(3)
    sim = simulador.simular(CAT, rng, m_lim=4.5, campo=68)
    pista = rotacion([1, 1, 0], math.radians(15)) @ sim.R
    sol = rc.reconocer(sim.xy, sim.flujo, 1024, 768, CAT, campo=68, pista=pista)
    assert sol.exito and sol.modo == "con brújula"
    assert angulo_entre(sol.R, sim.R) < 0.3 and angulo_entre(pista, sim.R) > 10


def test_imagen_simulada_de_punta_a_punta():
    """Dibujar un cielo con techo y foco → detectar estrellas solo en el cielo → reconocer."""
    rng = np.random.default_rng(24)
    sim = simulador.simular(CAT, rng, m_lim=4.8, campo=62, falsas=0)
    img, cielo = simulador.dibujar(sim, rng, primer_plano=True)
    det = deteccion.detectar(img, cielo)
    assert det.rechazadas["grandes"] >= 1                # el foco no se confunde con una estrella
    # Las estrellas que quedan detrás del techo no se pueden ver: se cuentan solo las que caen en el cielo.
    x, y = sim.xy[:, 0].astype(int), sim.xy[:, 1].astype(int)
    dentro = (x >= 0) & (x < img.shape[1]) & (y >= 0) & (y < img.shape[0])
    en_cielo = int(cielo[y[dentro], x[dentro]].sum())
    assert en_cielo < sim.n_estrellas and len(det) >= 0.8 * en_cielo
    sol = rc.reconocer(det.xy, det.flujo, 1024, 768, CAT)
    assert sol.exito and angulo_entre(sol.R, sim.R) < 0.5
