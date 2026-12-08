"""Versión 3: imágenes reales del cielo sin WebGL y diagnóstico del visor."""
import pytest
from starlette.testclient import TestClient

from sothix import cielo


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application as app
    yield TestClient(app)
    from sqlalchemy import text

    from sothix.db import session
    with session() as s:  # las pruebas no dejan rastro en la bitácora real
        s.execute(text("delete from system_event where message in ('prueba automática', 'evento para la prueba de transmisión')"))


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


def test_metricas_en_vivo_salen_de_la_bitacora(cli):
    from sothix.eventos import registrar
    registrar("peticion", "prueba automática", {"ruta": "/prueba", "estado": 200, "ms": 123})
    m = cli.get("/api/v1/vivo").json()
    assert m["peticiones_minuto"] >= 1 and m["limite_propio_minuto"] > 0
    assert set(m["filas"]) >= {"astro_object", "detection", "system_event"} and m["filas"]["system_event"] >= 1
    assert "no publica un límite exacto" in m["limite_explicacion"]


def test_ingesta_en_vivo_respeta_candado_y_espera(cli, monkeypatch):
    from sothix import vivo
    monkeypatch.setattr(vivo, "_trabajo", lambda n, survey="ztf": vivo.ESTADO.update(activa=False))
    monkeypatch.setattr(vivo, "_ultima", 0.0)
    assert cli.post("/api/v1/vivo/ingerir?n=2").status_code == 403  # sin cabecera propia
    assert cli.post("/api/v1/vivo/ingerir?n=2", headers={"X-SothiX": "1"}).status_code == 200
    r = cli.post("/api/v1/vivo/ingerir?n=2", headers={"X-SothiX": "1"})
    assert r.status_code == 429 and "espera" in r.json()["detail"]  # una ingesta por minuto
    assert cli.post("/api/v1/vivo/ingerir?n=50", headers={"X-SothiX": "1"}).status_code == 422


def test_transmision_de_eventos(cli):
    from sothix.eventos import registrar
    registrar("aviso", "evento para la prueba de transmisión", {})
    with cli.stream("GET", "/api/v1/vivo/eventos?max_segundos=1") as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        cuerpo = "".join(r.iter_text())
    assert "event: evento" in cuerpo and "evento para la prueba de transmisión" in cuerpo


def test_cielo_de_esta_noche(cli):
    n = cli.get("/api/v1/cielo/noche?observatorio_id=1").json()
    assert n["fase"] in ("de día", "crepúsculo", "noche astronómica")
    assert 0 <= n["luna"]["iluminacion"] <= 1 and n["cenit"]["dec"] == n["lugar"]["lat"]
    for c in n["candidatos"][:20]:
        assert c["observable"] == (n["sol_alt"] <= -18 and c["alt"] >= 30 and c["sep_luna"] >= 30)
    assert cli.get("/api/v1/cielo/noche?lat=19.4&lon=-99.1").json()["nombre"] == "Tu ubicación"
    assert cli.get("/api/v1/cielo/noche").status_code == 422


def test_galeria_real_con_fuente_y_licencia(cli):
    from pathlib import Path
    g = cli.get("/api/v1/galeria").json()
    assert "CC BY 4.0" in g["licencia_general"] and "no detecta agujeros negros" in g["relacion_con_sothix"]
    pub = Path(__file__).resolve().parents[1] / "frontend" / "public" / "galeria"
    ids = {i["id"] for i in g["imagenes"]}
    assert {"eso1907a", "eso2208-eht-mwa"} <= ids  # M87* y Sagitario A* del Event Horizon Telescope
    for i in g["imagenes"]:
        assert i["credito"] and i["pagina"].startswith("https://www.eso.org/") and (pub / i["archivo"]).stat().st_size < 200_000
    assert g["lo_que_sothix_ve"]["total"] == sum(g["lo_que_sothix_ve"]["por_clase"].values())
