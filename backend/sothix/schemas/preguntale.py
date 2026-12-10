"""Lo que llega al hacerle una pregunta al agente conversacional («Pregúntale a SothiX»)."""
from __future__ import annotations

from ninja import Schema
from pydantic import Field


class Pregunta(Schema):
    pregunta: str = Field(min_length=1, max_length=500)
    conversacion: str | None = Field(default=None, max_length=36, pattern="^[0-9a-f-]{8,36}$")
