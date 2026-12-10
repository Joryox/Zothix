"""Rutas de la sesión: entrar, salir y quién soy. Mirar es libre; marcar candidatos requiere iniciar sesión."""
from __future__ import annotations

from django.http import HttpRequest, HttpResponse
from ninja.errors import HttpError
from sqlalchemy import select

from sothix.core.seguridad import (
    COOKIE,
    DURACION,
    bloqueado,
    cerrar_sesion,
    crear_sesion,
    registrar_fallo,
    verificar,
)
from sothix.models import AppUser
from sothix.schemas.cuentas import Credenciales
from sothix.utils.auth import CABECERA, Sesion
from sothix.utils.hilos import RouterEnHilos
from sothix_web.middleware import bd

router = RouterEnHilos()


@router.post("/auth/entrar", tags=["sesión"], auth=CABECERA)
def entrar(request: HttpRequest, datos: Credenciales, response: HttpResponse):
    s = bd(request)
    clave = f"{datos.usuario}|{request.META.get('REMOTE_ADDR', '')}"
    if bloqueado(clave):
        raise HttpError(429, "Demasiados intentos. Espera 15 minutos.")
    u = s.scalar(select(AppUser).where(AppUser.username == datos.usuario))
    if u is None or not verificar(datos.contrasena, u.password_hash):
        registrar_fallo(clave)
        raise HttpError(401, "Usuario o contraseña incorrectos")
    token = crear_sesion(s, u)
    response.set_cookie(COOKIE, token, httponly=True, samesite="Strict", max_age=int(DURACION.total_seconds()),
                        secure=False, path="/")  # en producción con HTTPS: secure=True
    return {"usuario": u.username, "nombre": u.display_name}


@router.post("/auth/salir", tags=["sesión"], auth=CABECERA)
def salir(request: HttpRequest, response: HttpResponse):
    cerrar_sesion(bd(request), request.COOKIES.get(COOKIE))
    response.delete_cookie(COOKIE, path="/")
    return {"ok": True}


@router.get("/auth/yo", tags=["sesión"], auth=Sesion(exige_cabecera=False))
def yo(request: HttpRequest):
    u: AppUser = request.auth
    return {"usuario": u.username, "nombre": u.display_name}
