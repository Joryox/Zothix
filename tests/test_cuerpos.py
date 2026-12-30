"""La Luna, el Sol y los planetas (cuerpos.py): las 14 reglas, la corrección con la Luna y lo que se marca en la foto.

`prueba_luna.jpg` es una foto del equipo y no está en el repositorio: vive en guia_personal/ y su prueba se salta si no
está. Las demás pruebas usan una foto simulada con la Luna en el mismo lugar."""
import io
import math
from datetime import datetime
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pytest
from PIL import Image
from scipy import ndimage

from sothix.services.ia import analisis, astronomia, cuerpos, metadatos, simulador
from sothix.services.ia.camara import Camara, ejes_locales, local_a_cielo, proyectar
from sothix.services.ia.catalogo import desde_csv, vector
from sothix.services.ia.deteccion import Deteccion, LuzGrande, gris, luces_grandes
from sothix.services.ia.sol import PROPUESTAS, SE_PARECE, SE_PARECE_MUCHO, luz_del_sol, preparar, proponer

CAT = desde_csv()
RAIZ = Path(__file__).resolve().parents[1]
EJEMPLOS = RAIZ / "frontend" / "public" / "ejemplos"
PROPIA = RAIZ / "guia_personal" / "prueba_luna.jpg"
MEXICO = ZoneInfo("America/Mexico_City")
HUIXQUILUCAN, CDMX = dict(lat=19.36, lon=-99.35), dict(lat=19.43, lon=-99.13)
NOCHE = "2026-12-27T00:10"


@lru_cache
def _luna_simulada(x=239.0, y=337.0, ancho=498, alto=666, radio=28.0, fondo=0.06) -> bytes:
    """Un cielo nublado de noche con la Luna quemada y alargada por las nubes, como la de la foto del equipo."""
    rng = np.random.default_rng(1)
    fila, columna = np.mgrid[0:alto, 0:ancho]
    nubes = ndimage.gaussian_filter(rng.normal(0, 1, (alto, ancho)), 30)
    luz = 1.6 * np.exp(-((((columna - x) / radio) ** 2 + ((fila - y) / (0.65 * radio)) ** 2) ** 2))
    foto = np.clip(fondo + 0.02 * nubes / nubes.std() + luz + rng.normal(0, 0.004, (alto, ancho)), 0, 1)
    buf = io.BytesIO()
    Image.fromarray((np.stack([foto] * 3, -1) * 255).astype(np.uint8)).save(buf, "JPEG", quality=95)
    return buf.getvalue()


def _cielo(fecha: str, lugar: dict | None = HUIXQUILUCAN) -> dict:
    return astronomia.cielo(datetime.fromisoformat(fecha).replace(tzinfo=MEXICO), **(lugar or {}))


CON_BRUJULA = dict(fecha=NOCHE, **HUIXQUILUCAN, altura=38, giro=0)
CASOS = [   # datos que recibe, regla, comienzo de la respuesta
    (dict(fecha=NOCHE, **HUIXQUILUCAN), 8, "Parece la Luna, el satélite"),
    (dict(CON_BRUJULA, rumbo=86), 5, "Es la Luna"),
    (dict(CON_BRUJULA, rumbo=150), 6, "Parece la Luna, pero la brújula no coincide"),
    (dict(CON_BRUJULA, rumbo=86, altura=5), 7, "No es la Luna"),
    (dict(fecha="2026-12-27T20:00", **HUIXQUILUCAN), 4, "No es la Luna: a esa hora todavía no salía"),
    ({}, 9, "Parece la Luna"),
]


def _comprobar(foto: bytes, datos: dict, regla: int, comienza: str) -> dict:
    r = analisis.analizar(foto, CAT, **datos).respuesta
    assert not r["reconocida"] and r["mensaje"].startswith(comienza), r["mensaje"]
    assert r["luna"]["regla"] == regla and r["luna"]["porque"]
    vista = next((a for a in r["astros"] if a["nombre"] == "Luna" and a["visto"]), None)
    assert (vista is not None) == (regla not in (4, 7))
    if vista:
        assert math.hypot(vista["x"] - 239, vista["y"] - 337) <= 15
    return r


@pytest.mark.parametrize(("datos", "regla", "comienza"), CASOS)
def test_la_luna_en_una_foto_simulada(datos, regla, comienza):
    _comprobar(_luna_simulada(), datos, regla, comienza)


