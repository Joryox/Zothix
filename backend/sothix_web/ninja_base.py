"""Piezas comunes de la API (Django Ninja): rutas que corren en su propio hilo y la cabecera propia."""
from __future__ import annotations

import asyncio
import functools
import inspect

from django.db import close_old_connections
from django.http import HttpRequest
from ninja import Router
from ninja.errors import HttpError
from ninja.security import APIKeyHeader


def en_hilo(vista):
    """Convierte una vista normal en una que corre en su propio hilo.

    Bajo ASGI, Django ejecuta las vistas síncronas de una en una en un solo hilo compartido: una imagen
    lenta (Grad-CAM, SkyView, una foto en «Mira tu cielo») frenaría a todas las demás peticiones."""

    @functools.wraps(vista)
    async def envoltura(*args, **kwargs):
        def correr():
            try:
                return vista(*args, **kwargs)
            finally:
                close_old_connections()  # conexiones de Django abiertas en este hilo (admin, Mira tu cielo)
        return await asyncio.to_thread(correr)

    # Ninja lee los tipos de los parámetros desde la firma; con `from __future__ import annotations` son texto
    # y los buscaría en ESTE módulo. Se resuelven aquí, con los nombres del módulo de la vista.
    envoltura.__signature__ = inspect.signature(vista, eval_str=True)
    return envoltura


class RouterEnHilos(Router):
    """Router que aplica `en_hilo` a todas sus rutas (para no repetirlo en cada una)."""

    def add_api_operation(self, path, methods, view_func, **kwargs):
        if not asyncio.iscoroutinefunction(view_func):
            view_func = en_hilo(view_func)
        return super().add_api_operation(path, methods, view_func, **kwargs)


class Cabecera(APIKeyHeader):
    """Defensa contra peticiones de otros sitios: las escrituras exigen esta cabecera propia
    (un sitio ajeno no puede añadirla sin permiso del navegador)."""

    param_name = "X-SothiX"

    def authenticate(self, request: HttpRequest, key: str | None):
        if key != "1":
            raise HttpError(403, "Falta la cabecera X-SothiX")
        return True


CABECERA = Cabecera()
