"""Las fichas: cortas, fáciles, con fuente y ciertas; y que el sistema solo muestre las que aprobó una persona.

Lo que estas pruebas cambian en Oracle se deshace al terminar."""
import io
import math
import re
from datetime import UTC, datetime, timedelta

import numpy as np
import pytest
import yaml
from escenas import CAT, CDMX, MEXICO

from sothix.services.ia import astronomia
from sothix.services.ia.camara import local_a_cielo
from sothix_web import arranque  # noqa: F401  (configura Django)

# isort: split

from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction

from sothix_web import datos
from sothix_web import models as m
from sothix_web.management.commands import cargar_fichas, exportar_fichas

FICHAS = yaml.safe_load(cargar_fichas.ARCHIVO.read_text(encoding="utf-8"))["fichas"]
MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
PLANETAS_A_SIMPLE_VISTA = {"mercury", "venus", "mars", "jupiter", "saturn"}


@pytest.fixture
def base():
    """Todo lo que la prueba escriba en Oracle se deshace."""
    if not m.Constelacion.objects.exists():
        pytest.skip("sin catálogo en Oracle")
    with transaction.atomic():
        yield
        transaction.set_rollback(True)


def test_estan_la_luna_los_planetas_y_30_constelaciones():
    claves = [f["clave"] for f in FICHAS]
    assert len(claves) == len(set(claves)) and {"moon", *PLANETAS_A_SIMPLE_VISTA} <= set(claves)
    assert sum(c in CAT.constelaciones for c in claves) >= 30
    for f in FICHAS:
        if f["clave"] in CAT.constelaciones:
            assert f["nombre"] == CAT.constelaciones[f["clave"]]["nombre"]


@pytest.mark.parametrize("ficha", FICHAS, ids=lambda f: f["clave"])
def test_cada_ficha_es_corta_facil_y_tiene_fuente(ficha):
    fila = m.Ficha(**{c: ficha[c] for c in ("clave", "nombre", *m.Ficha.TEXTOS, "fuente", "fuente_url")})
    fila.clean_fields()
    fila.clean()                       # 45 palabras o menos y fácil de leer
    assert re.match(r"https://(science\.nasa\.gov|noirlab\.edu)/", ficha["fuente_url"])
    assert bool(ficha["revisada"]) >= ficha["aprobada"] and bool(ficha["revisada"]) == bool(ficha["revisada_por"])


def _meses(texto: str) -> set[int]:
    """«de octubre a enero» → 10, 11, 12 y 1. «en mayo y junio» → 5 y 6."""
    if encontrado := re.search(rf"de ({'|'.join(MESES)}) a ({'|'.join(MESES)})", texto):
        desde, hasta = (MESES.index(x) + 1 for x in encontrado.groups())
        return {(k - 1) % 12 + 1 for k in range(desde, (hasta if hasta >= desde else hasta + 12) + 1)}
    return {MESES.index(x) + 1 for x in re.findall("|".join(MESES), texto)}


@pytest.mark.parametrize("ficha", [f for f in FICHAS if f["clave"] in CAT.constelaciones], ids=lambda f: f["clave"])
def test_los_meses_y_la_direccion_son_ciertos(ficha):
    """A las 9 de la noche del día 15 de cada mes que dice la ficha, la constelación está arriba y hacia donde dice."""
    texto = ficha["como_encontrarla"]
    meses = _meses(texto) or set(range(1, 13))           # sin meses es «siempre»: la Osa Menor
    muy_abajo = "abajo, al sur" in texto                 # la Cruz del Sur, el Centauro y Carina apenas se asoman
    figura = CAT.figura(ficha["clave"])
    centro = CAT.vec[figura].sum(axis=0) / np.linalg.norm(CAT.vec[figura].sum(axis=0))
    hacia = CAT.vec[figura[0]] if ficha["clave"] in ("Car", "UMi") else centro     # Canopus y la Estrella Polar
    for mes in meses:
        este, norte, arriba = hacia @ local_a_cielo(datetime(2027, mes, 15, 21, 0, tzinfo=MEXICO), **CDMX)
        alt, az = math.degrees(math.asin(arriba)), math.degrees(math.atan2(este, norte)) % 360
        assert (8 if muy_abajo else 14) <= alt <= (30 if muy_abajo else 90), (MESES[mes - 1], round(alt))
        if lado := re.search(r"al (norte|sur)\b", texto):
            aparta = abs((az - {"norte": 0, "sur": 180}[lado.group(1)] + 180) % 360 - 180)
            assert aparta <= 50, (MESES[mes - 1], astronomia.direccion(az))


def test_solo_se_muestran_las_aprobadas(base):
    m.Ficha.objects.all().delete()
    call_command("cargar_fichas", stdout=io.StringIO())
    assert m.Ficha.objects.count() == len(FICHAS)
    m.Ficha.objects.update(aprobada=False)
    assert datos.fichas() == {}
    m.Ficha.objects.filter(pk="Ori").update(aprobada=True, revisada=datetime.now(UTC), revisada_por="Ana")
    assert set(datos.fichas()) == {"Ori"} and datos.fichas()["Ori"]["que_es"].startswith("Es ")


def test_oracle_no_acepta_una_aprobada_sin_revisar(base):
    call_command("cargar_fichas", stdout=io.StringIO())
    with pytest.raises(IntegrityError), transaction.atomic():
        m.Ficha.objects.filter(pk="Ori").update(aprobada=True, revisada=None)


