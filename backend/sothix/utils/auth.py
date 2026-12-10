"""Quién puede escribir: la cabecera propia X-SothiX (CABECERA) y, además, haber iniciado sesión (SESION).

- `auth=CABECERA` en una ruta exige la cabecera X-SothiX: un sitio ajeno no puede añadirla sin permiso del navegador.
- `auth=SESION` exige la cabecera y la cookie de sesión; el usuario queda en `request.auth`.
"""
from __future__ import annotations

from django.http import HttpRequest
from ninja.errors import HttpError
from ninja.security import APIKeyCookie, APIKeyHeader

from sothix.core.seguridad import COOKIE, usuario_de
from sothix_web.middleware import bd


class Cabecera(APIKeyHeader):
    """Defensa contra peticiones de otros sitios: las escrituras exigen esta cabecera propia
    (un sitio ajeno no puede añadirla sin permiso del navegador)."""

    param_name = "X-SothiX"

    def authenticate(self, request: HttpRequest, key: str | None):
        if key != "1":
            raise HttpError(403, "Falta la cabecera X-SothiX")
        return True


CABECERA = Cabecera()


class Sesion(APIKeyCookie):
    """Exige haber iniciado sesión (cookie httpOnly con un token aleatorio; en Oracle solo se guarda su hash)."""

    param_name = COOKIE

    def __init__(self, exige_cabecera: bool = True):
        super().__init__(csrf=False)  # la protección es la cabecera propia y SameSite=Strict
        self.exige_cabecera = exige_cabecera

    def authenticate(self, request: HttpRequest, key: str | None):
        if self.exige_cabecera and request.headers.get("X-SothiX") != "1":
            raise HttpError(403, "Falta la cabecera X-SothiX")
        u = usuario_de(bd(request), key)
        if u is None:
            raise HttpError(401, "Inicia sesión para marcar candidatos")
        return u  # queda en request.auth


SESION = Sesion()
