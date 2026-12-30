"""La API contra la base real (Oracle): salud, catálogo, análisis guardado, sesión, fotos de entrenamiento, modelos
y el admin de Django. Lo que estas pruebas escriben lo borran al terminar."""
import io
import json
import logging
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pytest
from PIL import Image
from starlette.testclient import TestClient

from sothix.core.config import get_settings
from sothix.services.ia import simulador
from sothix.services.ia.catalogo import desde_csv

H = {"X-SothiX": "1"}


@pytest.fixture(scope="module")
def cli():
    from sothix_web.asgi import application
    return TestClient(application)


def _foto_simulada(semilla=5) -> bytes:
    rng = np.random.default_rng(semilla)
    sim = simulador.simular(desde_csv(), rng, ancho=1024, alto=768, campo=60, m_lim=5.0)
    gris, _ = simulador.dibujar(sim, rng)
    buf = io.BytesIO()
    Image.fromarray((np.clip(np.stack([gris] * 3, -1), 0, 1) * 255).astype(np.uint8)).save(buf, "JPEG", quality=95)
    return buf.getvalue()


def test_salud_y_documentacion(cli):
    assert cli.get("/api/v1/salud").json() == {"estado": "ok"}
    assert cli.get("/api/openapi.json").status_code == 200 and cli.get("/api/docs").status_code == 200


def test_catalogo_esta_en_oracle(cli):
    r = cli.get("/api/v1/catalogo/resumen").json()
    assert r == {"estrellas": 5044, "constelaciones": 88, "lineas": 741, "con_nombre": r["con_nombre"]}
    c = cli.get("/api/v1/catalogo?magnitud=3").json()
    hips = {e["hip"] for e in c["estrellas"]}
    assert all(a in hips and b in hips for _, a, b in c["lineas"])   # las estrellas de las líneas siempre vienen
    assert any(e["nombre"] == "Betelgeuse" for e in c["estrellas"])


def test_analisis_se_guarda_sin_la_foto(cli):
    from sothix_web import models as m

    r = cli.post("/api/v1/analisis", files={"foto": ("cielo.jpg", _foto_simulada(), "image/jpeg")},
                 data={"fecha": "2026-12-28T21:00", "lat": "19.3612", "lon": "-99.3534"}, headers=H)
    assert r.status_code == 200, r.text
    a = r.json()
    try:
        assert a["reconocida"] and a["estrellas"]
        fila = m.Analisis.objects.get(pk=a["id"])
        assert fila.lat is None and fila.lon is None       # sin permiso no se guarda el lugar
        assert fila.estrellas.count() == len(a["estrellas"]) == fila.estrellas_reconocidas
        assert fila.constelaciones.count() == len(a["constelaciones"])
        recomendado = a["recomendacion"]["lista"]
        assert [(x.orden, x.nombre, x.puntaje, x.porque) for x in fila.recomendaciones.all()] == \
            [(n, x["nombre"], x["puntaje"], x["porque"]) for n, x in enumerate(recomendado, 1)] and recomendado
        # Lo que se dice que se guardó es lo que hay en Oracle.
        guardado = {t["tabla"]: t["filas"] for t in a["guardado"]["tablas"]}
        assert guardado["analisis"] == 1 and guardado["estrella_reconocida"] == fila.estrellas.count()
        assert guardado["recomendacion"] == len(recomendado) and a["guardado"]["id"] == a["id"]
        assert a["guardado"]["foto"] is False and a["guardado"]["lugar"] is False
        detalle = cli.get(f"/api/v1/analisis/{a['id']}").json()
        assert detalle["reconocida"] and len(detalle["estrellas"]) == len(a["estrellas"])
        assert [x["nombre"] for x in detalle["recomendaciones"]] == [x["nombre"] for x in recomendado]
        assert cli.get("/api/v1/analisis?n=5").json()["total"] >= 1
    finally:
        m.Analisis.objects.filter(pk=a["id"]).delete()


def test_analisis_con_permiso_redondea_el_lugar(cli):
    from sothix_web import models as m

    r = cli.post("/api/v1/analisis", files={"foto": ("cielo.jpg", _foto_simulada(6), "image/jpeg")},
                 data={"fecha": "2026-12-28T21:00", "lat": "19.3612", "lon": "-99.3534", "compartir_lugar": "true"},
                 headers=H).json()
    try:
        fila = m.Analisis.objects.get(pk=r["id"])
        assert (fila.lat, fila.lon) == (19.4, -99.4) and r["guardado"]["lugar"] is True
    finally:
        m.Analisis.objects.filter(pk=r["id"]).delete()


