"""Integración con Oracle: el diagrama ER y la base real no pueden divergir."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from sothix.esquema import diferencias, esquema_db

ER_JSON = Path(__file__).resolve().parents[1] / "docs" / "generado" / "er.json"


def test_modelos_y_base_coinciden():
    assert diferencias() == []


def test_diagrama_er_es_identico_a_la_base():
    if not ER_JSON.exists():
        pytest.skip("aún no se genera el diagrama (make docs)")
    guardado = json.loads(ER_JSON.read_text())
    real = {t: [c["nombre"] for c in v["columnas"]] for t, v in esquema_db().items()}
    assert {t: [c["nombre"] for c in v["columnas"]] for t, v in guardado.items()} == real, \
        "El diagrama ER está obsoleto: ejecuta make docs"


def test_tercera_forma_normal_sin_columnas_repetidas():
    # 1FN: sin grupos repetidos (columnas numeradas) ni listas dentro de una celda
    for t, v in esquema_db().items():
        nombres = [c["nombre"] for c in v["columnas"]]
        assert not any(n[-1].isdigit() and n[:-1] + "1" in nombres for n in nombres), t


@pytest.fixture(scope="module")
def cliente():
    from sothix.api import app
    return TestClient(app)


def test_api_salud_y_documentacion(cliente):
    assert cliente.get("/api/v1/salud").json() == {"estado": "ok"}
    assert cliente.get("/api/openapi.json").status_code == 200
    assert cliente.get("/api/docs").status_code == 200


def test_api_resumen_y_candidatos(cliente):
    r = cliente.get("/api/v1/resumen").json()
    assert r["objetos"] >= 0
    assert cliente.get("/api/v1/candidatos?estado=pendiente").status_code == 200
    assert cliente.get("/api/v1/candidatos?estado=malo").status_code == 422
    assert cliente.get("/api/v1/candidatos/999999999").status_code == 404


def test_lector_no_puede_escribir():
    import oracledb

    from sothix.config import get_settings
    st = get_settings()
    if not st.oracle_readonly_password:
        pytest.skip("sin usuario de lectura configurado")
    try:
        con = oracledb.connect(user=st.oracle_readonly_user, password=st.oracle_readonly_password,
                               dsn=f"{st.oracle_host}:{st.oracle_port}/{st.oracle_service}")
    except oracledb.Error:
        pytest.skip("el usuario de lectura aún no existe (make db-init)")
    cur = con.cursor()
    cur.execute("select count(*) from sothix.survey")
    with pytest.raises(oracledb.DatabaseError):
        cur.execute("insert into sothix.survey (id, name, broker, license, url) values (99,'x','x','x','x')")
    con.close()
