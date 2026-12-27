"""Toma capturas reales de las pantallas (Firefox sin ventana) en modo oscuro, claro y celular. Son todas menos
«Apuntar», que necesita la cámara y la brújula de un celular.

Necesita la API (make api) y la interfaz (make web) encendidas. Con ?captura=1 la interfaz quita las animaciones y
una imagen lenta retiene el evento «load» (?espera=ms) para fotografiar la pantalla ya con datos.

«Fotos de entrenamiento» pide sesión: se fotografía con la cuenta de demostración (DEMO_USER de .env). Para eso se
crea una sesión de Django y se guarda su cookie en un perfil de Firefox temporal, que se borra al terminar; la
contraseña nunca se usa ni se escribe."""
from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import tempfile
import time
from pathlib import Path
from urllib.parse import urlparse

RAIZ = Path(__file__).resolve().parents[2]
SALIDA = RAIZ / "docs" / "generado" / "capturas"
BASE = os.environ.get("SOTHIX_CAPTURAS", "http://127.0.0.1:5173")

# clave del archivo → (ruta, milisegundos de espera). «Analizar» abre un ejemplo y espera a que el servidor responda.
PAGINAS = {
    "inicio": ("/", 4000),
    "analizar": ("/analizar?ejemplo=via_lactea.jpg", 15000),
    "planetario": ("/planetario?fecha=2026-12-28T21:00", 8000),
    "como-funciona": ("/como-funciona", 6000),
    "entrenamiento": ("/entrenamiento", 5000),
}
CON_SESION = {"entrenamiento"}
MODOS = (("oscuro", "oscuro", (1360, 1500)), ("claro", "claro", (1360, 1500)), ("movil", "oscuro", (390, 1700)))
# Desde qué altura se recorta cada captura para el documento (escritorio, celular): en «Analizar» lo importante es el
# resultado, que queda más abajo que el formulario.
RECORTE = {"analizar": (590, 880)}


def tomar(url: str, archivo: Path, ancho: int, alto: int, perfil: Path | None = None) -> bool:
    extra = ["-profile", str(perfil), "-no-remote"] if perfil else []
    subprocess.run(["firefox", "--headless", *extra, f"--window-size={ancho},{alto}", "--screenshot", str(archivo), url],
                   capture_output=True, timeout=180)
    return archivo.exists() and archivo.stat().st_size > 5000


def perfil_con_sesion() -> Path | None:
    """Un perfil de Firefox temporal con la cookie de una sesión nueva de la cuenta de demostración."""
    import sys
    sys.path.insert(0, str(RAIZ / "backend"))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sothix_web.settings")
    import django
    django.setup()
    from django.conf import settings
    from django.contrib.auth import BACKEND_SESSION_KEY, HASH_SESSION_KEY, SESSION_KEY, get_user_model
    from django.contrib.sessions.backends.db import SessionStore

    from sothix.core.config import get_settings
    usuario = get_user_model().objects.filter(username=getattr(get_settings(), "demo_user", None) or "").first()
    if usuario is None:
        return None
    sesion = SessionStore()
    sesion[SESSION_KEY] = str(usuario.pk)
    sesion[BACKEND_SESSION_KEY] = "django.contrib.auth.backends.ModelBackend"
    sesion[HASH_SESSION_KEY] = usuario.get_session_auth_hash()
    sesion.set_expiry(3600)
    sesion.create()
    perfil = Path(tempfile.mkdtemp(prefix="sothix_firefox_"))
    tomar("about:blank", perfil / "inicio.png", 400, 300, perfil)   # Firefox crea cookies.sqlite con su formato
    host = urlparse(BASE).hostname or "127.0.0.1"
    vence = int(time.time()) + 3600
    with sqlite3.connect(perfil / "cookies.sqlite") as db:
        db.execute("insert into moz_cookies (originAttributes, name, value, host, path, expiry, lastAccessed, "
                   "creationTime, isSecure, isHttpOnly, inBrowserElement, sameSite, schemeMap) "
                   "values ('', ?, ?, ?, '/', ?, ?, ?, 0, 1, 0, 1, 1)",
                   (settings.SESSION_COOKIE_NAME, sesion.session_key, host, vence * 1000, int(time.time() * 1e6),
                    int(time.time() * 1e6)))
    return perfil


def correr(solo: set[str] | None = None) -> list[str]:
    SALIDA.mkdir(parents=True, exist_ok=True)
    hechas = []
    perfil = perfil_con_sesion() if CON_SESION & (solo or set(PAGINAS)) else None
    try:
        for clave, (ruta, espera) in PAGINAS.items():
            if solo and clave not in solo:
                continue
            for modo, tema, (w, h) in MODOS:
                f = SALIDA / f"{clave}_{modo}.png"
                f.unlink(missing_ok=True)
                sep = "&" if "?" in ruta else "?"
                url = f"{BASE}{ruta}{sep}tema={tema}&captura=1&espera={espera}"
                if tomar(url, f, w, h + RECORTE.get(clave, (0, 0))[modo == "movil"],
                         perfil if clave in CON_SESION else None):
                    hechas.append(f.name)
    finally:
        if perfil:
            shutil.rmtree(perfil, ignore_errors=True)
    return hechas


if __name__ == "__main__":
    print(correr())
