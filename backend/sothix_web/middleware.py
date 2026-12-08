"""Una sesión de SQLAlchemy por petición, como hacía la dependencia de FastAPI (sothix/db.py:get_session).

La vista pide la sesión con `bd(request)`; al terminar la petición se confirma si salió bien
(status < 400) y se deshace si no. Así una petición nunca deja cambios a medias en Oracle."""
from __future__ import annotations

from sqlalchemy.orm import Session

from sothix.db import nueva_sesion


def bd(request) -> Session:
    s = getattr(request, "_sothix_bd", None)
    if s is None:
        s = request._sothix_bd = nueva_sesion()
    return s


class SesionBaseDatos:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        try:
            resp = self.get_response(request)
        except Exception:
            self._cerrar(request, ok=False)
            raise
        # Una transmisión (SSE) abre y cierra sus propias sesiones; aquí solo se cierra la de la vista.
        self._cerrar(request, ok=resp.status_code < 400)
        return resp

    @staticmethod
    def _cerrar(request, ok: bool) -> None:
        s = getattr(request, "_sothix_bd", None)
        if s is None:
            return
        try:
            s.commit() if ok else s.rollback()
        finally:
            s.close()
            request._sothix_bd = None