def test_analisis_valida_la_peticion(cli):
    foto = {"foto": ("x.jpg", b"no es una foto", "image/jpeg")}
    assert cli.post("/api/v1/analisis", files=foto).status_code == 403            # sin la cabecera propia
    assert cli.post("/api/v1/analisis", files=foto, headers=H).status_code == 415
    assert cli.post("/api/v1/analisis", files=foto, data={"rumbo": "400"}, headers=H).status_code == 422
    for datos in ({"lat": "19"}, {"lugar": "atlantida"}, {"fecha": "ayer"}, {"fecha": "0026-12-28T21:00"}):
        assert cli.post("/api/v1/analisis", files=foto, data=datos, headers=H).status_code == 422, datos
    assert cli.get("/api/v1/analisis/999999999").status_code == 404


def test_cielo_para_el_planetario(cli):
    c = cli.get("/api/v1/cielo?lat=19.36&lon=-99.35&fecha=2026-12-28T21:00").json()
    assert c["fase_clave"] == "noche" and len(c["planetas"]) == 7 and len(c["local_a_cielo"]) == 3
    # La brújula no señala el norte verdadero: en Huixquilucan se aparta unos 4° hacia el este y en Tijuana, unos 11°.
    assert c["declinacion"] == pytest.approx(3.9, abs=0.3)
    assert cli.get("/api/v1/cielo?lat=32.53&lon=-117.02").json()["declinacion"] == pytest.approx(10.8, abs=0.3)


def test_esta_noche_recomienda_sin_foto_y_sin_guardar(cli):
    from sothix_web import models as m

    antes = m.Recomendacion.objects.count()
    r = cli.get("/api/v1/esta-noche?lugar=cancun&fecha=2027-01-06T12:00").json()
    assert r["momento"] == "2027-01-06T21:00:00-05:00" and r["cuando"] == "Esta noche, a las 9"      # la hora de Cancún
    assert r["lugar"] == "Cancún" and r["nota"] is None and 1 <= len(r["lista"]) <= 3
    assert all(x["frase"].startswith("Busca") and x["donde"] and x["porque"] and x["que_es"] for x in r["lista"])
    sin_lugar = cli.get("/api/v1/esta-noche").json()
    assert sin_lugar["lugar_supuesto"] and "Ciudad de México" in sin_lugar["nota"]
    assert m.Recomendacion.objects.count() == antes
    for mal in ("lugar=atlantida", "lat=19", "lat=95&lon=0", "fecha=ayer", "fecha=9999-12-31T23:59"):
        assert cli.get(f"/api/v1/esta-noche?{mal}").status_code == 422, mal


def test_el_lugar_no_queda_en_los_registros_del_servidor(cli):
    from sothix_web.asgi import sin_parametros
    r = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                          ("127.0.0.1:1", "GET", "/api/v1/cielo?lat=19.4&lon=-99.4", "1.1", 200), None)
    assert sin_parametros in logging.getLogger("uvicorn.access").filters
    assert sin_parametros(r) and r.getMessage() == '127.0.0.1:1 - "GET /api/v1/cielo HTTP/1.1" 200'


def test_fotos_de_entrenamiento_piden_sesion(cli):
    assert cli.get("/api/v1/entrenamiento/fotos").status_code == 401
    assert cli.post("/api/v1/entrenamiento/fotos", files={"foto": ("x.jpg", b"x", "image/jpeg")},
                    headers=H).status_code == 401