@pytest.mark.skipif(not PROPIA.exists(), reason="prueba_luna.jpg es del equipo y no va al repositorio")
@pytest.mark.parametrize(("datos", "regla", "comienza"), CASOS)
def test_la_luna_en_la_foto_del_equipo(datos, regla, comienza):
    _comprobar(PROPIA.read_bytes(), datos, regla, comienza)


def test_lo_que_dice_de_la_luna():
    r = _comprobar(_luna_simulada(), *CASOS[0])
    for dato in ("85 % iluminada", "gibosa menguante", "al este", "a 38° de altura", "más delgada"):
        assert dato in r["luna"]["detalle"], r["luna"]["detalle"]
    # Sin saber hacia dónde apuntaba la cámara no se dibuja nada más, y eso es lo que pregunta: un foco se vería igual.
    assert r["capas"] is None and len(r["astros"]) == 1 and r["modo"] == "sin reconocer"
    assert "hacia dónde apuntabas" in r["luna"]["pregunta"] and "foco" in r["luna"]["porque"]
    sin_datos = _comprobar(_luna_simulada(), *CASOS[5])
    assert "Cuándo y dónde" in sin_datos["luna"]["pregunta"] and sin_datos["luna"]["detalle"] is None
    solo_fecha = analisis.analizar(_luna_simulada(), CAT, fecha=NOCHE).respuesta["luna"]
    assert solo_fecha["regla"] == 9 and solo_fecha["pregunta"].startswith("¿Dónde")


def test_la_luna_corrige_la_brujula():
    """Con la brújula, la Luna sale como vista y Júpiter, que estaba unos 6° más abajo, solo como calculado. Aunque la
    brújula falle 20°, después de corregirla con la Luna todo queda donde iba."""
    bien = _comprobar(_luna_simulada(), *CASOS[1])
    mal = analisis.analizar(_luna_simulada(), CAT, **dict(CON_BRUJULA, rumbo=106, altura=41)).respuesta
    assert mal["luna"]["regla"] == 5
    for r in (bien, mal):
        assert r["modo"] == "corregida con la Luna" and r["capas"]["lineas"]
        luna, jupiter = (next(a for a in r["astros"] if a["nombre"] == n) for n in ("Luna", "Júpiter"))
        assert luna["visto"] and not jupiter["visto"] and jupiter["certeza"] is None
        px_por_grado = 666 / 2 / math.tan(math.radians(analisis.CAMPO_POR_OMISION / 2)) * math.pi / 180
        assert 5 < (jupiter["y"] - luna["y"]) / px_por_grado < 7.5 and abs(jupiter["x"] - luna["x"]) < 2 * px_por_grado


def test_si_la_brujula_no_coincide_no_se_dibuja_con_ella():
    r = _comprobar(_luna_simulada(), *CASOS[2])
    assert r["capas"] is None and r["modo"] == "sin reconocer" and "«Ajustar»" in r["luna"]["pregunta"]


@pytest.mark.parametrize("datos", [{}, dict(fecha=NOCHE, **CDMX), dict(fecha=NOCHE)])
def test_la_luna_junto_a_un_arbol(datos):
    """Foto real con muchas estrellas y la Luna. Sin fecha, casi seguro es ella; con una fecha que no es la de la foto, el
    sistema se da cuenta y no dibuja ni la Luna ni los planetas."""
    r = analisis.analizar((EJEMPLOS / "luna_arbol.jpg").read_bytes(), CAT, **datos).respuesta
    assert r["reconocida"] and len(r["estrellas"]) >= 40
    if not datos:
        assert r["mensaje"].startswith("Casi seguro es la Luna") and r["luna"]["regla"] == 3
        (luna,) = r["astros"]
        assert math.hypot(luna["x"] - 109, luna["y"] - 105) <= 5
    else:
        dato = "La fecha o el lugar no cuadran" if "lat" in datos else "La fecha no cuadra"
        assert r["mensaje"].startswith(f"{dato} con la foto") and r["luna"]["regla"] == 2
        assert r["astros"] == [] and r["capas"]["lineas"] and not r["capas"]["horizonte"]


@pytest.mark.parametrize("archivo", ["via_lactea.jpg", "noche_arboles.jpg"])
def test_sin_luces_grandes_no_se_menciona_la_luna(archivo):
    r = analisis.analizar((EJEMPLOS / archivo).read_bytes(), CAT).respuesta
    assert r["reconocida"] and r["luna"] is None and r["astros"] == [] and "Luna" not in r["mensaje"]


