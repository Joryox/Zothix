"""Cuentas y sesiones: contraseñas con scrypt, token aleatorio en cookie httpOnly, límite de intentos."""
from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import secrets
import time
from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from sothix.models import AppUser, UserSession

COOKIE = "sothix_sesion"
DURACION = dt.timedelta(hours=8)
N, R, P = 2 ** 14, 8, 1
_intentos: dict[str, list[float]] = defaultdict(list)
MAX_INTENTOS, VENTANA_S = 5, 15 * 60


def hash_contrasena(c: str) -> str:
    sal = secrets.token_bytes(16)
    h = hashlib.scrypt(c.encode(), salt=sal, n=N, r=R, p=P, dklen=32)
    return f"scrypt${N}${R}${P}${base64.b64encode(sal).decode()}${base64.b64encode(h).decode()}"


def verificar(c: str, guardado: str) -> bool:
    try:
        _, n, r, p, sal, h = guardado.split("$")
        calc = hashlib.scrypt(c.encode(), salt=base64.b64decode(sal), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(calc, base64.b64decode(h))
    except (ValueError, TypeError):
        return False


def bloqueado(clave: str) -> bool:
    ahora = time.monotonic()
    _intentos[clave] = [t for t in _intentos[clave] if ahora - t < VENTANA_S]
    return len(_intentos[clave]) >= MAX_INTENTOS


def registrar_fallo(clave: str) -> None:
    _intentos[clave].append(time.monotonic())


def _h(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def crear_sesion(s: Session, user: AppUser) -> str:
    token = secrets.token_urlsafe(32)
    s.add(UserSession(user_id=user.id, token_hash=_h(token),
                      expires_at=dt.datetime.now(dt.UTC) + DURACION))
    return token


def usuario_de(s: Session, token: str | None) -> AppUser | None:
    if not token:
        return None
    ses = s.scalar(select(UserSession).where(UserSession.token_hash == _h(token)))
    if ses is None:
        return None
    exp = ses.expires_at if ses.expires_at.tzinfo else ses.expires_at.replace(tzinfo=dt.UTC)
    if exp < dt.datetime.now(dt.UTC):
        s.delete(ses)
        return None
    return s.get(AppUser, ses.user_id)


def cerrar_sesion(s: Session, token: str | None) -> None:
    if token:
        ses = s.scalar(select(UserSession).where(UserSession.token_hash == _h(token)))
        if ses is not None:
            s.delete(ses)


def crear_o_actualizar(s: Session, usuario: str, nombre: str, contrasena: str) -> AppUser:
    u = s.scalar(select(AppUser).where(AppUser.username == usuario))
    if u is None:
        u = AppUser(username=usuario, display_name=nombre, password_hash=hash_contrasena(contrasena))
        s.add(u)
    else:
        u.password_hash = hash_contrasena(contrasena)
        u.display_name = nombre
    s.flush()
    return u