def test_gana_la_revision_mas_nueva(base, tmp_path, monkeypatch):
    """Cargar las fichas otra vez no borra lo que corrigió una persona; exportarlas lo lleva al archivo."""
    archivo = tmp_path / "fichas.yaml"
    archivo.write_text(cargar_fichas.ARCHIVO.read_text(encoding="utf-8"), encoding="utf-8")
    for modulo in (cargar_fichas, exportar_fichas):
        monkeypatch.setattr(modulo, "ARCHIVO", archivo)

    def en_el_archivo():
        return {f["clave"]: f for f in yaml.safe_load(archivo.read_text(encoding="utf-8"))["fichas"]}["Ori"]

    def escribir(**cambio):
        texto = archivo.read_text(encoding="utf-8")
        fichas = yaml.safe_load(texto)["fichas"]
        next(f for f in fichas if f["clave"] == "Ori").update(cambio)
        archivo.write_text(texto[:texto.index("\nfichas:\n") + 1] + yaml.safe_dump({"fichas": fichas}, allow_unicode=True,
                                                                                  sort_keys=False), encoding="utf-8")

    ahora = datetime(2027, 1, 2, 12, 0, tzinfo=UTC)
    m.Ficha.objects.all().delete()
    escribir(aprobada=False, revisada_por=None, revisada=None, que_es="Es un borrador.")
    call_command("cargar_fichas", stdout=io.StringIO())
    escribir(que_es="Es otro borrador.")
    call_command("cargar_fichas", stdout=io.StringIO())
    assert m.Ficha.objects.get(pk="Ori").que_es == "Es otro borrador."            # nadie lo había revisado: manda el archivo
    m.Ficha.objects.filter(pk="Ori").update(que_es="Es lo que corrigió Ana.", aprobada=True, revisada_por="Ana", revisada=ahora)
    escribir(que_es="Es un borrador más nuevo.")
    call_command("cargar_fichas", stdout=io.StringIO())
    assert m.Ficha.objects.get(pk="Ori").que_es == "Es lo que corrigió Ana."      # lo revisado no se pierde
    call_command("exportar_fichas", stdout=io.StringIO())
    assert en_el_archivo() | dict(revisada=None) == en_el_archivo() | dict(
        que_es="Es lo que corrigió Ana.", aprobada=True, revisada_por="Ana", revisada=None)
    assert archivo.read_text(encoding="utf-8").startswith("# Las fichas")         # las explicaciones de arriba siguen
    escribir(que_es="Es lo que corrigió Luis.", revisada_por="Luis", revisada=(ahora + timedelta(days=1)).isoformat())
    call_command("cargar_fichas", stdout=io.StringIO())
    assert m.Ficha.objects.get(pk="Ori").revisada_por == "Luis"                   # una revisión más nueva sí la reemplaza


def test_el_archivo_no_cambia_si_nadie_reviso_nada(base):
    """Cargar y exportar deja el archivo igual, letra por letra."""
    m.Ficha.objects.all().delete()
    call_command("cargar_fichas", stdout=io.StringIO())
    pantalla = io.StringIO()
    call_command("exportar_fichas", pantalla=True, stdout=pantalla)
    assert pantalla.getvalue() == cargar_fichas.ARCHIVO.read_text(encoding="utf-8")


def test_se_revisan_en_el_admin(base):
    from django.contrib.auth.models import User
    from django.test import Client

    call_command("cargar_fichas", stdout=io.StringIO())
    m.Ficha.objects.update(aprobada=False, revisada=None, revisada_por="")
    c = Client()
    c.force_login(User.objects.create_superuser("ana@example.com", password=None))
    url = "/api/admin/sothix_web/ficha/"
    lista, una = c.get(url), c.get(f"{url}Ori/change/")
    assert "Es un cazador" in lista.content.decode() and "noirlab.edu" in una.content.decode()
    ori = m.Ficha.objects.get(pk="Ori")
    textos = {campo: getattr(ori, campo) for campo in (*m.Ficha.TEXTOS, "fuente", "fuente_url")}

    larga = c.post(f"{url}Ori/change/", textos | {"dato": "sol " * 40, "aprobada": "on"})
    assert larga.status_code == 200 and "palabras y caben 45" in larga.content.decode()       # no se guardó
    assert c.post(f"{url}Ori/change/", textos | {"que_es": "Es un cazador.", "aprobada": "on"}).status_code == 302
    ori.refresh_from_db()
    assert ori.aprobada and ori.que_es == "Es un cazador." and ori.revisada_por == "ana" and ori.revisada   # sin su correo

    c.post(url, {"action": "aprobar", "_selected_action": ["Leo", "moon"]})
    assert set(datos.fichas()) == {"Ori", "Leo", "moon"}
    c.post(url, {"action": "dejar_de_mostrar", "_selected_action": ["Leo"]})
    assert set(datos.fichas()) == {"Ori", "moon"} and m.Ficha.objects.get(pk="Leo").que_es       # el texto no se borra
    assert c.post(f"{url}Leo/delete/", {"post": "yes"}).status_code == 403


def test_una_ficha_dificil_no_se_puede_guardar():
    ficha = m.Ficha(clave="X", que_es="La determinación astrométrica posibilita la identificación.",
                    como_encontrarla="Procedimientos probabilísticos interdisciplinarios.", dato="Extraordinariamente.")
    with pytest.raises(ValidationError, match="difícil de leer"):
        ficha.clean()
