"""El sistema experto del paso 6 (recomendacion.py): qué recomienda, por qué, y que lo que dice del cielo sea cierto."""
import math
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pytest
from astropy import units
from astropy.coordinates import AltAz, EarthLocation, SkyCoord
from astropy.time import Time
from escenas import ABRIL, CAT, CDMX, MEXICO, NOCHE, analizar, orion, osa_mayor

from sothix.services.ia import astronomia, explicacion, recomendacion
from sothix.services.ia.camara import local_a_cielo
from sothix.services.ia.recomendacion import FLECHAS, REGLAS, Candidato, Flecha, Hechos

TIJUANA = dict(lat=32.53, lon=-117.02)
POSICION = {int(h): k for k, h in enumerate(CAT.hip)}


def _recomendar(ahora=NOCHE, lugar=CDMX, **hechos) -> dict:
    return recomendacion.recomendar(CAT, ahora, **lugar, hechos=Hechos(**hechos))


def test_recomienda_y_dice_por_que():
    """De una foto de Orión sale Sirio, porque su cinturón apunta hacia ahí. Cada recomendación trae la regla que la eligió."""
    r = analizar(orion(), fecha=NOCHE, **CDMX)
    lista = r["recomendacion"]["lista"]
    assert 1 <= len(lista) <= recomendacion.CUANTAS and not {"Ori"} & {x["clave"] for x in lista}     # Orión ya salió
    primera = lista[0]
    assert primera["puntaje"] == max(x["puntaje"] for x in lista) >= recomendacion.CONVIENE
    for x in lista:
        fuerza = {q["regla"]: q["fuerza"] * q["valor"] for q in x["reglas"]}
        assert x["porque"] and x["regla"] == max(fuerza, key=fuerza.get)                  # la que más pesó
        assert all(q["si"] == REGLAS[q["regla"] - 1][0] and 0 < q["fuerza"] <= 1 for q in x["reglas"])
    en_la_foto = r["recomendacion"]
    sin_foto = explicacion.esta_noche(CAT, NOCHE, **CDMX)
    assert [x["clave"] for x in en_la_foto["lista"]] != [x["clave"] for x in sin_foto["lista"]]   # la foto sí cuenta
    assert all(x["regla"] not in (1, 3) for x in sin_foto["lista"])               # sin foto no hay flechas ni cercanía


def test_la_figura_que_apunta_decide():
    cinturon = [POSICION[h] for h in (25930, 26311, 26727)]
    por_clave = {x["clave"]: x for x in _recomendar(NOCHE.replace(hour=22), estrellas=cinturon, salieron={"Ori"})["lista"]}
    sirio = por_clave["32349"]
    assert sirio["regla"] == 1 and "cinturón de Orión" in sirio["porque"] and sirio["flecha"] == [25930, 26311, 26727]
    assert "CMa" not in por_clave                   # no se recomienda una estrella y, aparte, su propia constelación
    con_la_osa = analizar(osa_mayor(), fecha=ABRIL, ahora=ABRIL, **CDMX)["recomendacion"]["lista"]
    leon = next(x for x in con_la_osa if x["clave"] == "Leo")
    assert leon["porque"] == "En tu foto, dos estrellas de la Osa Mayor apuntan hacia ahí."


def _desvio(f: Flecha) -> float:
    """Desde la última estrella, cuántos grados se aparta el destino de la línea que traen las estrellas."""
    a, b = (CAT.vec[POSICION[h]] for h in (f.estrellas[0], f.estrellas[-1]))
    c = CAT.vec[POSICION[int(f.hacia)]] if f.hacia.isdigit() else CAT.vec[CAT.figura(f.hacia)].sum(axis=0)
    sigue, hacia = (v - (v @ b) * b for v in (b + (b - a), c))
    return math.degrees(math.acos(float(np.clip(sigue @ hacia / np.linalg.norm(sigue) / np.linalg.norm(hacia), -1, 1))))


@pytest.mark.parametrize("flecha", FLECHAS, ids=lambda f: f"{f.estrellas[-1]}→{f.hacia}")
def test_las_flechas_apuntan_bien(flecha):
    assert _desvio(flecha) <= 20
    todas = {h for h in flecha.estrellas}
    assert flecha.hacia in recomendacion.flechas(Hechos(estrellas=[POSICION[h] for h in todas]), CAT)


def test_el_triangulo_de_verano():
    vega, deneb, altair = recomendacion.TRIANGULO_DE_VERANO
    lista = recomendacion.flechas(Hechos(estrellas=[POSICION[vega], POSICION[altair]]), CAT)
    assert lista[str(deneb)].texto == "Con Vega y Altair, de tu foto, forma el triángulo de verano."
    assert recomendacion.flechas(Hechos(estrellas=[POSICION[vega]]), CAT) == {}


