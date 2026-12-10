"""«Mira tu cielo» (RF-31, RF-32, RF-33): fotos sintéticas con EXIF conocido, generadas aquí mismo."""
import io
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ejemplos_tu_cielo as ej  # noqa: E402

from sothix.services.ia import tu_cielo as tc  # noqa: E402

HUIXQUILUCAN = (19.3612, -99.3478, 2700)
CDMX = (19.4326, -99.1332, 2240)
M87 = dict(nombre="M87*", tipo="agujero negro", ra=187.7059, dec=12.3911, prioridad=0.0)
ORION_NEBULOSA = dict(nombre="M42", tipo="nebulosa", ra=83.82, dec=-5.39, prioridad=0.5)


def foto_noche(n=40, con_exif=True, rumbo=90.0, **kw) -> bytes:
    lat, lon, alt = HUIXQUILUCAN
    datos = ej.exif("2026:12:07 23:00:00", "-06:00", lat, lon, alt, rumbo=rumbo) if con_exif else None
    return ej.jpeg(ej.cielo_nocturno(n=n, **kw), datos)


def foto_dia() -> bytes:
    lat, lon, alt = CDMX
    return ej.jpeg(ej.cielo_de_dia(), ej.exif("2026:12:07 13:00:00", "-06:00", lat, lon, alt))


def png(arr: np.ndarray) -> bytes:
    buf = io.BytesIO()
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8), "RGB").save(buf, "PNG")
    return buf.getvalue()


# ------------------------------------------------------------------ RF-31


def test_metadatos_y_fase_del_cielo():
    md = tc.leer_metadatos(foto_noche())
    assert md.origen == "exif" and md.camara == "SothiX Foto sintetica"
    assert md.fecha == datetime(2026, 12, 7, 23, 0, tzinfo=timezone(timedelta(hours=-6)))
    assert md.lat == pytest.approx(19.3612, abs=1e-4) and md.lon == pytest.approx(-99.3478, abs=1e-4)
    assert md.alt_m == pytest.approx(2700) and md.rumbo == pytest.approx(90) and md.focal_35mm == 26
    assert md.campo_deg() == pytest.approx(69.4, abs=0.1)  # 2·atan(36 / 52)

    c = tc.calcular_cielo(md.fecha, md.lat, md.lon, md.alt_m, rumbo=md.rumbo, campo_deg=md.campo_deg(),
                          objetos=[M87, ORION_NEBULOSA])
    assert c["fase"] == "noche astronómica" and c["fase_clave"] == "noche" and c["sol"]["alt"] < -18
    assert {"alt", "az", "iluminacion", "sobre_horizonte"} <= set(c["luna"])
    nombres = [o["nombre"] for o in c["objetos"]]
    assert "M42" in nombres and "M87*" not in nombres  # en diciembre a las 23 h Orión está arriba y Virgo no
    m42 = next(o for o in c["objetos"] if o["nombre"] == "M42")
    assert m42["alt"] > 0 and m42["direccion"] in {"este", "sureste"}
    assert m42["en_tu_direccion"] == (abs(m42["az"] - 90) <= md.campo_deg() / 2)  # la cámara miraba al este
    if c["constelaciones"]:  # el atlas d3-celestial está en frontend/public/datos
        arriba = {x["nombre"] for x in c["constelaciones"]}
        assert {"Orión", "Tauro"} <= arriba and "Escorpio" not in arriba
        assert all(x["alt"] >= 0 for x in c["constelaciones"])
        assert "Orión" in c["constelaciones_en_tu_direccion"]

    md_dia = tc.leer_metadatos(foto_dia())
    c_dia = tc.calcular_cielo(md_dia.fecha, md_dia.lat, md_dia.lon, md_dia.alt_m)
    assert c_dia["fase"] == "de día" and c_dia["sol"]["alt"] > 30 and c_dia["rumbo"] is None