def test_de_dia_dice_donde_esta_la_luna():
    buf = io.BytesIO()
    Image.new("RGB", (400, 300), (120, 170, 220)).save(buf, "JPEG")     # un cielo azul, sin nada más
    foto = buf.getvalue()
    r = analisis.analizar(foto, CAT, fecha="2026-12-27T08:30", **CDMX).respuesta
    assert r["luna"] is None and r["astros"] == [] and "A esa hora la Luna ya había salido: estaba al oeste" in r["mensaje"]
    assert "Luna" not in analisis.analizar(foto, CAT, fecha="2026-12-27T15:00", **CDMX).respuesta["mensaje"]   # ya se metió
    # Con el Sol arriba, una luz grande nunca es la Luna.
    assert analisis.analizar(_luna_simulada(), CAT, fecha="2026-12-27T12:00", **CDMX).respuesta["luna"] is None


# ---------------------------------------------------------------- el Sol


@lru_cache
def _de_dia(dibujo: str) -> bytes:
    """Un cielo azul con el Sol quemado y su resplandor, o con una nube blanca. O, entre la bruma del atardecer, con el
    disco rojizo del Sol. La luz está en x = 500, y = 200."""
    fila, columna = np.mgrid[0:576, 0:768]
    lejos = np.hypot(columna - 500, fila - 200)[..., None]
    azul = np.array([0.30, 0.45, 0.70])
    if dibujo == "sol":
        foto = azul + 1.5 * np.exp(-((lejos / 40) ** 2)) + 0.35 * np.exp(-lejos / 120)
    elif dibujo == "rojizo":
        foto = np.array([0.60, 0.48, 0.45]) + np.clip(40 - lejos, 0, 1) * [0.40, 0.10, -0.15]
    else:       # una nube: varias bolas borrosas juntas
        bolas = np.random.default_rng(0).normal(0, 1, (14, 3)) * [60, 14, 6] + [500, 200, 28]
        nube = np.max([np.clip((radio - np.hypot(columna - cx, fila - cy)) / 12, 0, 1) for cx, cy, radio in bolas], axis=0)
        foto = azul + ndimage.gaussian_filter(nube, 4)[..., None] * (0.95 - azul)
    buf = io.BytesIO()
    Image.fromarray((np.clip(foto, 0, 1) * 255).astype(np.uint8)).save(buf, "JPEG", quality=95)
    return buf.getvalue()


@pytest.mark.parametrize("dibujo", ["sol", "rojizo"])
def test_las_luces_que_podrian_ser_el_sol(dibujo):
    """La luz se propone y se mide bien, también si el paso 2, que aprendió con fotos de noche, la dejó fuera del cielo."""
    rgb = metadatos.preparar(_de_dia(dibujo)).rgb
    fila, columna = np.mgrid[0:rgb.shape[0], 0:rgb.shape[1]]
    for cielo in (np.ones(rgb.shape[:2], bool), np.hypot(columna - 500, fila - 200) > 60):
        luces = proponer(preparar(rgb, cielo))
        assert 0 < len(luces) <= PROPUESTAS
        assert any(math.hypot(2 * p.columna - 500, 2 * p.fila - 200) <= 5 and 60 < 4 * p.radio < 130 for p in luces)


@pytest.mark.parametrize(("dibujo", "es"), [("sol", True), ("rojizo", True), ("nube", False)])
def test_cuanto_se_parece_al_sol(dibujo, es):
    rgb = metadatos.preparar(_de_dia(dibujo)).rgb
    luz = luz_del_sol(rgb, np.ones(rgb.shape[:2], bool))
    assert (luz.parecido >= SE_PARECE) == es
    assert not es or (math.hypot(luz.x - 500, luz.y - 200) <= 10 and 60 < luz.diametro < 130)   # un cuarto del radio
    liso = np.full((400, 600, 3), 0.6, np.float32)                            # un cielo parejo: ninguna luz resalta
    assert luz_del_sol(liso, np.ones((400, 600), bool)) is None and luz_del_sol(rgb, np.zeros(rgb.shape[:2], bool)) is None


