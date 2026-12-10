"""Configuración de Django. Todo sale de .env a través de sothix.core.config (una sola fuente)."""
from __future__ import annotations

import secrets
from pathlib import Path

from sothix.core.config import get_settings

cfg = get_settings()
BASE_DIR = Path(__file__).resolve().parent.parent  # backend/

DEBUG = cfg.django_debug
# Sin clave en .env (instalación vieja): una aleatoria por arranque; solo cierra las sesiones del admin.
SECRET_KEY = cfg.django_secret_key or secrets.token_urlsafe(50)
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver", "api", "0.0.0.0"]  # noqa: S104 (dentro de Docker)
CSRF_TRUSTED_ORIGINS = ["http://127.0.0.1:5173", "http://localhost:5173", "http://localhost", "http://127.0.0.1",
                        "http://127.0.0.1:8080", "http://localhost:8080"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "ninja",
    "sothix_web",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "sothix_web.middleware.SesionBaseDatos",
]

ROOT_URLCONF = "sothix_web.urls"
ASGI_APPLICATION = "sothix_web.asgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

# Oracle en Docker: la MISMA base y el MISMO esquema que usa el motor de IA.
# Con HOST y PORT vacíos, NAME se toma como cadena Easy Connect (host:puerto/servicio).
DATABASES = {"default": {
    "ENGINE": "django.db.backends.oracle",
    "NAME": f"{cfg.oracle_host}:{cfg.oracle_port}/{cfg.oracle_service}",
    "USER": cfg.oracle_user,
    "PASSWORD": cfg.oracle_password,
    "HOST": "",
    "PORT": "",
    "CONN_MAX_AGE": 0,
}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LANGUAGE_CODE = "es-mx"
TIME_ZONE = "America/Mexico_City"
USE_I18N = True
USE_TZ = True

# El admin vive bajo /api para pasar por el mismo proxy (Vite en desarrollo, nginx en Docker).
STATIC_URL = "/api/static/"
STATIC_ROOT = BASE_DIR / "static_build"

# Fotos de «Mira tu cielo»: hasta 6 MB, en memoria, nunca se escriben a disco ni a la base.
DATA_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 6 * 1024 * 1024

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
X_FRAME_OPTIONS = "DENY"
