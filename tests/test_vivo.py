"""En vivo: métricas que salen de la bitácora real, el candado y la espera de la ingesta, y la transmisión (SSE)."""
import pytest
from starlette.testclient import TestClient


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application as app
    yield TestClient(app)
    from sqlalchemy import text

    from sothix.core.db import session
    with session() as s:  # las pruebas no dejan rastro en la bitácora real
        s.execute(text("delete from system_event where message in ('prueba automática', 'evento para la prueba de transmisión')"))


def test_metricas_en_vivo_salen_de_la_bitacora(cli):
    from sothix.core.eventos import registrar
    registrar("peticion", "prueba automática", {"ruta": "/prueba", "estado": 200, "ms": 123})
    m = cli.get("/api/v1/vivo").json()
    assert m["peticiones_minuto"] >= 1 and m["limite_propio_minuto"] > 0
    assert set(m["filas"]) >= {"astro_object", "detection", "system_event"} and m["filas"]["system_event"] >= 1
    assert "no publica un límite exacto" in m["limite_explicacion"]


def test_ingesta_en_vivo_respeta_candado_y_espera(cli, monkeypatch):
    from sothix.services import vivo
    monkeypatch.setattr(vivo, "_trabajo", lambda n, survey="ztf": vivo.ESTADO.update(activa=False))
    monkeypatch.setattr(vivo, "_ultima", 0.0)
    assert cli.post("/api/v1/vivo/ingerir?n=2").status_code == 403  # sin cabecera propia
    assert cli.post("/api/v1/vivo/ingerir?n=2", headers={"X-SothiX": "1"}).status_code == 200
    r = cli.post("/api/v1/vivo/ingerir?n=2", headers={"X-SothiX": "1"})
    assert r.status_code == 429 and "espera" in r.json()["detail"]  # una ingesta por minuto
    assert cli.post("/api/v1/vivo/ingerir?n=50", headers={"X-SothiX": "1"}).status_code == 422


def test_transmision_de_eventos(cli):
    from sothix.core.eventos import registrar
    registrar("aviso", "evento para la prueba de transmisión", {})
    with cli.stream("GET", "/api/v1/vivo/eventos?max_segundos=1") as r:
        assert r.headers["content-type"].startswith("text/event-stream")
        cuerpo = "".join(r.iter_text())
    assert "event: evento" in cuerpo and "evento para la prueba de transmisión" in cuerpo