@pytest.mark.parametrize("lugar", [CDMX, TIJUANA], ids=["Ciudad de México", "Tijuana"])
@pytest.mark.parametrize("fecha", ["2027-01-06", "2027-04-20", "2027-08-12"])
def test_esta_donde_dice(fecha, lugar):
    """La dirección y la altura de cada recomendación, comparadas con las que calcula astropy por su cuenta."""
    ahora = datetime.fromisoformat(f"{fecha}T21:30").replace(tzinfo=MEXICO)
    noche = _recomendar(ahora, lugar)
    marco = AltAz(obstime=Time(datetime.fromisoformat(noche["momento"])),
                  location=EarthLocation(lat=lugar["lat"] * units.deg, lon=lugar["lon"] * units.deg))
    assert len(noche["lista"]) == 3
    for x in noche["lista"]:
        real = SkyCoord(x["ra"] * units.deg, x["dec"] * units.deg).transform_to(marco)
        assert real.alt.deg == pytest.approx(x["alt"], abs=0.5) and x["alt"] >= recomendacion.ALTURA_MINIMA
        assert abs((real.az.deg - x["az"] + 180) % 360 - 180) * math.cos(real.alt.rad) < 0.5
        assert astronomia.direccion(real.az.deg) in x["donde"] or real.alt.deg >= 75


@pytest.mark.parametrize(("ahora", "momento"), [
    ("2027-01-06T12:00", "2027-01-06T21:00"), ("2027-01-06T19:43", "2027-01-06T19:40"),      # de día; ya de noche
    ("2027-01-06T23:58", "2027-01-06T23:50"), ("2027-01-07T04:00", "2027-01-07T04:00"),
    ("2027-01-07T06:45", "2027-01-07T21:00")])                                               # ya está amaneciendo
def test_para_que_hora_recomienda(ahora, momento):
    def hora(texto):
        return datetime.fromisoformat(texto).replace(tzinfo=MEXICO)
    assert recomendacion.esta_noche(hora(ahora), **CDMX) == hora(momento)


def test_si_no_oscurece_no_recomienda_estrellas():
    """En el norte de Noruega, en junio, el Sol no se mete: no hay constelaciones que buscar."""
    junio = datetime(2027, 6, 20, 12, 0, tzinfo=ZoneInfo("Europe/Oslo"))
    noche = explicacion.esta_noche(CAT, junio, lat=69.6, lon=18.9)
    assert not noche["oscurece"] and all(x["tipo"] in ("luna", "planeta") for x in noche["lista"])
    assert noche["nota"] == "En ese lugar no oscurece esta noche." and "no recomiendo nada" in explicacion.resumen(noche)


def _puntaje(magnitud: float, alt: float, luz: float, tipo="constelación", cerca=180.0) -> float:
    c = Candidato("X", "x", tipo, magnitud, np.array([1.0, 0, 0]), alt, 180.0)
    return recomendacion.puntuar(c, luz, (cerca, "de Orión"))["puntaje"]


def test_que_hace_mejor_una_recomendacion():
    assert _puntaje(1.0, 65, luz=1) > _puntaje(1.0, 40, luz=1) > _puntaje(1.0, 15, luz=1)         # más arriba, mejor
    assert _puntaje(1.0, 65, luz=1) > _puntaje(3.0, 65, luz=1) > _puntaje(4.5, 65, luz=1)         # más brillante, mejor
    assert _puntaje(4.5, 65, luz=0) > recomendacion.CONVIENE - 0.1 > _puntaje(4.5, 65, luz=1)     # lo débil pide un cielo oscuro
    assert _puntaje(4.5, 65, luz=1, cerca=10) > _puntaje(4.5, 65, luz=1)                          # cerca de lo que salió, mejor
    assert _puntaje(-4, 65, luz=1, tipo="planeta") > _puntaje(1.0, 65, luz=1)
    assert _puntaje(4.5, 65, luz=1) < recomendacion.CONVIENE                                      # en la ciudad no se recomienda


def test_con_los_mismos_datos_la_misma_respuesta():
    assert _recomendar() == _recomendar(NOCHE + timedelta(minutes=9)) | {"es_ahora": True}


def test_lo_recomendado_esta_sobre_el_horizonte_todo_el_anio():
    """La primera noche de cada mes, desde dos lugares: siempre hay qué recomendar y todo se ve."""
    for mes in range(1, 13):
        for lugar in (CDMX, TIJUANA):
            noche = _recomendar(datetime(2027, mes, 1, 18, 0, tzinfo=MEXICO), lugar)
            local = local_a_cielo(datetime.fromisoformat(noche["momento"]), **lugar)
            assert 2 <= len(noche["lista"]) <= 3, (mes, lugar)
            assert len({x["constelacion"] or x["clave"] for x in noche["lista"]}) == len(noche["lista"])      # nada se repite
            for x in noche["lista"]:
                hacia = SkyCoord(x["ra"] * units.deg, x["dec"] * units.deg).cartesian.xyz.value
                assert math.degrees(math.asin(hacia @ local[:, 2])) >= recomendacion.ALTURA_MINIMA - 0.1
