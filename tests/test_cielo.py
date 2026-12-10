"""Cielo: imagen real alrededor de una posición (caché y sin conexión), coordenadas inválidas, el cielo de esta
noche, el mapa y el plan explicado."""
import pytest
from starlette.testclient import TestClient

from sothix.services import cielo


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application as app
    return TestClient(app)


def test_imagen_del_cielo_comprimida_y_en_cache(cli, tmp_path, monkeypatch):
    monkeypatch.setattr(cielo, "CACHE", tmp_path)
    jpg = bytes.fromhex("ffd8ffe000104a46494600010100000100010000ffd9")
    (tmp_path / "10.0000_+20.0000_0.100.jpg").write_bytes(jpg)
    r = cli.get("/api/v1/cielo/imagen?ra=10&dec=20&fov=0.1")
    assert r.status_code == 200 and r.headers["content-type"] == "image/jpeg" and r.headers["x-desde-cache"] == "True"


def test_imagen_sin_fuente_dice_por_que(cli, tmp_path, monkeypatch):
    monkeypatch.setattr(cielo, "CACHE", tmp_path)
    monkeypatch.setattr(cielo, "PAUSA_S", 0)

    def falla(*a, **k):
        raise cielo.httpx.ConnectError("sin red")
    monkeypatch.setattr(cielo.httpx, "get", falla)
    r = cli.get("/api/v1/cielo/imagen?ra=11&dec=21&fov=0.1")
    assert r.status_code == 503 and "No hay imagen real" in r.json()["detail"]


def test_coordenadas_invalidas(cli):
    assert cli.get("/api/v1/cielo/imagen?ra=400&dec=0").status_code == 422


def test_cielo_de_esta_noche(cli):
    n = cli.get("/api/v1/cielo/noche?observatorio_id=1").json()
    assert n["fase"] in ("de día", "crepúsculo", "noche astronómica")
    assert 0 <= n["luna"]["iluminacion"] <= 1 and n["cenit"]["dec"] == n["lugar"]["lat"]
    for c in n["candidatos"][:20]:
        assert c["observable"] == (n["sol_alt"] <= -18 and c["alt"] >= 30 and c["sep_luna"] >= 30)
    assert cli.get("/api/v1/cielo/noche?lat=19.4&lon=-99.1").json()["nombre"] == "Tu ubicación"
    assert cli.get("/api/v1/cielo/noche").status_code == 422


def test_mapa_y_plan_explicado(cli):
    pts = cli.get("/api/v1/cielo?limite=5").json()
    assert all(0 <= p["ra"] < 360 and -90 <= p["dec"] <= 90 for p in pts)
    plan = cli.get("/api/v1/plan/1").json()
    assert plan["explicacion"] and all(i["inicio_utc"].endswith("+00:00") for i in plan["items"])
