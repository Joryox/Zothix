"""Registro de eventos reales en Oracle. Seguro entre hilos: cada evento usa su propia sesión corta."""
from __future__ import annotations

import datetime as dt
import logging

from sothix.core.db import session
from sothix.models import SystemEvent

log = logging.getLogger("sothix.core.eventos")


def registrar(tipo: str, mensaje: str, datos: dict | None = None) -> None:
    import json
    from decimal import Decimal
    datos = json.loads(json.dumps(datos or {}, default=lambda o: float(o) if isinstance(o, Decimal) else str(o)))
    try:
        with session() as s:
            s.add(SystemEvent(kind=tipo[:30], message=mensaje[:500], data=datos,
                              created_at=dt.datetime.now(dt.UTC)))
    except Exception:  # la bitácora nunca debe tumbar la ingesta ni la API
        log.exception("no se pudo registrar el evento %s", tipo)