@pytest.mark.parametrize(("datos", "comienza"), [
    ({}, "Parece el Sol, la estrella más cercana a la Tierra."), (dict(exposicion=14.0), "Parece el Sol"),
    (dict(fecha="2026-12-27T13:00", **CDMX), ("Parece el Sol", "Casi seguro es el Sol")),    # según cuánto se parezca
])
def test_el_sol_en_una_foto_simulada(datos, comienza):
    r = analisis.analizar(_de_dia("sol"), CAT, **datos).respuesta
    assert r["mensaje"].startswith(comienza) and r["sol"]["regla"] in (11, 12) and r["luna"] is None
    (marca,) = r["astros"]
    assert (marca["nombre"], marca["visto"]) == ("Sol", True) and math.hypot(marca["x"] - 500, marca["y"] - 200) <= 10
    # De día no se dibujan las constelaciones ni se califica el cielo, y siempre se avisa que es peligroso.
    assert not r["reconocida"] and r["capas"] is None and r["calidad"] is None and [p["n"] for p in r["pasos"]] == [1, 2, 3, 4, 6]
    assert "Nunca lo mires directo" in r["sol"]["detalle"] and ("Estaba al" in r["sol"]["detalle"]) == ("lat" in datos)


def test_lo_que_no_es_el_sol():
    assert analisis.analizar(_de_dia("nube"), CAT, exposicion=14.0).respuesta["sol"] is None
    de_noche = analisis.analizar(_de_dia("sol"), CAT, exposicion=3.0).respuesta                       # lo dice la cámara…
    assert de_noche["sol"] is None and "Sol" not in de_noche["mensaje"]
    assert analisis.analizar(_de_dia("sol"), CAT, fecha=NOCHE, **CDMX).respuesta["sol"] is None       # …o lo dice la hora


@pytest.mark.parametrize(("exposicion", "fondo", "de_dia"), [
    (14.0, 0.46, True), (6.0, 0.38, True),            # un día soleado; el Sol ya en el horizonte
    (13.0, 0.0, False), (15.6, 0.015, False),         # la Luna con zoom: la misma exposición que de día y el cielo negro
    (4.0, 0.08, False), (-6.6, 0.45, False),          # una calle de noche; 10 segundos bajo las estrellas
])
def test_que_tan_claro_estaba_el_cielo(exposicion, fondo, de_dia):
    assert (analisis.claridad(exposicion, fondo) >= analisis.LUZ_DE_DIA) == de_dia


@pytest.mark.parametrize(("fondo", "parecido", "es"), [
    (0.60, SE_PARECE, True), (0.25, SE_PARECE_MUCHO, True), (0.25, SE_PARECE, False), (0.05, 1.0, False)])
def test_sin_los_datos_de_la_camara_manda_el_cielo(monkeypatch, fondo, parecido, es):
    """Una foto que llegó por WhatsApp. Con el cielo claro basta que la luz se parezca al Sol. Si no salió ni claro ni negro,
    se tiene que parecer mucho. Si salió negro, era de noche."""
    monkeypatch.setattr(analisis.sol, "luz_del_sol", lambda *_: _luz(300, 200, parecido=parecido))
    buf = io.BytesIO()
    Image.new("RGB", (600, 400), (round(255 * fondo),) * 3).save(buf, "JPEG")
    r = analisis.analizar(buf.getvalue(), CAT).respuesta
    assert (r["sol"] is not None) == es and r["luna"] is None


@pytest.mark.parametrize(("fondo", "exposicion"), [(0.06, 10.0), (0.0, 13.0)])
def test_la_luna_con_zoom_no_es_el_sol(fondo, exposicion):
    r = analisis.analizar(_luna_simulada(fondo=fondo), CAT, exposicion=exposicion).respuesta
    assert r["sol"] is None and r["luna"]["regla"] == 9 and r["mensaje"].startswith("Parece la Luna")


def test_el_sol_se_guarda_como_visto():
    registro = analisis.analizar(_de_dia("sol"), CAT, fecha="2026-12-27T13:00", **CDMX).registro
    (sol,) = registro["cuerpos"]
    assert (sol["nombre"], sol["visto"]) == ("Sol", True) and sol["certeza"] in ("parece", "casi seguro")
    assert registro["estrellas_detectadas"] == 0 and not registro["reconocida"]


# ---------------------------------------------------------------- las reglas, una por una

CAMARA = Camara.con_campo(1024, 768, 65)


def _hacia_la_luna(cielo: dict, dx=100.0, dy=-60.0) -> np.ndarray:
    """Una orientación en la que la Luna cae a (dx, dy) píxeles del centro de la foto."""
    luna = vector(cielo["luna"]["ra"], cielo["luna"]["dec"])
    aux = np.cross(luna, [0.0, 0.0, 1.0])
    ejes = np.stack([aux / np.linalg.norm(aux), np.cross(luna, aux) / np.linalg.norm(aux), luna], axis=1)
    luz = CAMARA.rayos([[512 + dx, 384 + dy]])[0]
    aux = np.cross(luz, [0.0, 1.0, 0.0])
    marco = np.stack([aux / np.linalg.norm(aux), np.cross(luz, aux) / np.linalg.norm(aux), luz], axis=1)
    return ejes @ marco.T


