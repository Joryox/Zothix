"""El paso 6 explica: que no invente nada, que se lea fácil y que funcione con lo que haya (explicacion.py y revisar.py)."""
from functools import cache

import pytest
from escenas import ABRIL, CAT, CDMX, NOCHE, SIDNEY, analizar, foto, orion, osa_mayor, pocas_estrellas
from test_cuerpos import _de_dia, _luna_simulada

from sothix.services.ia import explicacion, revisar

SITUACIONES = {
    "sin datos": (orion, {}),
    "solo la fecha": (orion, dict(fecha=NOCHE)),
    "fecha y lugar": (orion, dict(fecha=NOCHE, **CDMX)),
    "la fecha dice que era de día": (orion, dict(fecha=NOCHE.replace(hour=13), **CDMX)),
    "la fecha es de junio": (orion, dict(fecha=NOCHE.replace(month=6, hour=22), **CDMX)),
    "el lugar es otro país": (orion, dict(fecha=NOCHE, **SIDNEY)),
    "pocas estrellas": (pocas_estrellas, {}),
    "pocas estrellas, con brújula": (pocas_estrellas, dict(fecha=NOCHE, **CDMX, rumbo=90, altura=30, giro=0)),
    "en abril": (osa_mayor, dict(fecha=ABRIL, **CDMX, ahora=ABRIL)),
    "la Luna": (_luna_simulada, dict(fecha=NOCHE.replace(day=27, hour=0, minute=10), **CDMX)),
    "la Luna, sin datos": (_luna_simulada, {}),
    "el Sol": (lambda: _de_dia("sol"), dict(fecha=NOCHE.replace(hour=13), **CDMX)),
    "un cielo de día, sin el Sol": (lambda: _de_dia("nube"), dict(fecha=NOCHE.replace(hour=13), **CDMX)),
}


@cache
def respuesta(situacion: str) -> dict:
    dibujo, datos = SITUACIONES[situacion]
    return analizar(dibujo(), **datos)


@pytest.mark.parametrize("situacion", SITUACIONES)
def test_no_hay_datos_sin_respaldo(situacion):
    """Cada nombre y cada número que se dice salió de la foto, del cálculo de esa hora y ese lugar o del catálogo."""
    r = respuesta(situacion)
    assert revisar.sin_respaldo(r, CAT) == []
    assert r["explicacion"]["que_ves"] or r["explicacion"]["aviso"]


def test_el_revisor_descubre_lo_inventado():
    """Una prueba que nunca falla no sirve: si se cambia un nombre o un número, el revisor lo encuentra."""
    r = respuesta("fecha y lugar")

    def con(parte, **cambio):
        return revisar.sin_respaldo(dict(r, **{parte: dict(r[parte], **cambio)}), CAT)

    assert any("Escorpio" in x for x in con("explicacion", que_ves=["Estás viendo a Orión.", "También salió Escorpio."]))
    assert any("999" in x for x in con("explicacion", oscuridad="El cielo tenía algo de luz. Aun así reconocí 999 estrellas."))
    assert any("Andrómeda" in x for x in con("explicacion", como_lo_supe="Lo sé porque Andrómeda es muy grande.") +
               con("recomendacion", nota="Andrómeda está cerca."))
    otra = dict(r["recomendacion"]["lista"][0], porque="Está a 8 grados de Neptuno.")
    assert len(con("recomendacion", lista=[otra])) == 2


@pytest.mark.parametrize("situacion", SITUACIONES)
def test_se_lee_facil_y_es_corta(situacion):
    r = respuesta(situacion)
    textos, noche = revisar.textos(r), r["recomendacion"]
    assert revisar.facilidad(" ".join(textos)) >= revisar.FACIL
    assert len(" ".join([*revisar.de_la_foto(r), *revisar.de_la_noche(noche, 1)]).split()) <= 90
    assert len(" ".join(revisar.de_la_noche(noche)).split()) <= 60
    assert all(len(frase.split()) < 20 for t in textos for frase in t.replace("?", ".").replace(":", ".").split("."))


def test_la_misma_foto_da_la_misma_respuesta():
    una, otra = respuesta("fecha y lugar"), analizar(orion(), fecha=NOCHE, **CDMX)
    assert una["explicacion"] == otra["explicacion"] and una["recomendacion"] == otra["recomendacion"]