def test_sin_exif_pide_fecha_y_lugar():
    sin = foto_noche(con_exif=False)
    assert tc.leer_metadatos(sin).origen == "ninguno"
    with pytest.raises(tc.FaltanDatos) as e:
        tc.analizar(sin)
    assert e.value.faltan == ["fecha", "lugar"]
    tesh = tc.lugar("tesh")
    r = tc.analizar(sin, fecha="2026-12-07T23:00", lat=tesh["lat"], lon=tesh["lon"], alt_m=tesh["elev"],
                    zona=tesh["zona"])
    assert r["metadatos"]["origen"] == "formulario" and r["metadatos"]["fecha"] == "2026-12-07T23:00:00-06:00"
    assert r["cielo"]["fase_clave"] == "noche"
    assert {x["id"] for x in tc.lugares()} >= {"cdmx", "tesh", "san-pedro-martir", "guillermo-haro"}


def test_heic_y_archivos_que_no_son_imagen_se_rechazan():
    heic = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 64
    with pytest.raises(tc.FotoInvalida, match="JPEG"):
        tc.leer_metadatos(heic)
    with pytest.raises(tc.FotoInvalida):
        tc.mirar_foto(b"esto no es una imagen")


# ------------------------------------------------------------------ RF-32


def test_detecta_estrellas_e_indice_difuso():
    f = tc.mirar_foto(foto_noche(n=40))
    assert abs(f["n_estrellas"] - 40) <= 2
    assert f["brillo_fondo"] < 0.12 and f["aspecto"] == "cielo oscuro"
    assert f["imagen_marcada"].startswith("data:image/png;base64,")
    assert max(f["tamano_analisis"]) <= tc.LADO_ANALISIS
    e = f["estrellas"][0]
    assert {"x", "y", "brillo"} <= set(e) and 0 <= e["x"] <= f["tamano_analisis"][0]

    osc = tc.indice_oscuridad(f["n_estrellas"], f["brillo_fondo"], "noche astronómica", f["aspecto"])
    assert osc["aplica"] and osc["categoria"] in {"rural", "muy oscuro"} and 0.55 <= osc["indice"] <= 1
    assert osc["coincide"] is True and osc["reglas"]
    assert set(osc["pertenencias"]["estrellas"]) == {"pocas", "algunas", "muchas"}
    assert osc["pertenencias"]["brillo"]["oscuro"] == 1.0

    # Ciudad: fondo anaranjado y brillante con muy pocas estrellas → urbano.
    assert tc.indice_oscuridad(3, 0.5, "noche")["categoria"] == "urbano"
    assert tc.indice_oscuridad(90, 0.04, "noche")["categoria"] == "muy oscuro"
    ciudad = np.zeros((600, 800, 3)) + np.array([0.42, 0.30, 0.18])
    fc = tc.mirar_foto(png(ciudad))
    assert fc["aspecto"] == "nublado o con luz" and fc["n_estrellas"] == 0

    # De día el índice no aplica, y una foto clara «de noche» no coincide con lo calculado.
    fd = tc.mirar_foto(foto_dia())
    assert fd["aspecto"] == "cielo claro" and fd["n_estrellas"] == 0
    assert tc.indice_oscuridad(0, fd["brillo_fondo"], "dia", fd["aspecto"])["aplica"] is False
    noche_clara = tc.indice_oscuridad(0, fd["brillo_fondo"], "noche", fd["aspecto"])
    assert noche_clara["coincide"] is False and "hora" in noche_clara["nota"]


def test_la_luna_y_las_luces_no_cuentan_como_estrellas():
    img = np.asarray(ej.cielo_nocturno(n=25), dtype=np.float32) / 255
    y, x = np.mgrid[0:img.shape[0], 0:img.shape[1]]
    img[(x - 1300) ** 2 + (y - 250) ** 2 < 90 ** 2] = 0.95   # la Luna: un disco enorme
    img[1000:1012, 100:700] = 0.9                               # un foco alargado (un edificio, un cable)
    f = tc.mirar_foto(png(img))
    assert f["rechazadas"]["grandes"] >= 1
    assert abs(f["n_estrellas"] - 25) <= 3