def _luz(x: float, y: float, diametro=20.0, rodeada=1.0, redonda=1.0, parecido=None) -> LuzGrande:
    return LuzGrande(x=x, y=y, diametro=diametro, brillo=1.0, redonda=redonda, rodeada=rodeada, parecido=parecido)


def test_con_estrellas_y_fecha():
    cielo = _cielo(NOCHE)
    R = _hacia_la_luna(cielo)
    xy, _ = proyectar(R, CAMARA, vector(cielo["luna"]["ra"], cielo["luna"]["dec"]))
    assert np.allclose(xy[0], [612, 324], atol=0.1)
    r = cuerpos.luna([_luz(100, 700), _luz(615, 326)], CAMARA, R, cielo)      # la segunda luz, a menos de medio grado
    assert r.regla == 1 and r.luz.x == 615 and r.separacion < 0.5
    assert cuerpos.luna([_luz(612, 324, diametro=3)], CAMARA, R, cielo).regla == 1   # ahí no importa el tamaño


def test_el_camino_de_la_luna():
    """Sin fecha, la luz tiene que estar a 6.5° o menos de la eclíptica y no ser más chica que la Luna."""
    cielo = _cielo(NOCHE)
    R = _hacia_la_luna(cielo, 0, 0)
    assert cuerpos.luna([_luz(512, 384)], CAMARA, R).regla == 3
    assert cuerpos.luna([_luz(512, 384, diametro=4)], CAMARA, R) is None      # más chica que la Luna: 0.52° son 7 px
    fuera = [(x, y) for x in range(12, 1024, 100) for y in range(12, 768, 100)
             if abs(90 - cuerpos.separacion(R @ CAMARA.rayos([[x, y]])[0], cuerpos.POLO_ECLIPTICA)) > 7]
    assert fuera and all(cuerpos.luna([_luz(*p)], CAMARA, R) is None for p in fuera)


def test_la_ecliptica_pasa_por_el_sol():
    """Una comprobación aparte de la fórmula: el Sol siempre está sobre la eclíptica, y la Luna a 6.5° o menos."""
    for dia in range(1, 29, 3):
        cielo = _cielo(f"2026-{1 + dia % 12:02d}-{dia:02d}T21:00")
        lejos = {c: abs(90 - cuerpos.separacion(vector(cielo[c]["ra"], cielo[c]["dec"]), cuerpos.POLO_ECLIPTICA))
                 for c in ("sol", "luna")}
        assert lejos["sol"] < 0.05 and lejos["luna"] <= cuerpos.CAMINO_DE_LA_LUNA


def test_venus_y_jupiter_no_son_la_luna():
    """En una foto larga salen como luces grandes y también andan cerca de la eclíptica: no por eso la fecha está mal."""
    cielo = _cielo("2026-12-28T06:00")
    venus = next(p for p in cielo["planetas"] if p["nombre"] == "Venus")
    R = _hacia_la_luna(dict(luna=venus), 0, 0)
    assert cuerpos.luna([_luz(512, 384)], CAMARA, R, cielo) is None
    assert cuerpos.luna([_luz(512, 384)], CAMARA, R, _cielo("2026-06-28T04:00")).regla == 2     # otro día ahí no hay nada


def test_las_reglas_sin_estrellas_exigen_una_sola_luz_que_se_vea_como_la_luna():
    cielo = _cielo(NOCHE)
    farol = _luz(100, 100, rodeada=0.6, redonda=0.6)                          # ni redondo ni rodeado de cielo
    sola, tapada, dos = [_luz(500, 300)], [farol], [_luz(500, 300), _luz(100, 100)]
    for luces in ([_luz(500, 300), farol], [_luz(500, 300, rodeada=0.6), farol], [_luz(500, 300, redonda=0.6), farol]):
        assert cuerpos.luna(luces, CAMARA).luz.x == 500                       # redonda, o rodeada de puro cielo
    assert cuerpos.luna(sola, CAMARA, cielo=cielo).regla == 8 and cuerpos.luna(sola, CAMARA).regla == 9
    assert cuerpos.luna(sola, CAMARA, de_noche=False) is None                 # con el cielo claro puede ser el Sol
    for luces in (tapada, dos, []):
        assert cuerpos.luna(luces, CAMARA, cielo=cielo) is None and cuerpos.luna(luces, CAMARA) is None
    assert "ya se había metido" in cuerpos.luna(sola, CAMARA, cielo=_cielo("2027-01-10T23:00")).titulo


