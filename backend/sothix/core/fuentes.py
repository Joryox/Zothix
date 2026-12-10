"""¿Responde una fuente externa? (ALeRCE, SkyView, Aladin…) sin quedarse esperando.

Las fuentes externas solo sirven para *actualizar*: si no responden, SothiX sigue con lo que ya tiene en Oracle.
Para no hacer esperar a cada petición, se recuerda la última falla durante 5 minutos (y el último éxito
durante 1 minuto): mientras tanto la respuesta es inmediata. Con `SOTHIX_SIN_RED=1` nunca se sale a la red.
"""
from __future__ import annotations

import threading
import time

import httpx

from sothix.core.config import get_settings

MEMORIA_FALLA_S = 300  # 5 minutos: no se reintenta una fuente caída en cada clic
MEMORIA_EXITO_S = 60  # 1 minuto: evita una consulta de prueba antes de cada petición real
_candado = threading.Lock()
_fallas: dict[str, float] = {}  # nombre -> momento (monotónico) de la última falla
_exitos: dict[str, float] = {}  # nombre -> momento del último éxito


def sin_red() -> bool:
    """Modo «sin red» forzado (demostración o servidor aislado)."""
    return bool(get_settings().sin_red)


def disponible(nombre: str, url: str, timeout: float = 3.0, *, rechazar: str | None = None) -> bool:
    """True si `url` responde en menos de `timeout` segundos (plazo total, también con redirecciones).
    Cualquier respuesta HTTP que no sea 5xx cuenta como «responde»: un 404 o 405 demuestra que el servidor
    está ahí. Con `rechazar`, se descarga la página y no debe contener ese texto (p. ej. «unavailable»)."""
    if sin_red():
        return False
    ahora = time.monotonic()
    with _candado:
        if ahora - _fallas.get(nombre, -1e9) < MEMORIA_FALLA_S:
            return False
        if ahora - _exitos.get(nombre, -1e9) < MEMORIA_EXITO_S:
            return True
    resultado: dict[str, bool] = {}

    def sondear() -> None:
        try:
            if rechazar:
                r = _cliente().get(url, timeout=timeout)
                ok = r.status_code < 500 and rechazar.lower() not in r.text[:3000].lower()
            else:
                r = _cliente().head(url, timeout=timeout)  # HEAD: solo encabezados, lo más ligero posible
                ok = r.status_code < 500
        except httpx.HTTPError:  # sin DNS, sin ruta, tiempo agotado…
            ok = False
        resultado["ok"] = ok
        # Si la respuesta llega tarde (después del plazo) también se anota: un servidor lento pero vivo
        # deja de contarse como caído en cuanto contesta.
        (marcar_exito if ok else marcar_falla)(nombre)

    # El tiempo límite de httpx es por fase (conexión, lectura…); el hilo garantiza un plazo TOTAL.
    hilo = threading.Thread(target=sondear, daemon=True)
    hilo.start()
    hilo.join(timeout)
    if "ok" not in resultado:
        marcar_falla(nombre)
        return False
    return resultado["ok"]


_http: httpx.Client | None = None


def _cliente() -> httpx.Client:
    """Un solo cliente HTTP compartido (seguro entre hilos): reutiliza conexiones y certificados,
    así cada comprobación tarda lo que tarda la red y no lo que tarda preparar TLS."""
    global _http
    with _candado:
        if _http is None:
            _http = httpx.Client(follow_redirects=True, headers={"User-Agent": get_settings().alerce_user_agent})
        return _http


def marcar_falla(nombre: str) -> None:
    """Quien sufre una falla real (p. ej. SkyView agotó el tiempo) la anota para que nadie más espere."""
    with _candado:
        _fallas[nombre] = time.monotonic()
        _exitos.pop(nombre, None)


def marcar_exito(nombre: str) -> None:
    with _candado:
        _exitos[nombre] = time.monotonic()
        _fallas.pop(nombre, None)


def conocido(nombre: str) -> bool | None:
    """Último estado conocido sin salir a la red: True, False o None si nunca se comprobó (o caducó)."""
    if sin_red():
        return False
    ahora = time.monotonic()
    with _candado:
        if ahora - _fallas.get(nombre, -1e9) < MEMORIA_FALLA_S:
            return False
        if ahora - _exitos.get(nombre, -1e9) < MEMORIA_EXITO_S:
            return True
    return None


def olvidar() -> None:
    """Borra la memoria (pruebas, o al volver la red y querer comprobar de inmediato)."""
    with _candado:
        _fallas.clear()
        _exitos.clear()
