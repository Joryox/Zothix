"""Cómo salen en las respuestas JSON los números de Oracle, las fechas y las horas."""
from __future__ import annotations

import datetime as dt
import decimal
from zoneinfo import ZoneInfo

import numpy as np
from ninja.renderers import JSONRenderer
from ninja.responses import NinjaJSONEncoder


class CodificadorJSON(NinjaJSONEncoder):
    """Oracle entrega los números de las columnas JSON como Decimal; se envían como número (no como texto),
    igual que antes, para que la interfaz no cambie."""

    def default(self, o):
        if isinstance(o, decimal.Decimal):
            return int(o) if o == o.to_integral_value() else float(o)
        if isinstance(o, np.generic):
            return o.item()
        return super().default(o)


class Renderizador(JSONRenderer):
    encoder_class = CodificadorJSON
    json_dumps_params = {"ensure_ascii": False}


def iso(t: dt.datetime) -> str:
    """ISO 8601 siempre con zona (UTC), para que el navegador no la confunda con hora local."""
    return (t if t.tzinfo else t.replace(tzinfo=dt.UTC)).isoformat()


def hora_local(t: dt.datetime, tz: str) -> str:
    """La hora «HH:MM» en la zona horaria del lugar (por ejemplo, la del observatorio)."""
    t = t if t.tzinfo else t.replace(tzinfo=dt.UTC)
    return t.astimezone(ZoneInfo(tz)).strftime("%H:%M")