def test_las_reglas_del_sol():
    cielo = _cielo("2026-12-27T17:00", CDMX)
    astro = cielo["sol"]
    mucho, apenas = (_luz(512, 384, parecido=p) for p in (SE_PARECE_MUCHO, SE_PARECE))   # en el centro de la foto

    def apuntando(luz, rumbo, altura):
        return cuerpos.sol(luz, CAMARA, cielo, ejes_locales(astro["az"] + rumbo, astro["alt"] + altura, 0))

    for luz in (mucho, apenas):
        assert apuntando(luz, 10, 3).regla == 10 and apuntando(luz, 10, 3).titulo.startswith("Es el Sol")
        assert apuntando(luz, 0, 12) is None                                  # a esa altura no estaba el Sol
        assert cuerpos.sol(luz, CAMARA).regla == 12                           # con la foto nada más, solo «Parece»
        assert cuerpos.sol(luz, CAMARA, _cielo("2026-12-27T21:00", CDMX)) is None                       # era de noche
    # Si la brújula falla, la altura es confiable, pero no alcanza para decir «Es». Lo mismo si no hay brújula.
    for r, regla in ((apuntando(mucho, 60, 0), 11), (cuerpos.sol(mucho, CAMARA, cielo), 11), (apuntando(apenas, 60, 0), 12),
                     (cuerpos.sol(apenas, CAMARA, cielo), 12)):
        # Nunca se pide apuntarle con el celular para estar más seguro: es peligroso para los ojos.
        assert r.regla == regla and r.pregunta is None and "al suroeste" in r.porque
    assert "Cuándo y dónde" in cuerpos.sol(mucho, CAMARA).pregunta
    assert cuerpos.sol(mucho, CAMARA, _cielo("2026-12-27T17:00", None)).pregunta.startswith("¿Dónde")
    assert cuerpos.sol(None, CAMARA, cielo) is None and cuerpos.sol(_luz(512, 384, parecido=SE_PARECE - 0.01), CAMARA) is None


def test_las_reglas_de_la_fecha_y_el_lugar():
    """Las estrellas también dicen si los datos son ciertos: de día no se ven, y ninguna se ve bajo el horizonte."""
    de_noche, de_dia, arriba = _cielo("2026-12-29T21:00", CDMX), _cielo("2026-12-29T13:00", CDMX), np.array([10.0, 30, 50, 70])
    assert cuerpos.datos(de_noche, arriba) is None and cuerpos.datos(None, arriba) is None
    assert cuerpos.datos(de_dia, np.array([])) is None and cuerpos.datos(_cielo("2026-12-29T13:00", None), arriba) is None
    trece, catorce = cuerpos.datos(de_dia, arriba), cuerpos.datos(de_noche, arriba - 45)
    assert (trece.regla, catorce.regla) == (13, 14) and "era de día" in trece.porque and "no se veía" in catorce.porque
    assert trece.respuesta == catorce.respuesta == cuerpos.NO_CUADRA
    assert cuerpos.datos(de_noche, np.array([-20.0, 10, 20, 30, 40])) is None            # una mal reconocida se perdona
    assert cuerpos.datos(de_noche, arriba - 12) is None                                  # y también 3° bajo el horizonte


def test_corregir_deja_la_luz_en_la_luna_sin_inclinar_el_horizonte():
    luna = _cielo(NOCHE)["luna"]
    for rumbo, altura, giro in ((86, 38, 0), (110, 34, 5), (65, 41, -90)):
        sensores = ejes_locales(rumbo, altura, giro)
        luz = _luz(560, 420)
        nueva = cuerpos.corregir(sensores, luz, CAMARA, luna)
        este, norte, arriba = nueva @ CAMARA.rayos([[luz.x, luz.y]])[0]
        assert math.degrees(math.asin(arriba)) == pytest.approx(luna["alt"], abs=0.01)
        assert math.degrees(math.atan2(este, norte)) % 360 == pytest.approx(luna["az"], abs=0.01)
        assert np.allclose(nueva @ nueva.T, np.eye(3)) and np.linalg.det(nueva) == pytest.approx(1)
        assert abs(nueva[2, 0] - sensores[2, 0]) < math.radians(cuerpos.ERROR_ALTURA)        # casi igual de derecha


