"""Pasos 1, 3, 5 y el análisis completo (metadatos, calidad, superposición y analisis.py), sin base de datos ni red.

Se usan cielos simulados con respuesta conocida (simulador.py): la orientación verdadera de la cámara se sabe, así
que se puede comprobar que lo dibujado cae donde debe."""
import io
import math
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pytest
from PIL import Image

from sothix.services.ia import analisis, astronomia, calidad, metadatos, segmentacion, simulador, superposicion
from sothix.services.ia.camara import ejes_locales, local_a_cielo, proyectar
from sothix.services.ia.catalogo import desde_csv, vector

CAT = desde_csv()
FOTOS = Path(__file__).with_name("fotos")


def _jpeg(gris: np.ndarray, exif: Image.Exif | None = None) -> bytes:
    rgb = np.stack([gris * 0.85, gris * 0.92, gris * 1.1], axis=-1)
    buf = io.BytesIO()
    Image.fromarray((np.clip(rgb, 0, 1) * 255).astype(np.uint8), "RGB").save(buf, "JPEG", quality=95,
                                                                              exif=exif or Image.Exif())
    return buf.getvalue()


def _exif() -> Image.Exif:
    exif = Image.Exif()
    exif[271], exif[272] = "Marca", "Modelo X"
    foto = exif.get_ifd(0x8769)
    foto[36867], foto[36881], foto[41989] = "2026:12:28 21:05:00", "-06:00", 26
    foto[33434], foto[33437], foto[34855] = 1 / 2000, 1.8, 50        # tiempo, diafragma e ISO de una foto a pleno sol
    gps = exif.get_ifd(0x8825)
    gps[1], gps[2], gps[3], gps[4] = "N", (19.0, 21.0, 36.0), "W", (99.0, 21.0, 0.0)
    return exif


def test_metadatos_del_exif_y_el_formulario_manda():
    contenido = _jpeg(np.full((60, 80), 0.1), _exif())
    md = metadatos.leer_metadatos(contenido)
    assert md.fecha == datetime(2026, 12, 28, 21, 5, tzinfo=md.fecha.tzinfo) and md.fecha.utcoffset().total_seconds() == -6 * 3600
    assert md.lat == pytest.approx(19.36) and md.lon == pytest.approx(-99.35) and md.camara == "Marca Modelo X"
    assert md.campo_deg() == pytest.approx(69.4, abs=0.1)   # focal de 26 mm → unos 69°
    assert md.exposicion == pytest.approx(13.7, abs=0.1)    # log2(1.8² · 2000 · 100 / 50)
    md = metadatos.combinar(md, fecha="2026-12-29T22:00", lat=20.0, lon=-100.0, rumbo=370, altura=45, giro=190)
    assert md.fecha.hour == 22 and md.lat == 20.0 and md.rumbo == 10.0 and md.giro == -170.0 and md.origen == "mixto"
    assert metadatos.combinar(metadatos.Metadatos(), campo=60).campo_deg() == pytest.approx(60, abs=0.1)


@pytest.mark.parametrize(("ajustes", "esperada"), [
    ({33434: 10, 33437: 1.8, 34855: 3200}, -6.6),            # 10 segundos bajo las estrellas
    ({33434: 0.05, 33437: 1.8, 34855: (800, 800)}, 3.0),     # una calle de noche; algunas cámaras guardan el ISO dos veces
    ({33434: 0.05, 33437: 1.8}, None), ({33434: 0, 33437: 1.8, 34855: 100}, None), ({33434: 0.05, 33437: float("nan"), 34855: 100}, None),
])
def test_cuanta_luz_habia(ajustes, esperada):
    assert metadatos._exposicion(ajustes) == esperada


def test_la_hora_es_la_del_lugar():
    """Si la foto o la persona dicen la hora sin decir de dónde, es la del reloj de ese lugar: en Cancún son las 9 una hora
    antes que en la Ciudad de México."""
    def hora_mundial(**datos):
        return metadatos.combinar(metadatos.leer_metadatos(_jpeg(np.full((60, 80), 0.1), exif)), **datos).fecha.astimezone(UTC).hour

    exif = _exif()
    del exif.get_ifd(0x8769)[36881]                          # la cámara no guardó su zona horaria
    assert hora_mundial() == 3                               # 21:05 en el centro de México
    assert hora_mundial(lat=21.16, lon=-86.85) == 2          # 21:05 en Cancún
    assert hora_mundial(lat=32.5, lon=-117.0) == 5           # 21:05 en Tijuana, en invierno
    assert hora_mundial(lat=40.4, lon=-3.7) == 21            # Madrid no está en la lista: su hora sale de la longitud
    assert metadatos.combinar(metadatos.Metadatos(), fecha="2026-12-28T21:00", lat=21.16, lon=-86.85).fecha.utcoffset() \
        == timedelta(hours=-5)


