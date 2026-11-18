"""Versión 3: imágenes reales del cielo sin WebGL y diagnóstico del visor."""
import pytest
from fastapi.testclient import TestClient

from sothix import cielo


@pytest.fixture(scope="module")
def cli():
    from sothix.api import app
    return TestClient(app)


def test_estado_de_las_fuentes_de_imagen(cli):
    e = cli.get("/api/v1/cielo/estado").json()
    assert set(e) >= {"aladin_teselas", "skyview", "credito", "explicacion"}
    assert "SkyView" in e["credito"] and "CC BY-NC-SA" in e["credito"]
    assert (e["explicacion"] is None) == e["aladin_teselas"]  # si el visor no puede, se dice por qué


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
