"""API REST de SothiX hecha con Django Ninja (dentro de Django). Documentación interactiva en /api/docs.

Este archivo solo crea la API y monta los routers; cada ruta vive en sothix/routers/, agrupada por tema, y todas
cuelgan de /api/v1. Cómo se lee una ruta (por ejemplo, en routers/analisis.py):
- cada función decorada con `@router.get(...)` o `@router.post(...)` es una ruta;
- `auth=CABECERA` exige la cabecera propia X-SothiX en las escrituras; `auth=SESION`, además, haber iniciado sesión
  (sothix/utils/auth.py);
- las tablas se leen y escriben con el ORM de Django (sothix_web/models.py);
- la inteligencia (los 6 pasos del análisis) vive en sothix/services/ia/, que no sabe nada de Django.
"""
from __future__ import annotations

from sothix_web import arranque  # noqa: F401  (configura Django si este módulo se importa fuera del servidor)

# isort: split

from ninja import NinjaAPI

from sothix.routers import analisis, catalogo, cielo, cuentas, entrenamiento, modelos, salud
from sothix.utils.json import Renderizador

VERSION = "6.0.0"


class SothixAPI(NinjaAPI):
    def openapi(self) -> dict:
        """El esquema OpenAPI como diccionario: lo leen docgen (tabla de rutas del PDF) y `make coherencia`."""
        return self.get_openapi_schema(path_prefix="/api/")


app = SothixAPI(title="SothiX API", version=VERSION,
                description="Reconoce estrellas, constelaciones y planetas en fotografías del cielo nocturno. "
                            "Hecha con Django y Django Ninja; los datos viven en Oracle.",
                docs_url="/docs", openapi_url="/openapi.json", renderer=Renderizador(), urls_namespace="sothix")

# Cada router agrupa las rutas de un tema; todas quedan bajo /api/v1 (este orden es el de /api/docs).
app.add_router("/v1", analisis.router)
app.add_router("/v1", catalogo.router)
app.add_router("/v1", cielo.router)
app.add_router("/v1", entrenamiento.router)
app.add_router("/v1", modelos.router)
app.add_router("/v1", cuentas.router)
app.add_router("/v1", salud.router)
