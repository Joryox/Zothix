"""Puente entre Oracle y la inteligencia: arma el catálogo, el modelo activo y las fichas a partir de las tablas.

sothix/services/ia no sabe nada de Django ni de Oracle; aquí se leen las tablas con el ORM y se le entregan
objetos de Python. El catálogo y el modelo se guardan en memoria: el catálogo una vez por arranque y el modelo hasta que
cambia cuál está activo."""
from __future__ import annotations

import logging
import threading
from functools import lru_cache

from django.utils import timezone

from sothix.services.ia import explicacion, reconocimiento, segmentacion
from sothix.services.ia.catalogo import Catalogo, desde_csv
from sothix_web import models as m

log = logging.getLogger(__name__)
_candado = threading.Lock()
_modelo: segmentacion.Modelo | None = None


@lru_cache(maxsize=1)
def catalogo() -> Catalogo:
    """El catálogo desde Oracle (tablas estrella, constelacion y linea_constelacion). Si la base aún está vacía
    (falta `python manage.py cargar_catalogo`), se usan los mismos datos desde los CSV y se avisa en la bitácora."""
    estrellas = list(m.Estrella.objects.values("hip", "ra", "dec", "magnitud", "color_bv", "designacion", "nombre",
                                                "constelacion_id"))
    if not estrellas:
        log.warning("El catálogo de Oracle está vacío: se usa setup/catalogo/*.csv (ejecuta cargar_catalogo).")
        return desde_csv()
    for e in estrellas:
        e["constelacion"] = e.pop("constelacion_id")
    constelaciones = list(m.Constelacion.objects.values("abreviatura", "nombre", "nombre_latin", "ra_etiqueta",
                                                         "dec_etiqueta", "rango"))
    lineas = [dict(constelacion=c, hip_inicio=a, hip_fin=b) for c, a, b in
              m.LineaConstelacion.objects.values_list("constelacion_id", "estrella_inicio_id", "estrella_fin_id")]
    return Catalogo.desde_filas(estrellas, constelaciones, lineas)


def preparar() -> None:
    """Carga lo que más tarda (el catálogo, su índice de triángulos, el modelo y las tablas de astropy), para que la
    primera foto no espere. La usa el servidor al arrancar (asgi.py)."""
    reconocimiento.indice(catalogo())
    modelo_activo()
    explicacion.esta_noche(catalogo(), timezone.now())


def fichas() -> dict[str, dict]:
    """Las fichas que ya aprobó una persona. Se leen cada vez, para que una corrección se vea de inmediato."""
    campos = ("clave", "nombre", *m.Ficha.TEXTOS, "fuente", "fuente_url")
    return {f["clave"]: f for f in m.Ficha.objects.filter(aprobada=True).values(*campos)}


def modelo_activo() -> segmentacion.Modelo:
    """El modelo marcado como activo en la tabla modelo (o la regla escrita a mano si no hay ninguno)."""
    global _modelo
    fila = m.Modelo.objects.filter(activo=True).values("id", "tipo", "version").first()
    if fila is None:
        return segmentacion.Modelo("regla")
    with _candado:
        if _modelo is None or _modelo.id != fila["id"]:
            datos = m.Modelo.objects.filter(pk=fila["id"]).values_list("parametros", flat=True).first()
            _modelo = segmentacion.Modelo.desde_bytes(fila["tipo"], bytes(datos) if datos else None,
                                                      str(fila["version"]), fila["id"])
        return _modelo
