"""«Pregúntale a SothiX»: agente conversacional explicable (Bayes ingenuo + reglas, sin modelo de lenguaje)."""
import pytest
from sqlalchemy import text
from starlette.testclient import TestClient

from sothix.core.db import session
from sothix.services.ia.agente.conversacion import Bayes, evaluar, interpretar

H = {"X-SothiX": "1"}


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application as app
    yield TestClient(app)
    with session() as s:
        s.execute(text("delete from chat_turn where conversation_id like '00000000-%'"))


def test_entiende_las_preguntas_de_ejemplo():
    casos = {"¿Qué miro esta noche desde Cananea?": "plan_noche", "¿Por qué este objeto es raro?": "por_que_raro",
             "Explícame qué es una supernova": "explicar", "Enséñame los más urgentes": "urgentes"}
    for q, k in casos.items():
        assert interpretar(q, "ZTF18AABIUAR")["intencion"] == k, q
    assert interpretar("¿Qué miro esta noche desde Cananea?")["observatorio"] == 2


def test_dice_no_lo_se_cuando_no_sabe():
    assert interpretar("¿Cuál es la capital de Francia?")["intencion"] == "no_lo_se"


def test_bayes_ingenuo_suma_uno_y_supera_a_la_linea_base():
    p = Bayes({"a": ["gato negro"], "b": ["perro blanco"]}).probabilidades("gato")
    assert abs(sum(p.values()) - 1) < 1e-9 and next(iter(p)) == "a"
    e = evaluar()
    assert e["casos"] >= 20 and e["exactitud_bayes"] > e["exactitud_palabras_clave"]


def test_responde_citando_fuentes_y_guarda_la_traza(cli):
    conv = "00000000-0000-0000-0000-000000000001"
    r = cli.post("/api/v1/preguntar", json={"pregunta": "¿Por qué es raro el primero de la lista?", "conversacion": conv}, headers=H).json()
    assert r["intencion"] == "por_que_raro" and r["fuentes"] and r["traza"][0].startswith("Normalización")
    r2 = cli.post("/api/v1/preguntar", json={"pregunta": "¿y por qué este objeto es raro?", "conversacion": conv}, headers=H).json()
    assert any("R-contexto" in p or "R-objeto" in p for p in r2["traza"]) or r2["elementos"][0]["oid"] == r["elementos"][0]["oid"]
    historial = cli.get(f"/api/v1/conversaciones/{conv}").json()
    assert len(historial) == 2 and historial[0]["traza"]
    assert cli.post("/api/v1/preguntar", json={"pregunta": "hola"}).status_code == 403  # sin cabecera propia
