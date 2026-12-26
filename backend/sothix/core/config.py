"""Configuración leída del entorno (.env en la raíz del proyecto). Es la única fuente: Django la lee de aquí."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# La raíz del proyecto (donde están .env, datos/ y frontend/). Este archivo vive en backend/sothix/core/config.py:
# tres carpetas arriba. Todo el código usa este RAIZ; nadie lo recalcula.
RAIZ = Path(__file__).resolve().parents[3]
if not (RAIZ / "backend").is_dir():
    raise RuntimeError(f"RAIZ mal calculada: {RAIZ} no tiene la carpeta backend/ (¿se movió core/config.py?)")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=RAIZ / ".env", extra="ignore")

    oracle_host: str = "127.0.0.1"
    oracle_port: int = 1521
    oracle_service: str = "FREEPDB1"
    oracle_user: str
    oracle_password: str
    oracle_readonly_user: str = "SOTHIX_LECTOR"
    oracle_readonly_password: str = ""
    demo_user: str = "demo"
    demo_password: str = ""
    django_secret_key: str = ""
    django_debug: bool = False
    # En el servidor: el dominio público (por ejemplo sothix.duckdns.org). Con él se activan HTTPS y cookies seguras.
    dominio: str = ""
    # Carpeta de las fotos de entrenamiento (en Docker, un volumen).
    datos_dir: str = "datos"

    @property
    def entrenamiento_dir(self) -> Path:
        base = Path(self.datos_dir)
        p = (base if base.is_absolute() else RAIZ / base) / "entrenamiento"
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
