"""Lo que llega al iniciar sesión."""
from __future__ import annotations

from ninja import Schema
from pydantic import Field


class Credenciales(Schema):
    usuario: str = Field(min_length=1, max_length=40)
    contrasena: str = Field(min_length=1, max_length=200)
