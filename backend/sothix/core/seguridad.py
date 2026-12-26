"""Límite de intentos al iniciar sesión: 5 fallos en 15 minutos bloquean ese usuario desde esa dirección.
Las contraseñas las guarda Django con scrypt (settings.PASSWORD_HASHERS) y la sesión es su cookie httpOnly."""
from __future__ import annotations

import time
from collections import defaultdict

MAX_INTENTOS, VENTANA_S = 5, 15 * 60
_intentos: dict[str, list[float]] = defaultdict(list)


def bloqueado(clave: str) -> bool:
    ahora = time.monotonic()
    _intentos[clave] = [t for t in _intentos[clave] if ahora - t < VENTANA_S]
    return len(_intentos[clave]) >= MAX_INTENTOS


def registrar_fallo(clave: str) -> None:
    _intentos[clave].append(time.monotonic())


def limpiar(clave: str) -> None:
    _intentos.pop(clave, None)