def test_un_planeta_se_da_por_visto_solo_si_hay_un_punto():
    """Júpiter en un cielo simulado: con un punto brillante en su lugar, visto; sin él, calculado; y si la dirección es
    solo la de la brújula, calculado aunque haya un punto."""
    cielo = _cielo("2026-12-28T04:00")
    jupiter = next(p for p in cielo["planetas"] if p["nombre"] == "Júpiter")
    assert jupiter["sobre_horizonte"]
    R = _hacia_la_luna(dict(luna=jupiter), 0, 0)
    punto = lambda x, y, flujo: Deteccion(np.array([[x, y]]), np.array([flujo]), np.array([1.0]), np.array([50.0]), 0.01,  # noqa: E731
                                          0.05, 0.05, 1)
    ver = lambda det, **k: next(a for a in cuerpos.astros(None, det, CAMARA, R, cielo, **k) if a["nombre"] == "Júpiter")   # noqa: E731
    visto = ver(punto(515, 386, 100.0), segura=True, cero=5.0)
    assert visto["visto"] and visto["certeza"] == "es" and (visto["x"], visto["y"]) == (515, 386) and visto["separacion"] < 1
    assert not ver(punto(515, 386, 100.0), segura=False, cero=5.0)["visto"]
    assert not ver(punto(600, 386, 100.0), segura=True, cero=5.0)["visto"]              # a 6°
    assert not ver(punto(515, 386, 0.1), segura=True, cero=5.0)["visto"]                # de magnitud 7.5: no es él
    assert not ver(punto(515, 386, 100.0), segura=True, cero=5.0, usados={0})["visto"]  # ya es una estrella del catálogo
    bajo = [a["nombre"] for a in cuerpos.astros(None, punto(5, 5, 1.0), CAMARA, R, cielo)]
    assert all(p["sobre_horizonte"] for p in cielo["planetas"] if p["nombre"] in bajo)   # lo que no ha salido no se dibuja


def test_planeta_visto_en_un_cielo_simulado_completo():
    """De punta a punta: un cielo simulado con Júpiter dibujado donde iba esa noche. Reconoce las estrellas y lo ve."""
    cielo = _cielo("2026-12-28T04:00")
    jupiter = next(p for p in cielo["planetas"] if p["nombre"] == "Júpiter")
    local = local_a_cielo(datetime.fromisoformat("2026-12-28T04:00").replace(tzinfo=MEXICO), **HUIXQUILUCAN)
    R = local @ ejes_locales(jupiter["az"] + 8, jupiter["alt"] - 6, 0)
    camara = Camara.con_campo(1024, 768, 62)
    rng = np.random.default_rng(4)
    xy, dentro = proyectar(R, camara, CAT.vec)
    ven = np.flatnonzero(dentro & (CAT.magnitud <= 5))
    sitio = proyectar(R, camara, vector(jupiter["ra"], jupiter["dec"]))[0][0]
    foto = np.full((768, 1024), 0.05)
    y, x = np.mgrid[0:768, 0:1024]
    for (cx, cy), m in [*zip(xy[ven], CAT.magnitud[ven], strict=True), (sitio, -2.0)]:
        foto += min(3.0, 10 ** (-0.4 * (m - 3))) * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / 2.9)
    foto = np.clip(foto + rng.normal(0, 0.006, foto.shape), 0, 1)
    buf = io.BytesIO()
    Image.fromarray((np.stack([foto] * 3, -1) * 255).astype(np.uint8)).save(buf, "JPEG", quality=95)
    r = analisis.analizar(buf.getvalue(), CAT, fecha="2026-12-28T04:00", **HUIXQUILUCAN).respuesta
    assert r["reconocida"], r["mensaje"]
    visto = next(a for a in r["astros"] if a["nombre"] == "Júpiter")
    assert visto["visto"] and math.hypot(visto["x"] - sitio[0], visto["y"] - sitio[1]) < 3 and visto["separacion"] < 0.5
    assert "lo que vi: Júpiter" in r["pasos"][4]["resumen"]


# ---------------------------------------------------------------- las luces grandes del paso 3


def _con_luz(brilla, cielo=0.05, alto=400, ancho=600) -> np.ndarray:
    """Un cielo oscuro con ruido y algo encendido. `brilla(x, y)` da el brillo de cada píxel (0 donde no hay luz)."""
    y, x = np.mgrid[0:alto, 0:ancho].astype(float)
    ruido = np.random.default_rng(3).normal(0, 0.004, (alto, ancho))
    return np.clip(np.maximum(cielo, ndimage.gaussian_filter(brilla(x, y), 0.8)) + ruido, 0, 1).astype(np.float32)


