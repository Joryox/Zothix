"""Motor y sesiones de SQLAlchemy."""
from collections.abc import Iterator
from contextlib import contextmanager

import oracledb
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from sothix.core.config import get_settings

oracledb.defaults.fetch_lobs = False  # BLOB -> bytes, CLOB -> str
_engine = None
_Session = None


def engine():
    global _engine, _Session
    if _engine is None:
        _engine = create_engine(get_settings().database_url, pool_pre_ping=True)
        _Session = sessionmaker(_engine, expire_on_commit=False)
    return _engine


def nueva_sesion() -> Session:
    """Sesión suelta: quien la abre la confirma y la cierra (la capa web lo hace en su middleware)."""
    engine()
    return _Session()  # type: ignore[misc]


@contextmanager
def session() -> Iterator[Session]:
    engine()
    s = _Session()  # type: ignore[misc]
    try:
        yield s
        s.commit()
    except Exception:
        s.rollback()
        raise
    finally:
        s.close()


def get_session() -> Iterator[Session]:
    with session() as s:
        yield s
