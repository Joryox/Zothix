"""Cuentas: contraseñas con scrypt, mirar libre y marcar con sesión, entrar y salir, y límite de intentos."""
import pytest
from sqlalchemy import text
from starlette.testclient import TestClient

from sothix.core.config import get_settings
from sothix.core.db import session
from sothix.core.seguridad import hash_contrasena, verificar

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
    # «regenerar» no se confunde con un id: la ruta de la ficha solo acepta números ({int:cid})
    assert cli.post("/api/v1/candidatos/regenerar", headers=H).status_code == 401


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
