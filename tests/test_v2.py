"""Versión 2: sesión segura, revisión humana, vocabulario, selección por validación y páginas nuevas."""
import json
from pathlib import Path

import pytest
from sqlalchemy import text
from starlette.testclient import TestClient

from sothix import vocabulario as V
from sothix.config import get_settings
from sothix.db import session
from sothix.seguridad import hash_contrasena, verificar

RES = Path(__file__).resolve().parents[1] / "modelos" / "resultados"
H = {"X-SothiX": "1"}


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application as app
    return TestClient(app)


def test_contrasenas_con_scrypt_y_sal():
    a, b = hash_contrasena("secreto"), hash_contrasena("secreto")
    assert a != b and a.startswith("scrypt$")  # sal distinta cada vez
    assert verificar("secreto", a) and not verificar("otra", a)


def test_mirar_es_libre_y_marcar_exige_sesion(cli):
    assert cli.get("/api/v1/candidatos?limite=1").status_code == 200
    cid = cli.get("/api/v1/candidatos?limite=1").json()[0]["id"]
    assert cli.post(f"/api/v1/candidatos/{cid}/revision", json={"estado": "revisado"}, headers=H).status_code == 401
    assert cli.post(f"/api/v1/candidatos/{cid}/revision", json={"estado": "revisado"}).status_code == 403  # sin cabecera


def test_entrar_marcar_y_salir(cli):
    st = get_settings()
    if not st.demo_password:
        pytest.skip("sin cuenta de demostración")
    assert cli.post("/api/v1/auth/entrar", json={"usuario": st.demo_user, "contrasena": "mala"}, headers=H).status_code == 401
    r = cli.post("/api/v1/auth/entrar", json={"usuario": st.demo_user, "contrasena": st.demo_password}, headers=H)
    assert r.status_code == 200 and "httponly" in r.headers["set-cookie"].lower() and "samesite=strict" in r.headers["set-cookie"].lower()
    assert cli.get("/api/v1/auth/yo").json()["usuario"] == st.demo_user
    cid = cli.get("/api/v1/candidatos?limite=1").json()[0]["id"]
    assert cli.post(f"/api/v1/candidatos/{cid}/revision", json={"estado": "invalido"}, headers=H).status_code == 422
    r = cli.post(f"/api/v1/candidatos/{cid}/revision", json={"estado": "pendiente", "comentario": "prueba automática"}, headers=H)
    assert r.status_code == 200
    assert cli.get(f"/api/v1/candidatos/{cid}").json()["revisiones"][0]["comentario"] == "prueba automática"
    cli.post("/api/v1/auth/salir", headers=H)
    assert cli.get("/api/v1/auth/yo").status_code == 401
    with session() as s:  # limpia la marca de prueba
        s.execute(text("delete from human_review where note = 'prueba automática'"))


def test_limite_de_intentos(cli):
    for _ in range(5):
        cli.post("/api/v1/auth/entrar", json={"usuario": "nadie-xyz", "contrasena": "x"}, headers=H)
    assert cli.post("/api/v1/auth/entrar", json={"usuario": "nadie-xyz", "contrasena": "x"}, headers=H).status_code == 429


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


def test_reto_usa_solo_datos_de_prueba(cli):
    items = cli.get("/api/v1/reto?n=8&semilla=3").json()
    assert len(items) == 8 and {i["etiqueta"] for i in items} == {"real", "falso"}
    with session() as s:
        prueba = {r[0] for r in s.execute(text("select o.oid from dataset_split d join astro_object o on o.id = d.object_id "
                                               "where d.task = 'vision' and d.split = 'test'"))}
    assert {i["oid"] for i in items} <= prueba


def test_mapa_y_plan_explicado(cli):
    pts = cli.get("/api/v1/cielo?limite=5").json()
    assert all(0 <= p["ra"] < 360 and -90 <= p["dec"] <= 90 for p in pts)
    plan = cli.get("/api/v1/plan/1").json()
    assert plan["explicacion"] and all(i["inicio_utc"].endswith("+00:00") for i in plan["items"])