def test_analisis_completo_y_rapido_con_foto_de_12_mp():
    import time
    grande = ej.jpeg(ej.cielo_nocturno(n=60, ancho=4000, alto=3000),
                     ej.exif("2026:12:07 23:00:00", "-06:00", *HUIXQUILUCAN))
    t = time.perf_counter()
    r = tc.analizar(grande, objetos=[M87, ORION_NEBULOSA])
    assert time.perf_counter() - t < 5
    assert r["metadatos"]["origen"] == "exif" and abs(r["foto"]["n_estrellas"] - 60) <= 3
    assert r["oscuridad"]["categoria"] in {"rural", "muy oscuro"} and r["resumen"].startswith("Noche astronómica")
    assert len(r["limites"]) >= 2


# ------------------------------------------------------------------ RF-33


class _ClienteApi:
    """Las rutas se prueban a través de la app real de Django (/api/v1/...), como el resto de la API."""

    def __init__(self):
        from starlette.testclient import TestClient

        from sothix_web.asgi import application
        self.c = TestClient(application)

    def get(self, ruta: str):
        return self.c.get("/api/v1" + ruta)

    def post(self, ruta: str, data=None, FILES=None, headers=None):  # noqa: N803 (mismo nombre que el cliente de Ninja)
        archivos = {k: (f.name, f.read(), f.content_type) for k, f in (FILES or {}).items()}
        return self.c.post("/api/v1" + ruta, data=data, files=archivos, headers=headers)


@pytest.fixture(scope="module")
def cliente():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sothix_web.settings")
    return _ClienteApi()


def test_guarda_observacion_sin_foto(cliente):
    from django.db import models

    from sothix_web.models import ObservacionCielo

    # Ningún campo del modelo puede guardar una imagen.
    assert not any(isinstance(f, models.BinaryField | models.FileField) for f in ObservacionCielo._meta.get_fields())
    foto = foto_noche(n=40)
    sin_cabecera = cliente.post("/tu-cielo", FILES={"foto": _archivo(foto)})
    assert sin_cabecera.status_code == 403

    r = cliente.post("/tu-cielo", data={"guardar": "true"}, FILES={"foto": _archivo(foto)}, headers={"X-SothiX": "1"})
    assert r.status_code == 200, r.content
    cuerpo = r.json()
    assert cuerpo["guardada"]["ok"] is True
    oid = cuerpo["guardada"]["id"]
    try:
        o = ObservacionCielo.objects.get(id=oid)
        assert (o.lat, o.lon) == (19.36, -99.35)  # redondeado a ~1 km
        assert o.fase == "noche astronómica" and o.origen == "exif" and abs(o.estrellas - 40) <= 2
        assert o.categoria in {"rural", "muy oscuro"} and "Orión" in o.constelaciones
        resumen = cliente.get("/tu-cielo/observaciones?n=5").json()
        assert resumen["total"] >= 1 and any(x["id"] == oid for x in resumen["observaciones"])
        assert "foto" not in resumen["observaciones"][0]
    finally:
        ObservacionCielo.objects.filter(id=oid).delete()

    # Sin consentimiento no se guarda nada.
    r = cliente.post("/tu-cielo", FILES={"foto": _archivo(foto)}, headers={"X-SothiX": "1"})
    assert r.status_code == 200 and r.json()["guardada"] is None


def test_ruta_pide_datos_y_valida_tamano_y_tipo(cliente):
    h = {"X-SothiX": "1"}
    r = cliente.post("/tu-cielo", FILES={"foto": _archivo(foto_noche(con_exif=False))}, headers=h)
    assert r.status_code == 422 and r.json()["faltan"] == ["fecha", "lugar"]
    r = cliente.post("/tu-cielo", data={"fecha": "2026-12-07T23:00", "lugar": "tesh"},
                     FILES={"foto": _archivo(foto_noche(con_exif=False))}, headers=h)
    assert r.status_code == 200 and r.json()["metadatos"]["origen"] == "formulario"
    grande = _archivo(b"\xff\xd8" + b"0" * (5 * 1024 * 1024 + 10))
    assert cliente.post("/tu-cielo", FILES={"foto": grande}, headers=h).status_code == 413
    heic = _archivo(b"\x00\x00\x00\x18ftypheic" + b"\x00" * 64, "foto.heic", "image/heic")
    assert cliente.post("/tu-cielo", FILES={"foto": heic}, headers=h).status_code == 415
    lugares = cliente.get("/tu-cielo/lugares").json()
    assert any(x["id"] == "tesh" for x in lugares)