def _disco(x, y, cx=300.0, cy=200.0, r=50.0):
    return np.hypot(x - cx, y - cy) <= r


def _es_ese_disco(luz: LuzGrande, cx=300.0, cy=200.0, r=50.0) -> bool:
    return math.hypot(luz.x - cx, luz.y - cy) <= 0.06 * r and abs(luz.diametro / 2 - r) <= 0.06 * r


def test_la_luna_quemada():
    imagen = np.asarray(Image.open(io.BytesIO(_luna_simulada())).convert("RGB"), dtype=np.float32) / 255
    (luz,) = luces_grandes(gris(imagen))
    assert math.hypot(luz.x - 239, luz.y - 337) < 3 and 0.5 <= luz.redonda < 0.8 and luz.rodeada == 1.0
    rng = np.random.default_rng(2)
    estrellas, _ = simulador.dibujar(simulador.simular(CAT, rng, m_lim=5.0), rng)
    assert luces_grandes(estrellas.astype(np.float32)) == []    # una estrella, por brillante que sea, es un punto


def test_la_luna_con_zoom_es_gris_y_tiene_manchas():
    """Con zoom no sale quemada: es un disco gris con partes oscuras. Se rellenan y cuenta como una sola luz."""
    mares = lambda x, y: _disco(x, y, 285, 185, 16) | _disco(x, y, 322, 210, 12)   # noqa: E731
    (luz,) = luces_grandes(_con_luz(lambda x, y: _disco(x, y) * np.where(mares(x, y), 0.2, 0.5)))
    assert _es_ese_disco(luz) and luz.redonda >= 0.9 and luz.brillo < 0.6
    # Una nube o un cable la parte en dos pedazos: los dos llevan al mismo círculo y cuenta una sola vez.
    (luz,) = luces_grandes(_con_luz(lambda x, y: 0.5 * (_disco(x, y) & (np.abs(y - 200) > 5))))
    assert _es_ese_disco(luz)


@pytest.mark.parametrize("corrida", [25, 0, -25])
def test_la_orilla_iluminada_de_la_luna_es_medio_circulo_en_cualquier_fase(corrida):
    """Más de media Luna, media y un creciente: con la orilla iluminada basta para saber dónde está el disco completo."""
    iluminada = lambda x, y: x - 300 > -corrida / 50 * np.sqrt(np.maximum(0, 50 ** 2 - (y - 200) ** 2))   # noqa: E731
    (luz,) = luces_grandes(_con_luz(lambda x, y: 0.7 * (_disco(x, y) & iluminada(x, y))))
    assert _es_ese_disco(luz)


@pytest.mark.parametrize("brilla", [
    lambda x, y: 0.7 * np.exp(-((x - 300) ** 2 + (y - 200) ** 2) / (2 * 40 ** 2)),        # una nube: no tiene orilla
    lambda x, y: 0.7 * ((np.abs(x - 300) < 30) & (np.abs(y - 200) < 30)),                 # una ventana cuadrada
    lambda x, y: 1.0 * ((np.abs(x - 300) < 60) & (np.abs(y - 200) < 8)),                  # un letrero o una lámpara larga
])
def test_lo_que_no_es_una_luz_redonda(brilla):
    assert luces_grandes(_con_luz(brilla)) == []


def test_lo_que_rodea_a_la_luz():
    imagen = _con_luz(lambda x, y: 1.0 * _disco(x, y, r=20))
    y, x = np.mgrid[0:400, 0:600]
    hueco = np.hypot(x - 300, y - 200) > 45                     # el paso 2 creyó que la Luna no era cielo
    (luz,) = luces_grandes(imagen, hueco)
    assert _es_ese_disco(luz, r=20) and luz.rodeada == 1.0      # nada flota en el aire: ese hueco también es cielo
    (junto_a_un_techo,) = luces_grandes(imagen, y < 222)
    assert _es_ese_disco(junto_a_un_techo, r=20) and 0.5 < junto_a_un_techo.rodeada < cuerpos.PURO_CIELO
    assert cuerpos.luna([junto_a_un_techo], Camara.con_campo(600, 400, 65)).regla == 9      # es redonda y arriba hay cielo
    assert luces_grandes(imagen, y > 178) == []                 # con el techo arriba es la lámpara de una casa
