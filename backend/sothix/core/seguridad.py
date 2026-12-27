"""Dos límites, para que nadie abuse del servidor:
- Al iniciar sesión: 5 fallos en 15 minutos bloquean ese usuario desde esa dirección.
- Al analizar: 60 fotos por minuto desde una misma dirección. Es holgado a propósito: un salón completo sale a internet
  con la misma dirección.
Las contraseñas las guarda Django con scrypt (settings.PASSWORD_HASHERS) y la sesión es su cookie httpOnly."""
from __future__ import annotations

import time
from collections import defaultdict

MAX_INTENTOS, VENTANA_S = 5, 15 * 60
MAX_FOTOS, VENTANA_FOTOS_S = 60, 60
_intentos: dict[str, list[float]] = defaultdict(list)
_fotos: dict[str, list[float]] = defaultdict(list)


def bloqueado(clave: str) -> bool:
    ahora = time.monotonic()
    _intentos[clave] = [t for t in _intentos[clave] if ahora - t < VENTANA_S]
    return len(_intentos[clave]) >= MAX_INTENTOS


def registrar_fallo(clave: str) -> None:
    _intentos[clave].append(time.monotonic())


def limpiar(clave: str) -> None:
    _intentos.pop(clave, None)


def demasiadas_fotos(direccion: str) -> bool:
    """Dice si esa dirección ya llegó al límite de fotos por minuto. Si no, cuenta esta foto."""
    ahora = time.monotonic()
    _fotos[direccion] = [t for t in _fotos[direccion] if ahora - t < VENTANA_FOTOS_S]
    if len(_fotos[direccion]) >= MAX_FOTOS:
        return True
    _fotos[direccion].append(ahora)
    return False