def test_foto_invalida_y_heic():
    with pytest.raises(metadatos.FotoInvalida):
        metadatos.preparar(b"esto no es una foto")
    with pytest.raises(metadatos.FotoInvalida, match="HEIC"):
        metadatos.preparar(b"\x00\x00\x00\x18ftypheic" + b"\x00" * 40)


def test_preparar_endereza_y_reduce():
    img = Image.new("RGB", (4000, 3000), (10, 10, 30))
    buf = io.BytesIO()
    exif = Image.Exif()
    exif[0x0112] = 6   # orientación: girada 90°
    img.save(buf, "JPEG", exif=exif)
    foto = metadatos.preparar(buf.getvalue())
    assert (foto.ancho, foto.alto) == (768, 1024) and foto.tamano_original == (4000, 3000)


def test_jpeg_de_celular_con_varias_imagenes():
    """Los iPhone («Más compatible») y muchos Android guardan un JPEG con una segunda imagen para el HDR (formato MPO).
    Se debe leer la primera, que es la foto, con sus datos EXIF."""
    foto, extra = Image.new("RGB", (400, 300), (10, 20, 60)), Image.new("RGB", (100, 75), (255, 255, 255))
    exif = Image.Exif()
    exif[metadatos.MARCA] = "Apple"
    buf = io.BytesIO()
    foto.save(buf, "MPO", save_all=True, append_images=[extra], exif=exif)
    assert Image.open(io.BytesIO(buf.getvalue())).format == "MPO"
    lista = metadatos.preparar(buf.getvalue())
    assert lista.tamano_original == (400, 300) and lista.rgb.mean() < 0.2
    assert "Apple" in metadatos.leer_metadatos(buf.getvalue()).camara


def test_calidad_difusa_ordena_los_cielos():
    ciudad = calidad.evaluar(0.35, magnitud=2.5, fase_clave="noche")
    campo = calidad.evaluar(0.05, magnitud=5.8, fase_clave="noche")
    assert ciudad["categoria"] == "urbano" and campo["categoria"] == "muy oscuro" and ciudad["indice"] < campo["indice"]
    assert all(r["fuerza"] > 0 for r in campo["reglas"])
    assert not calidad.evaluar(0.6, magnitud=2.0, fase_clave="dia")["aplica"]
    for q in (ciudad, campo):   # el número de la pantalla y el de Oracle son el mismo, con dos decimales
        assert q["indice"] == round(q["indice"], 2) and f"{q['indice']:.2f}" in q["mensaje"]


def test_un_cielo_sin_reconocer_no_se_califica():
    """Puntos de luz al azar, como los que deja una noche nublada: no se reconocen y entonces no se dice si el cielo es
    urbano o rural, ni en la pantalla ni en lo que se guarda en Oracle."""
    rng = np.random.default_rng(3)
    gris = rng.normal(0.05, 0.004, (600, 800))
    y, x = np.mgrid[0:600, 0:800]
    for cx, cy in rng.uniform([20, 20], [780, 580], (40, 2)):
        gris += 0.5 * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / 4)
    r = analisis.analizar(_jpeg(gris), CAT)
    assert not r.respuesta["reconocida"] and r.registro["estrellas_detectadas"] >= 10
    assert r.respuesta["calidad"] is None and r.registro["calidad"] is None and r.registro["indice_calidad"] is None
    assert [p["n"] for p in r.respuesta["pasos"]] == [1, 2, 3, 4, 5, 6]
    assert "No califico" in r.respuesta["pasos"][4]["resumen"]
    assert "estrellas" not in r.respuesta["pasos"][2]["resumen"]       # mientras no se reconozcan, son puntos de luz


def test_magnitud_limite_con_regla_de_brillos():
    mags = np.array([1.0, 2.0, 3.0, 4.0, 5.0])
    flujos = 10 ** (-0.4 * (mags - 10))   # cero = 10
    lim = calidad.magnitud_limite(np.append(flujos, 10 ** (-0.4 * (6.0 - 10))), flujos, mags)
    assert lim["cero"] == pytest.approx(10, abs=0.01) and lim["magnitud"] == pytest.approx(5.9, abs=0.2)
    assert calidad.magnitud_limite([1.0], [1.0], [2.0]) is None