def test_rumbo_del_celular(cliente):
    """RF-36: la brújula del celular (campo `rumbo`) manda sobre el EXIF y marca lo que hay en esa dirección."""
    h = {"X-SothiX": "1"}
    r = cliente.post("/tu-cielo", data={"fecha": "2026-12-07T23:00", "lat": "19.3612", "lon": "-99.3478", "rumbo": "180"},
                     FILES={"foto": _archivo(foto_noche(con_exif=False))}, headers=h)
    assert r.status_code == 200
    j = r.json()
    assert j["metadatos"]["rumbo"] == 180 and j["metadatos"]["rumbo_origen"] == "celular"
    assert j["cielo"]["rumbo"] == 180
    assert all(c["en_tu_direccion"] is not None for c in j["cielo"]["constelaciones"])
    al_sur = [c for c in j["cielo"]["constelaciones"] if c["en_tu_direccion"]]
    assert al_sur and all(c["cobertura_foto"] >= 0.01 for c in al_sur)  # cada una ocupa al menos el 1 % del cuadro
    assert j["cielo"]["altura"] is None and j["metadatos"]["altura"] is None  # sin giroscopio solo se compara el azimut
    # El rumbo del celular manda sobre el del EXIF (la foto de ejemplo trae 90°).
    r = cliente.post("/tu-cielo", data={"rumbo": "270"}, FILES={"foto": _archivo(foto_noche())}, headers=h)
    assert r.json()["metadatos"]["rumbo"] == 270
    r = cliente.post("/tu-cielo", data={"rumbo": "400"}, FILES={"foto": _archivo(foto_noche())}, headers=h)
    assert r.status_code == 422


# --------------------------------------------- planetas, Luna y la proyección de la cámara (RF-36)

CDMX_HOY = datetime(2026, 12, 10, 19, 0, tzinfo=timezone(timedelta(hours=-6)))  # tarde-noche del 10 de diciembre


def _hoy(**kw):
    return tc.calcular_cielo(CDMX_HOY, 19.43, -99.13, 2240, campo_deg=69.4, aspecto=(3, 4), **kw)


def test_los_siete_planetas_y_la_luna_con_su_constelacion():
    """Mercurio a Neptuno salen con altura, rumbo y constelación; se_ve exige Sol bajo, altura y distancia al Sol."""
    c = _hoy()
    assert {p["nombre"] for p in c["planetas"]} == {"Mercurio", "Venus", "Marte", "Júpiter", "Saturno", "Urano", "Neptuno"}
    saturno = next(p for p in c["planetas"] if p["nombre"] == "Saturno")
    assert saturno["sobre_horizonte"] and saturno["se_ve"] and saturno["como_verlo"] == "a simple vista"
    assert saturno["constelacion"] in {"Ballena", "Piscis"} and 60 < saturno["alt"] < 75
    neptuno = next(p for p in c["planetas"] if p["nombre"] == "Neptuno")
    assert neptuno["constelacion"] == "Piscis" and neptuno["como_verlo"] == "con telescopio"
    venus = next(p for p in c["planetas"] if p["nombre"] == "Venus")
    assert not venus["sobre_horizonte"] and not venus["se_ve"]  # ya se ocultó con el Sol
    assert all(p["en_tu_direccion"] is None for p in c["planetas"])  # sin brújula no se sabe hacia dónde se apuntó
    assert c["luna"]["constelacion"] and 0 <= c["luna"]["iluminacion"] <= 0.1  # Luna casi nueva: muy delgada
    # De día ningún planeta «se ve», aunque estén sobre el horizonte.
    dia = tc.calcular_cielo(datetime(2026, 12, 10, 11, 45, tzinfo=timezone(timedelta(hours=-6))), 19.43, -99.13, 2240)
    assert not any(p["se_ve"] for p in dia["planetas"])