def test_sesion_subir_marcar_y_borrar_una_foto(cli):
    st = get_settings()
    if not st.demo_password:
        pytest.skip("sin cuenta de demostración")
    assert cli.post("/api/v1/auth/entrar", json={"usuario": st.demo_user, "contrasena": "mala"},
                    headers=H).status_code == 401
    r = cli.post("/api/v1/auth/entrar", json={"usuario": st.demo_user, "contrasena": st.demo_password}, headers=H)
    assert r.status_code == 200 and "httponly" in r.headers["set-cookie"].lower()
    assert cli.get("/api/v1/auth/yo").json()["usuario"] == st.demo_user
    f = cli.post("/api/v1/entrenamiento/fotos", files={"foto": ("cielo.jpg", _foto_simulada(7), "image/jpeg")},
                 data={"escena": "despejado"}, headers=H)
    assert f.status_code == 200, f.text
    fid = f.json()["id"]
    assert f.json()["grupo"].startswith("propias ")   # las fotos del equipo se agrupan por noche
    try:
        ficha = cli.get(f"/api/v1/entrenamiento/fotos/{fid}").json()
        assert (ficha["filas"], ficha["columnas"]) == (24, 32) and ficha["bloques"] == 24 * 32
        assert ficha["revisada_por"] is None               # el modelo solo propuso las marcas
        assert cli.get(f"/api/v1/entrenamiento/fotos/{fid}/imagen").headers["content-type"] == "image/jpeg"
        marcas = [[1] * 32 for _ in range(20)] + [[0] * 32 for _ in range(4)]
        assert cli.put(f"/api/v1/entrenamiento/fotos/{fid}/bloques", json={"cielo": marcas[:3]},
                       headers=H).status_code == 422
        r = cli.put(f"/api/v1/entrenamiento/fotos/{fid}/bloques", json={"cielo": marcas, "escena": "techo"}, headers=H)
        assert r.json() == {"ok": True, "cielo": 640, "total": 768}
        ficha = cli.get(f"/api/v1/entrenamiento/fotos/{fid}").json()
        assert ficha["revisada"] and ficha["escena"] == "techo" and ficha["cielo"][23] == [0] * 32
        assert ficha["revisada_por"]                       # queda escrito qué persona del equipo la revisó
        assert any(x["id"] == fid for x in cli.get("/api/v1/entrenamiento/fotos").json()["fotos"])
    finally:
        assert cli.delete(f"/api/v1/entrenamiento/fotos/{fid}", headers=H).status_code == 200
        cli.post("/api/v1/auth/salir", headers=H)
    assert cli.get("/api/v1/auth/yo").status_code == 401


def test_el_grupo_de_una_foto_propia_es_su_noche():
    """De mediodía a mediodía: la foto de las 23:50 y la de las 00:10 son de la misma noche."""
    from sothix.routers.entrenamiento import grupo_de
    from sothix_web import models as m

    def foto(*fecha, fuente="propia"):
        return m.FotoEntrenamiento(archivo="x.jpg", fuente=fuente, autor="Ana",
                                   fecha_foto=datetime(2026, 12, *fecha, tzinfo=ZoneInfo("America/Mexico_City")))

    assert grupo_de(foto(28, 23, 50)) == grupo_de(foto(29, 0, 10)) == "propias 2026-12-28"
    assert grupo_de(foto(29, 21)) == "propias 2026-12-29"
    assert grupo_de(foto(28, 21, fuente="wikimedia")) == "Ana"


def test_no_se_entrena_si_un_grupo_esta_en_los_dos_conjuntos():
    """Una foto de entrenamiento y otra de prueba del mismo autor o de la misma noche es una fuga de datos: la medida
    saldría inflada. En la base no hay ninguna, y si alguien la provoca, el comando se niega a entrenar."""
    from django.core.management import CommandError, call_command
    from django.db import transaction

    from sothix_web import models as m

    fotos = m.FotoEntrenamiento.objects.filter(revisada__isnull=False)
    de_entrenar, de_prueba = (fotos.filter(conjunto=c) for c in ("entrenamiento", "prueba"))
    if not de_entrenar.exists() or not de_prueba.exists():
        pytest.skip("sin fotos de entrenamiento")
    assert not set(de_entrenar.values_list("grupo", flat=True)) & set(de_prueba.values_list("grupo", flat=True))
    with transaction.atomic():
        m.FotoEntrenamiento.objects.filter(pk=de_entrenar.first().pk).update(grupo=de_prueba.first().grupo)
        with pytest.raises(CommandError, match="fuga de datos"):
            call_command("entrenar_segmentacion")
        transaction.set_rollback(True)   # la base queda como estaba


def test_guardar_marcas_solo_cambia_las_marcas(tmp_path):
    """Lo que el equipo corrige en la pantalla pasa al fotos.json de la carpeta sin perder lo demás (el título) y sin
    copiar ninguna foto."""
    from django.core.management import call_command

    from sothix_web import models as m

    f = m.FotoEntrenamiento.objects.filter(fuente="wikimedia", revisada__isnull=False).first()
    if f is None:
        pytest.skip("sin fotos de entrenamiento")
    base = dict(fuente="wikimedia", titulo="El título", escena="otra", grupo="", conjunto="prueba", cielo=None)
    fotos = [dict(base, archivo=Path(f.archivo).name), dict(base, archivo="no_esta_en_la_base.jpg")]
    (tmp_path / "fotos.json").write_text(json.dumps(fotos), encoding="utf-8")
    call_command("exportar_fotos", str(tmp_path), solo_marcas=True)
    una, otra = json.loads((tmp_path / "fotos.json").read_text(encoding="utf-8"))
    assert una["titulo"] == "El título" and una["grupo"] == f.grupo and una["conjunto"] == f.conjunto
    assert sum(map(sum, una["cielo"])) == f.bloques.filter(clase=1).count()
    assert otra == fotos[1] and [p.name for p in tmp_path.iterdir()] == ["fotos.json"]


