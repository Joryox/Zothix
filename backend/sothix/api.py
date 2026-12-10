"""API REST de SothiX hecha con Django Ninja (dentro de Django). Documentación interactiva en /api/docs.

Este archivo solo crea la API y monta los routers; cada ruta vive en sothix/routers/, agrupada por tema.

Cómo se lee una ruta (por ejemplo, en routers/candidatos.py):
- cada función decorada con `@router.get(...)` o `@router.post(...)` es una ruta; todas cuelgan de /api/v1.
- `s = bd(request)` da la sesión de Oracle de esa petición (sothix_web/middleware.py la confirma o deshace).
- `auth=CABECERA` exige la cabecera propia X-SothiX en las escrituras; `auth=SESION`, además, haber iniciado
  sesión (sothix/utils/auth.py).
- La inteligencia (visión, curvas, agente, plan) vive en sothix/services/, que no sabe nada de Django.
"""
from __future__ import annotations

from sothix_web import arranque  # noqa: F401  (configura Django si este módulo se importa fuera del servidor)

# isort: split

from ninja import NinjaAPI

from sothix.routers import (
    candidatos,
    cielo,
    cuentas,
    imagenes,
    modelos,
    panel,
    plan,
    preguntale,
    recorrido,
    salud,
    tu_cielo,
    vivo,
)
from sothix.utils.json import Renderizador


class SothixAPI(NinjaAPI):
    def openapi(self) -> dict:
        """El esquema OpenAPI como diccionario: lo leen docgen (tabla de rutas del PDF) y `make coherencia`."""
        return self.get_openapi_schema(path_prefix="/api/")


app = SothixAPI(title="SothiX API", version="5.0.0",
                description="Filtrado, clasificación y priorización de alertas astronómicas (ZTF y Rubin vía ALeRCE), "
                            "hecha con Django y Django Ninja. Los candidatos son para revisión humana: el sistema no "
                            "reporta a catálogos oficiales.",
                docs_url="/docs", openapi_url="/openapi.json", renderer=Renderizador(), urls_namespace="sothix")

# Cada router agrupa las rutas de un tema; todas quedan bajo /api/v1 (este orden es el de /api/docs).
app.add_router("/v1", cuentas.router)
app.add_router("/v1", candidatos.router)
app.add_router("/v1", panel.router)
app.add_router("/v1", imagenes.router)
app.add_router("/v1", plan.router)
app.add_router("/v1", modelos.router)
app.add_router("/v1", recorrido.router)
app.add_router("/v1", cielo.router)
app.add_router("/v1", vivo.router)
app.add_router("/v1", preguntale.router)
app.add_router("/v1", salud.router)
app.add_router("/v1", tu_cielo.router)