def test_datos_de_saturno_como_en_stellarium():
    """Cada planeta trae brillo, distancia, tamaño, parte iluminada y horario (sale, culmina, se oculta)."""
    c = tc.calcular_cielo(datetime(2026, 12, 10, 12, 22, tzinfo=timezone(timedelta(hours=-6))), 19.36, -99.35, 2700)
    saturno = next(p for p in c["planetas"] if p["nombre"] == "Saturno")
    assert 0.0 <= saturno["magnitud"] <= 1.6                        # se ve como una estrella brillante, de magnitud ~+1
    assert 8.5 <= saturno["distancia_ua"] <= 10.0 and 70 <= saturno["distancia_luz_min"] <= 85
    assert 16 <= saturno["diametro_arcseg"] <= 20 and saturno["iluminacion"] == 1.0
    assert -12 <= saturno["inclinacion_anillos"] <= 0                # anillos casi de canto, vistos por el sur
    assert not saturno["sobre_horizonte"] and saturno["alt"] < -15   # a mediodía todavía no sale
    assert saturno["sale"] == "13:48" and saturno["culmina"].startswith("19:5")
    assert saturno["se_oculta"].endswith("(mañana)") and 70 < saturno["culmina_alt"] < 72
    # Los brillos de los demás, dentro de lo conocido para diciembre de 2026.
    mag = {p["nombre"]: p["magnitud"] for p in c["planetas"]}
    assert -5.0 < mag["Venus"] < -3.5 and -3.2 < mag["Júpiter"] < -1.8 and 5.0 < mag["Urano"] < 6.2 and 7.4 < mag["Neptuno"] < 8.4
    assert {p["nombre"] for p in c["planetas"] if p["iluminacion"] < 1} >= {"Venus", "Mercurio", "Marte"}
    luna = c["luna"]
    assert luna["sale"] and luna["culmina"] and luna["se_oculta"]


def test_piscis_y_saturno_caen_en_la_foto_si_se_apunta_al_sur_arriba():
    """El caso de la persona: apuntando al sur, 60° sobre el horizonte, Piscis y Saturno están en la foto."""
    c = _hoy(rumbo=165, altura=60)
    foto = c["en_tu_foto"]
    assert "Piscis" in foto["constelaciones"] and "Saturno" in foto["planetas"]
    assert foto["luna"] is False and foto["sol"] is False
    assert foto["objetos"] == [] and foto["n_objetos"] == 0  # no se pasaron objetos de SothiX
    assert c["campo_ancho_deg"] == pytest.approx(54.9, abs=0.1) and c["campo_alto_deg"] == pytest.approx(69.4, abs=0.1)
    piscis = next(x for x in c["constelaciones"] if x["nombre"] == "Piscis")
    assert piscis["abrev"] == "Psc" and piscis["cobertura_foto"] > 0.1  # llena más de una décima de la foto
    # Hacia el norte, a 30° sobre el horizonte (el cuadro llega a 65°, sin pasar el cenit), no hay ni Piscis ni Saturno.
    norte = _hoy(rumbo=0, altura=30)["en_tu_foto"]
    assert "Piscis" not in norte["constelaciones"] and "Saturno" not in norte["planetas"]
    # Y con el celular vertical a 60° al norte el cuadro pasa el cenit (94°): ahí sí entra la parte alta de Piscis.
    assert "Piscis" in _hoy(rumbo=0, altura=60)["en_tu_foto"]["constelaciones"]


def test_la_inclinacion_de_la_camara_cambia_lo_que_cae_en_la_foto():
    """Con la brújula sola Saturno cuenta aunque la cámara mire al horizonte; con la inclinación, no."""
    sin_altura = _hoy(rumbo=145)["en_tu_foto"]
    horizonte = _hoy(rumbo=145, altura=0)["en_tu_foto"]
    arriba = _hoy(rumbo=145, altura=68)["en_tu_foto"]
    assert "Saturno" in sin_altura["planetas"]       # solo azimut: no sabe qué tan arriba se apuntó
    assert "Saturno" not in horizonte["planetas"]    # Saturno está a 68° y el cuadro llega a ±35° del horizonte
    assert "Saturno" in arriba["planetas"]           # apuntando a su altura queda en el centro


