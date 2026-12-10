"""Una sesión de SQLAlchemy por petición, con la misma función que usa el resto del sistema (sothix/core/db.py:get_session).

La vista pide la sesión con `bd(request)`; al terminar la petición se confirma si salió bien
(status < 400) y se deshace si no. Así una petición nunca deja cambios a medias en Oracle.

Funciona en modo síncrono y asíncrono: si un middleware fuera solo síncrono, Django atendería las
peticiones de una en una y una imagen lenta frenaría a toda la aplicación."""
from __future__ import annotations

import asyncio

from asgiref.sync import iscoroutinefunction, markcoroutinefunction
from sqlalchemy.orm import Session

from sothix.core.db import nueva_sesion


def bd(request) -> Session:
    s = getattr(request, "_sothix_bd", None)
    if s is None:
        s = request._sothix_bd = nueva_sesion()
    return s


def _cerrar(request, ok: bool) -> None:
    s = getattr(request, "_sothix_bd", None)
    if s is None:
        return
    try:
        s.commit() if ok else s.rollback()
    finally:
        s.close()
        request._sothix_bd = None


class SesionBaseDatos:
    sync_capable = True
    async_capable = True

    def __init__(self, get_response):
        self.get_response = get_response
        if iscoroutinefunction(get_response):
            markcoroutinefunction(self)

    def __call__(self, request):
        if iscoroutinefunction(self):
            return self._asincrono(request)
        try:
            resp = self.get_response(request)
        except Exception:
            _cerrar(request, ok=False)
            raise
        _cerrar(request, ok=resp.status_code < 400)
        return resp

    async def _asincrono(self, request):
        try:
            resp = await self.get_response(request)
        except Exception:
            await asyncio.to_thread(_cerrar, request, False)
            raise
        # Una transmisión (SSE) abre y cierra sus propias sesiones; aquí solo se cierra la de la vista.
        await asyncio.to_thread(_cerrar, request, resp.status_code < 400)
        return resp