@pytest.mark.parametrize(("momento", "fase"), [
    ("2026-12-22T00:10", "gibosa creciente"), ("2026-12-24T12:00", "luna llena"),
    ("2026-12-27T00:10", "gibosa menguante"), ("2026-12-30T03:00", "cuarto menguante"),
    ("2027-01-02T05:00", "menguante"), ("2027-01-07T12:00", "luna nueva"),
    ("2027-01-11T20:00", "creciente"), ("2027-01-25T20:00", "gibosa menguante")])
def test_la_luna_crece_y_mengua(momento, fase):
    """Antes de la luna llena crece y después mengua, aunque se vea igual de iluminada (hora del centro de México)."""
    fecha = datetime.fromisoformat(momento).replace(tzinfo=ZoneInfo("America/Mexico_City"))
    assert astronomia.cielo(fecha, 19.36, -99.35)["luna"]["fase_lunar"] == fase
    assert astronomia.cielo(fecha)["luna"]["fase_lunar"] == fase      # y sin lugar dice lo mismo


def test_planetas_luna_y_sol_sin_red():
    c = astronomia.cielo(datetime(2026, 12, 28, 21, 0, tzinfo=ZoneInfo("America/Mexico_City")), 19.36, -99.35)
    assert c["fase_clave"] == "noche" and len(c["planetas"]) == 7
    jupiter = next(p for p in c["planetas"] if p["nombre"] == "Júpiter")
    assert jupiter["magnitud"] < -2 and jupiter["sobre_horizonte"] is not None and -90 < jupiter["alt"] < 90
    assert 0 <= c["luna"]["iluminacion"] <= 1 and c["luna"]["fase_lunar"]
    sin_lugar = astronomia.cielo(datetime(2026, 12, 28, 21, 0, tzinfo=ZoneInfo("UTC")))
    assert sin_lugar["fase"] is None and "alt" not in sin_lugar["planetas"][0]


def test_superposicion_dibuja_las_lineas_donde_estan_las_estrellas():
    rng = np.random.default_rng(7)
    sim = simulador.simular(CAT, rng, campo=60, m_lim=5.0)
    capas = superposicion.capas(sim.R, sim.camara, CAT)
    assert capas["lineas"] and capas["estrellas"]
    xy, dentro = proyectar(sim.R, sim.camara, CAT.vec)
    k = int(np.flatnonzero(dentro)[0])
    hip = int(CAT.hip[k])
    dibujada = next(e for e in capas["estrellas"] if e["hip"] == hip) if CAT.magnitud[k] <= 5 else None
    if dibujada:
        assert math.hypot(dibujada["x"] - xy[k, 0], dibujada["y"] - xy[k, 1]) < 0.2
    for linea in capas["lineas"]:
        for tramo in linea["tramos"]:
            assert len(tramo) >= 2


def test_analisis_completo_de_una_foto_simulada():
    rng = np.random.default_rng(11)
    sim = simulador.simular(CAT, rng, ancho=1024, alto=768, campo=62, m_lim=5.0, falsas=2)
    gris, _ = simulador.dibujar(sim, rng)
    r = analisis.analizar(_jpeg(gris), CAT, fecha="2026-12-28T21:00", lat=19.36, lon=-99.35)
    a = r.respuesta
    assert a["reconocida"] and a["modo"] == "a ciegas", a["mensaje"]
    assert [p["n"] for p in a["pasos"]] == [1, 2, 3, 4, 5, 6]
    assert [p["verbo"] for p in a["pasos"]] == ["Ve", "Ve", "Reconoce", "Reconoce", "Explica", "Explica"]
    assert all(p["segundos"] >= 0 and all(modulo.endswith(".py") for modulo in p["modulos"]) for p in a["pasos"])
    assert sum(p["segundos"] for p in a["pasos"]) == pytest.approx(a["segundos"], abs=0.1)
    ganador = a["pasos"][3]["datos"]["triangulo"]       # tres puntos de la foto y las tres estrellas que les tocan
    reales = proyectar(sim.R, sim.camara, vector([e["ra"] for e in ganador["estrellas"]], [e["dec"] for e in ganador["estrellas"]]))[0]
    assert np.hypot(*(reales - np.array(ganador["puntos"])).T).max() < 5
    assert all(t["coinciden"] < ganador["coinciden"] for t in a["pasos"][3]["datos"]["descartados"])
    eje = sim.R[:, 2]
    v = np.array([math.cos(math.radians(a["centro"]["dec"])) * math.cos(math.radians(a["centro"]["ra"])),
                  math.cos(math.radians(a["centro"]["dec"])) * math.sin(math.radians(a["centro"]["ra"])),
                  math.sin(math.radians(a["centro"]["dec"]))])
    assert math.degrees(math.acos(min(1, float(v @ eje)))) < 0.3      # apunta a donde apuntaba la cámara
    assert r.registro["estrellas_reconocidas"] == len(a["estrellas"]) >= 8
    assert r.registro["error_px"] < 1.5 and a["capas"]["lineas"] and a["calidad"]["aplica"]