def test_limite_de_intentos(cli):
    for _ in range(5):
        cli.post("/api/v1/auth/entrar", json={"usuario": "nadie-xyz", "contrasena": "x"}, headers=H)
    assert cli.post("/api/v1/auth/entrar", json={"usuario": "nadie-xyz", "contrasena": "x"},
                    headers=H).status_code == 429


def test_limite_de_analisis_por_minuto(cli, monkeypatch):
    from sothix.core import seguridad

    monkeypatch.setattr(seguridad, "MAX_FOTOS", 2)
    monkeypatch.setattr(seguridad, "_fotos", seguridad.defaultdict(list))

    def subir():
        return cli.post("/api/v1/analisis", files={"foto": ("x.txt", b"no es una foto", "text/plain")}, headers=H)
    assert [subir().status_code for _ in range(3)] == [415, 415, 429]
    assert "un minuto" in subir().json()["detail"]
    for lista in seguridad._fotos.values():   # pasa el minuto: se puede otra vez
        lista[:] = [t - seguridad.VENTANA_FOTOS_S for t in lista]
    assert subir().status_code == 415


def test_modelos_y_admin(cli):
    from django.contrib.auth.models import User
    from django.test import Client

    from sothix_web import models as m

    assert isinstance(cli.get("/api/v1/modelos").json(), list)
    assert Client().get("/api/admin/").status_code == 302   # sin sesión: al inicio de sesión
    u = User.objects.create_superuser("prueba_admin_auto", password=None)
    try:
        c = Client()
        c.force_login(u)
        for modelo in (m.Constelacion, m.Estrella, m.LineaConstelacion, m.Analisis, m.EstrellaReconocida,
                       m.ConstelacionReconocida, m.CuerpoReconocido, m.Ficha, m.Recomendacion, m.FotoEntrenamiento,
                       m.BloqueEtiquetado, m.Modelo):
            url = f"/api/admin/sothix_web/{modelo._meta.model_name}/"
            if modelo in (m.EstrellaReconocida, m.ConstelacionReconocida):
                continue  # se ven dentro de cada análisis
            assert c.get(url).status_code == 200, url
        assert c.post("/api/admin/sothix_web/estrella/add/").status_code == 403   # el catálogo es de solo lectura
    finally:
        u.delete()


def test_los_modelos_viajan_al_servidor_tal_cual(cli, tmp_path):
    """exportar_modelos guarda lo mismo que muestra /api/v1/modelos; importar_modelos lo carga sin duplicar, con su
    fecha original, y no toca el modelo activo si el archivo no trae uno activo."""
    import json
    import zipfile

    from django.core.management import call_command

    from sothix_web import models as m

    if not m.Modelo.objects.exists():
        pytest.skip("aún no hay modelos entrenados")
    archivo = tmp_path / "modelos.zip"
    call_command("exportar_modelos", str(archivo), stdout=io.StringIO())
    with zipfile.ZipFile(archivo) as z:
        lista = json.loads(z.read("modelos.json"))
        for d in lista:
            fila = m.Modelo.objects.get(tipo=d["tipo"], version=d["version"])
            assert (z.read(d["parametros"]) if d["parametros"] else None) == (bytes(fila.parametros) if fila.parametros else None)
    en_api = cli.get("/api/v1/modelos").json()
    assert [(d["tipo"], d["version"], d["activo"]) for d in lista] == [(x["tipo"], x["version"], x["activo"]) for x in en_api]

    activo_antes = m.Modelo.objects.filter(activo=True).values_list("pk", flat=True).first()
    prueba = dict(lista[-1], tipo="regla", version=9999, activo=False, parametros=None, creado="2020-01-02T03:04:05+00:00")
    otro = tmp_path / "prueba.zip"
    with zipfile.ZipFile(otro, "w") as z:
        z.writestr("modelos.json", json.dumps([prueba]))
    try:
        for _ in range(2):   # dos veces: la segunda actualiza, no duplica
            call_command("importar_modelos", str(otro), stdout=io.StringIO())
        fila = m.Modelo.objects.get(tipo="regla", version=9999)
        assert fila.creado.year == 2020 and not fila.activo and fila.exactitud == prueba["exactitud"]
        assert m.Modelo.objects.filter(activo=True).values_list("pk", flat=True).first() == activo_antes
    finally:
        m.Modelo.objects.filter(tipo="regla", version=9999).delete()
