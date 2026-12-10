"""Vocabulario: toda clase y todo modelo con nombre en español, el modelo principal elegido con validación,
las frases de las escalas y el recorrido de siete pasos de «Cómo piensa SothiX»."""
import json
from pathlib import Path

import pytest
from sqlalchemy import text
from starlette.testclient import TestClient

from sothix.core.db import session
from sothix.services import vocabulario as V

RES = Path(__file__).resolve().parents[1] / "modelos" / "resultados"


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application as app
    return TestClient(app)


def test_toda_clase_de_la_base_tiene_nombre_en_espanol():
    with session() as s:
        nombres = [r[0] for r in s.execute(text("select distinct name from class_label"))]
    faltan = [n for n in nombres if n not in V.vocab()["clases"]]
    assert faltan == [], f"Clases sin traducir: {faltan}"


def test_todo_modelo_tiene_nombre_claro_y_materia():
    with session() as s:
        for (n,) in s.execute(text("select name from ml_model")):
            m = V.modelo(n)
            assert m["nombre"] != n and m["materia"] in ("IA", "VCML")


def test_el_principal_se_elige_con_validacion():
    for archivo, cands in (("curvas_metricas.json", ("curvas_logistica", "curvas_random_forest")),
                           ("vision_metricas.json", ("vision_logistica", "vision_cnn"))):
        r = json.loads((RES / archivo).read_text())
        assert r["principal"] == max(cands, key=lambda k: r["validacion"][k])


def test_frases_de_las_escalas():
    assert V.frase_p_real(0.99) == "Casi seguro que es real" and V.frase_p_real(0.1) == "Casi seguro que es falso"
    assert V.frase_anomalia(None).startswith("Rareza sin medir") and V.frase_anomalia(0.85) == "Muy inusual"
    assert V.clasificador("lc_classifier_BHRF_forced_phot_periodic").endswith("variables periódicas")


def test_recorrido_de_siete_pasos_con_materia(cli):
    r = cli.get("/api/v1/recorrido").json()
    assert [p["n"] for p in r["pasos"]] == list(range(1, 8))
    assert {p["materia"] for p in r["pasos"]} == {"IA", "VCML"}
    assert cli.get(f"/api/v1/objetos/{r['oid']}/gradcam.png").headers["content-type"] == "image/png"
