"""Configuración leída del entorno (.env en la raíz del proyecto)."""
from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# La raíz del proyecto (donde están .env, modelos/, datos/ y frontend/). Este archivo vive en
# backend/sothix/core/config.py: tres carpetas arriba. Todo el código usa este RAIZ; nadie lo recalcula.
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
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    alerce_base_url: str = "https://api.alerce.online/ztf/v1"
    alerce_stamp_url: str = "https://avro.alerce.online/get_stamp"
    alerce_lsst_url: str = "https://api-lsst.alerce.online"  # alertas públicas de Rubin (LSST)
    alerce_user_agent: str = "SothiX-proyecto-escolar/0.1"
    alerce_max_concurrency: int = 4
    alerce_pause_seconds: float = 0.15
    models_dir: str = "modelos/artefactos"
    demo_user: str = "demo"
    demo_password: str = ""
    django_secret_key: str = ""
    django_debug: bool = False
    # Modo sin red (SOTHIX_SIN_RED=1): no se consulta ninguna fuente externa; todo sale de Oracle y la caché.
    sin_red: bool = Field(False, validation_alias=AliasChoices("SOTHIX_SIN_RED", "SIN_RED"))

    @property
    def database_url(self) -> str:
        return (
            f"oracle+oracledb://{self.oracle_user}:{self.oracle_password}"
            f"@{self.oracle_host}:{self.oracle_port}/?service_name={self.oracle_service}"
        )

    @property
    def models_path(self) -> Path:
        p = RAIZ / self.models_dir
        p.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
