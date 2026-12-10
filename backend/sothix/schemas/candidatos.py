"""Lo que llega al marcar un candidato como pendiente, revisado o descartado."""
from __future__ import annotations

from ninja import Schema
from pydantic import Field


class Revision(Schema):
    estado: str = Field(pattern="^(pendiente|revisado|descartado)$")
    comentario: str | None = Field(default=None, max_length=500)
