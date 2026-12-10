"""Pruebas del agente (IA): reglas, Bayes, lógica difusa y planificador."""
import datetime as dt

import numpy as np

from sothix.services.ia.agente.motor import (
    cargar_base,
    evaluar,
    familia_de,
    posterior_bayes,
    trapecio,
)
from sothix.services.ia.agente.planificador import Cand, planear, ramificar_acotar, voraz

BASE = cargar_base()


def hechos(**kw):
    h = dict(object_id=1, oid="ZTFx", p_real=0.9, anomalia=0.9, clase="SNIa", mag=18.0,
             dias_desde_ultima=1.0, n_det=8)
    h.update(kw)
    return h


def test_red_semantica_sube_a_la_familia():
    assert familia_de("SNIa", BASE["red_semantica"]) == "Transitorio"
    assert familia_de("asteroid", BASE["red_semantica"]) == "Movil"
    assert familia_de("inexistente", BASE["red_semantica"]) == "Desconocida"


def test_trapecio():
    p = [0, 1, 2, 4]
    assert trapecio(-1, p) == 0 and trapecio(1.5, p) == 1 and trapecio(3, p) == 0.5 and trapecio(5, p) == 0


def test_bayes_crece_con_la_evidencia():
    b = BASE["bayes"]
    assert posterior_bayes(0.95, 0.9, b) > posterior_bayes(0.6, 0.9, b) > posterior_bayes(0.2, 0.9, b)
    assert posterior_bayes(0.8, 0.9, b) > posterior_bayes(0.8, 0.1, b)
    assert 0 <= posterior_bayes(0.5, None, b) <= 1


def test_regla_descarta_falsos_y_moviles():
    assert evaluar(hechos(p_real=0.1), BASE).descartado
    ev = evaluar(hechos(clase="asteroid"), BASE)
    assert ev.descartado and any("R2" in t for t in ev.traza)


def test_reglas_encadenadas_y_traza():
    ev = evaluar(hechos(), BASE)
    assert not ev.descartado and {"raro", "urgente"} <= set(ev.banderas)
    assert any("R6" in t for t in ev.traza), "debe dispararse la regla que depende de las otras dos"
    assert ev.utilidad > evaluar(hechos(anomalia=0.1, n_det=2), BASE).utilidad


def test_voraz_nunca_supera_al_optimo():
    rng = np.random.default_rng(1)
    for _ in range(20):
        util = rng.random(6)
        ok = rng.random((6, 5)) < 0.5
        a, _, exacto = ramificar_acotar(util, ok, 100000)
        v = voraz(util, ok)
        assert exacto
        suma = lambda x: sum(util[i] for i, j in enumerate(x) if j >= 0)
        assert suma(a) >= suma(v) - 1e-9
        usadas = [j for j in a if j >= 0]
        assert len(usadas) == len(set(usadas)), "una ranura por candidato"


def test_plan_respeta_altura_y_luna():
    p = BASE["observacion"]
    cands = [Cand(i, f"ZTF{i}", 15.0 * i, 10.0 + 5 * i, 1.0 - 0.05 * i) for i in range(8)]
    r = planear(31.0444, -115.4667, 2800.0, dt.date(2026, 11, 17), cands, p)
    assert r["ranuras"] > 10
    for it in r["items"]:
        assert it["altitud_deg"] >= p["altitud_min_deg"] and it["sep_luna_deg"] >= p["separacion_luna_min_deg"]
    assert r["optimo"] >= r["voraz"] - 1e-9