def test_proyeccion_de_la_camara():
    """en_campo: el centro está dentro, lo opuesto no, el azimut da la vuelta (350° y 10°) y el cuadro es más angosto de lado."""
    assert tc.en_campo(90, 30, rumbo=90, altura=30, ancho=60, alto=45).item()                    # el centro
    assert not tc.en_campo(270, 30, rumbo=90, altura=30, ancho=60, alto=45).item()               # detrás de la cámara
    assert tc.en_campo(5, 10, rumbo=355, altura=10, ancho=40, alto=30).item()                   # cruza el norte
    assert tc.en_campo(100, 30, rumbo=90, altura=30, ancho=60, alto=20).item()                   # 10° a un lado: cabe
    assert not tc.en_campo(90, 45, rumbo=90, altura=30, ancho=60, alto=20).item()                # 15° arriba: alto/2 = 10°
    assert not tc.en_campo(90, -5, rumbo=90, altura=-5, ancho=60, alto=45).item()                # bajo el horizonte nunca cuenta
    assert tc.en_campo(0, 88, rumbo=0, altura=90, ancho=60, alto=45).item()                      # cámara al cenit
    assert not tc.en_campo(250, 60, rumbo=None, altura=None, ancho=60, alto=45).any()            # sin brújula, nada
    assert tc.campo_de_foto(69.4, (3, 4)) == pytest.approx((54.9, 69.4), abs=0.1)                # vertical: el lado largo es el alto
    assert tc.campo_de_foto(69.4, (4, 3)) == pytest.approx((69.4, 54.9), abs=0.1)                # horizontal


def test_constelaciones_por_area_incluyen_las_grandes():
    """El cielo visible se reparte entre las constelaciones por su área; las coberturas suman 1 y están ordenadas."""
    c = _hoy()
    cob = [x["cobertura"] for x in c["constelaciones"]]
    assert sum(cob) == pytest.approx(1.0, abs=0.01) and cob == sorted(cob, reverse=True)
    nombres = {x["nombre"] for x in c["constelaciones"]}
    assert {"Piscis", "Pegaso", "Acuario", "Ballena"} <= nombres
    assert "Toro" not in nombres and "Peces" not in nombres  # el zodiaco con su nombre común


def test_altura_del_celular_en_la_ruta(cliente):
    """RF-36: `altura` (inclinación) viaja con `rumbo`, se valida entre −90 y 90 y define el cuadro de la foto."""
    h = {"X-SothiX": "1"}
    datos = {"fecha": "2026-12-10T19:00", "lat": "19.43", "lon": "-99.13", "rumbo": "165", "altura": "60"}
    r = cliente.post("/tu-cielo", data=datos, FILES={"foto": _archivo(foto_noche(con_exif=False))}, headers=h)
    assert r.status_code == 200
    j = r.json()
    assert j["metadatos"]["altura"] == 60 and j["cielo"]["altura"] == 60
    foto = j["cielo"]["en_tu_foto"]
    assert "Piscis" in foto["constelaciones"] and len(j["cielo"]["planetas"]) == 7
    assert len(foto["objetos"]) <= 5 and foto["n_objetos"] >= len(foto["objetos"])  # la lista no crece sin límite
    assert "En tu foto" in j["resumen"] and "Saturno" in j["resumen"]
    r = cliente.post("/tu-cielo", data={**datos, "altura": "120"}, FILES={"foto": _archivo(foto_noche())}, headers=h)
    assert r.status_code == 422 and "altura" in r.json()["detail"]


def _archivo(contenido: bytes, nombre: str = "cielo.jpg", tipo: str = "image/jpeg"):
    from django.core.files.uploadedfile import SimpleUploadedFile
    return SimpleUploadedFile(nombre, contenido, content_type=tipo)


def test_captura_de_pantalla_no_es_cielo(cliente):
    """Una captura de la propia app ya no da «374 estrellas»: 422 no_es_cielo, sin pedir fecha ni lugar."""
    from pathlib import Path
    captura = (Path(__file__).parent / "fotos" / "no_cielo" / "captura_tucielo_oscuro.png").read_bytes()
    r = cliente.post("/tu-cielo", data={"fecha": "2026-12-07T23:00", "lugar": "tesh"},
                     FILES={"foto": _archivo(captura, "captura.png", "image/png")}, headers={"X-SothiX": "1"})
    assert r.status_code == 422
    j = r.json()
    assert j["no_es_cielo"] is True and j["razones"] and "faltan" not in j