def test_si_la_brujula_se_equivoca_mucho_se_busca_a_ciegas():
    """La brújula del celular puede fallar por decenas de grados (cerca de metales). Aquí apunta a más de 60° de donde
    apuntaba la cámara: la búsqueda guiada no encuentra nada cerca y el sistema vuelve a buscar sin la brújula."""
    rng = np.random.default_rng(11)
    sim = simulador.simular(CAT, rng, ancho=1024, alto=768, campo=62, m_lim=5.0, falsas=2)
    gris, _ = simulador.dibujar(sim, rng)
    md = metadatos.combinar(metadatos.Metadatos(), fecha="2026-12-28T21:00", lat=19.36, lon=-99.35)
    local = local_a_cielo(md.fecha, 19.36, -99.35)

    def lejania(rumbo):
        eje = (local @ ejes_locales(rumbo, 45.0, 0.0))[:, 2]
        return math.degrees(math.acos(float(np.clip(eje @ sim.R[:, 2], -1, 1))))

    rumbo = max(range(0, 360, 15), key=lejania)
    assert lejania(rumbo) > 60
    r = analisis.analizar(_jpeg(gris), CAT, fecha="2026-12-28T21:00", lat=19.36, lon=-99.35, rumbo=rumbo,
                          altura=45.0, giro=0.0)
    assert r.respuesta["reconocida"] and r.respuesta["modo"] == "a ciegas", r.respuesta["mensaje"]


class _NoVeCielo(segmentacion.Modelo):
    """Un modelo que nunca encuentra cielo, como le pasa a la red con una foto totalmente negra."""

    def probabilidad(self, rgb):
        return np.zeros(segmentacion.rejilla(*rgb.shape[:2]))


def test_un_cielo_negro_sin_nada_mas_tambien_se_analiza():
    """Foto real de un cielo negro lleno de estrellas, sin techos ni árboles: aunque el modelo no distinga el cielo, se
    busca en toda la foto. Con una foto que no es casi negra no se hace: ahí sí falta cielo."""
    r = analisis.analizar((FOTOS / "cielo" / "noche_estrellada.jpg").read_bytes(), CAT, _NoVeCielo("regla")).respuesta
    assert r["reconocida"] and len(r["estrellas"]) > 30, r["mensaje"]
    assert "toda la foto" in r["pasos"][1]["resumen"]
    r = analisis.analizar((FOTOS / "cielo" / "atardecer.jpg").read_bytes(), CAT, _NoVeCielo("regla")).respuesta
    assert not r["reconocida"] and "Casi no hay cielo" in r["mensaje"]


def test_una_foto_nocturna_que_sale_clara_no_se_descarta():
    """Con una exposición larga, el cielo de noche sale tan claro como el del atardecer. No se rechaza por eso."""
    rng = np.random.default_rng(12)
    sim = simulador.simular(CAT, rng, campo=65, m_lim=5.0)
    gris, _ = simulador.dibujar(sim, rng, fondo=0.46)
    r = analisis.analizar(_jpeg(gris), CAT).respuesta
    assert r["reconocida"] and r["pasos"][2]["datos"]["brillo_fondo"] > analisis.MAX_FONDO, r["mensaje"]


def test_foto_de_dia_y_documento_no_se_analizan():
    dia = np.full((300, 400), 0.75)
    r = analisis.analizar(_jpeg(dia), CAT)
    assert not r.respuesta["reconocida"] and "claro" in r.respuesta["mensaje"]
    raya = np.zeros((300, 400))
    raya[::20] = 1.0
    raya[:, ::20] = 1.0
    buf = io.BytesIO()
    Image.fromarray((raya * 255).astype(np.uint8)).convert("RGB").save(buf, "PNG")
    r = analisis.analizar(buf.getvalue(), CAT)
    assert not r.respuesta["reconocida"] and "captura" in r.respuesta["mensaje"]