def test_dice_que_se_ve_y_pregunta_lo_que_falta():
    sin_datos, con_fecha, completa = (respuesta(x)["explicacion"] for x in ("sin datos", "solo la fecha", "fecha y lugar"))
    for e in (sin_datos, con_fecha, completa):
        assert e["que_ves"][:2] == ["Estás viendo a Orión.", "Es una constelación. Su estrella más brillante es Rigel."]
        assert e["aviso"] is None and e["lo_que_si_se"] == []
    assert sin_datos["pregunta"].startswith("¿Cuándo") and con_fecha["pregunta"].startswith("¿Dónde")
    assert completa["pregunta"] is None


def test_si_los_datos_no_cuadran_lo_avisa_y_no_los_usa():
    casos = {"la fecha dice que era de día": 13, "la fecha es de junio": 14, "el lugar es otro país": 13}   # allá ya era de día
    for situacion, regla in casos.items():
        r = respuesta(situacion)
        assert r["luna"]["regla"] == regla
        assert r["explicacion"]["aviso"].startswith("La fecha o el lugar no cuadran con la foto.")
        assert r["explicacion"]["que_ves"][0] == "Estás viendo a Orión." and not r["capas"]["horizonte"]
        assert r["explicacion"]["pregunta"].startswith("Revisa la fecha") and r["explicacion"]["consejos"] == []


def test_con_pocas_estrellas_dice_que_paso_y_como_mejorar():
    e = respuesta("pocas estrellas")["explicacion"]
    assert e["que_ves"][0] == "No pude reconocer las estrellas." and f"unos {explicacion.HACEN_FALTA}" in e["que_ves"][1]
    assert len(e["consejos"]) == 1 and "puntos de luz" in e["consejos"][0]["medido"] and e["lo_que_si_se"] == []
    con_brujula = respuesta("pocas estrellas, con brújula")["explicacion"]
    assert con_brujula["lo_que_si_se"][0].startswith("Según la brújula, apuntabas hacia")


def test_reconoce_una_foto_movida():
    """Si las estrellas salieron como rayitas, el consejo es apoyar el celular, no alejarse de los focos."""
    e = analizar(foto(m_lim=5.0, movida=15))["explicacion"]
    assert e["consejos"][0]["texto"].startswith("La foto parece movida") and "alargadas" in e["consejos"][0]["medido"]


def test_la_luna_y_el_sol():
    luna, sol = respuesta("la Luna")["explicacion"], respuesta("el Sol")["explicacion"]
    assert "Luna" in luna["que_ves"][0] and luna["como_lo_supe"] and any("menguando" in t for t in luna["que_ves"])
    assert "Sol" in sol["que_ves"][0] and "Nunca lo mires directo: daña los ojos." in sol["que_ves"]
    assert luna["consejos"] == sol["consejos"] == []       # la foto ya salió bien: no hay nada que corregir


def test_la_ficha_aprobada_reemplaza_a_los_datos_del_catalogo():
    ficha = dict(clave="Ori", nombre="Orión", que_es="Es un cazador de los mitos griegos.", como_encontrarla="Busca tres estrellas.",
                 dato="Betelgeuse es roja.", fuente="NOIRLab", fuente_url="https://noirlab.edu/")
    e = analizar(orion(), fichas={"Ori": ficha})["explicacion"]
    assert e["que_ves"][1] == ficha["que_es"] and e["ficha"] == ficha
    assert respuesta("sin datos")["explicacion"]["ficha"] is None


@pytest.mark.parametrize(("palabra", "cuantas"), [
    ("sol", 1), ("cielo", 2), ("estrella", 3), ("Orión", 2), ("constelación", 4), ("aún", 2), ("que", 1), ("guitarra", 3),
    ("pingüino", 3), ("muy", 1), ("Júpiter", 3), ("telescopio", 4), ("huevo", 2), ("agua", 2)])
def test_cuenta_silabas(palabra, cuantas):
    assert revisar.silabas(palabra) == cuantas


def test_la_facilidad_distingue_un_texto_facil_de_uno_dificil():
    facil = "Estás viendo a Orión. Busca tres estrellas en fila: son su cinturón."
    dificil = ("La determinación astrométrica de la orientación instrumental posibilita la identificación automática de "
               "configuraciones estelares preestablecidas mediante procedimientos probabilísticos.")
    assert revisar.facilidad(facil) > 80 > revisar.FACIL > 20 > revisar.facilidad(dificil)
