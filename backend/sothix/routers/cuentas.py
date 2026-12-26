"""Rutas de la sesión: entrar, salir y quién soy. Analizar fotos es libre; las fotos de entrenamiento piden sesión.
Las cuentas son las de Django (tabla auth_user, contraseñas con scrypt)."""
from __future__ import annotations

from django.contrib.auth import authenticate, login, logout
from django.http import HttpRequest
from ninja import Schema
from ninja.errors import HttpError

from sothix.core.seguridad import bloqueado, limpiar, registrar_fallo
from sothix.utils.auth import CABECERA, LECTURA_CON_SESION
from sothix.utils.hilos import RouterEnHilos

router = RouterEnHilos(tags=["sesión"])


class Credenciales(Schema):
    usuario: str
    contrasena: str


def _yo(u) -> dict:
    return dict(usuario=u.username, nombre=u.get_full_name() or u.username, admin=u.is_staff)


@router.post("/auth/entrar", auth=CABECERA, summary="Inicia la sesión")
def entrar(request: HttpRequest, datos: Credenciales):
    clave = f"{datos.usuario}|{request.META.get('REMOTE_ADDR', '')}"
    if bloqueado(clave):
        raise HttpError(429, "Demasiados intentos. Espera 15 minutos.")
    u = authenticate(request, username=datos.usuario, password=datos.contrasena)
    if u is None:
        registrar_fallo(clave)
        raise HttpError(401, "Usuario o contraseña incorrectos")
    limpiar(clave)
    login(request, u)
    return _yo(u)


@router.post("/auth/salir", auth=CABECERA, summary="Cierra la sesión")
def salir(request: HttpRequest):
    logout(request)
    return {"ok": True}


@router.get("/auth/yo", auth=LECTURA_CON_SESION, summary="Dice quién tiene la sesión iniciada")
def yo(request: HttpRequest):
    return _yo(request.auth)
