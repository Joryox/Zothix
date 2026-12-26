"""Quién puede escribir: la cabecera propia X-SothiX (CABECERA) y, además, haber iniciado sesión (SESION).

- `auth=CABECERA` exige la cabecera X-SothiX: otra página no puede añadirla sin permiso del navegador (defensa contra
  peticiones de otros sitios, CSRF).
- `auth=SESION` exige además la sesión de Django (cookie httpOnly); el usuario queda en `request.auth`.
"""
from __future__ import annotations

from django.http import HttpRequest
from ninja.errors import HttpError
from ninja.security import APIKeyHeader


class Cabecera(APIKeyHeader):
    param_name = "X-SothiX"

    def authenticate(self, request: HttpRequest, key: str | None):
        if key != "1":
            raise HttpError(403, "Falta la cabecera X-SothiX")
        return True


CABECERA = Cabecera()


class Sesion:
    """Ninja ejecuta esta comprobación en un hilo aparte, así que puede leer la sesión de la base de datos."""

    def __init__(self, exige_cabecera: bool = True):
        self.exige_cabecera = exige_cabecera

    def __call__(self, request: HttpRequest):
        if self.exige_cabecera and request.headers.get("X-SothiX") != "1":
            raise HttpError(403, "Falta la cabecera X-SothiX")
        if not request.user.is_authenticated:
            raise HttpError(401, "Inicia sesión para continuar")
        return request.user


SESION = Sesion()
LECTURA_CON_SESION = Sesion(exige_cabecera=False)
