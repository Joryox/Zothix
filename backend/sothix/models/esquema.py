"""Lee el esquema REAL de Oracle (columnas, llaves, índices, restricciones). Fuente única del diagrama
entidad-relación, del diccionario de datos y de la prueba que compara ambos con los modelos."""
from __future__ import annotations

from sqlalchemy import inspect

from sothix.core.db import engine
from sothix.models.tablas import Base

# Tablas internas de Django (sesiones, usuarios del admin, migraciones): no son del modelo de datos de SothiX.
INTERNAS_DJANGO = ("auth_", "django_")
# Tablas de la capa web que crea y versiona Django (no SQLAlchemy): salen en el diagrama, no en la comparación.
PROPIAS_DJANGO = ("lab_",)


def esquema_db() -> dict:
    ins = inspect(engine())
    out: dict = {}
    for t in sorted(ins.get_table_names()):
        if t == "alembic_version" or t.startswith(INTERNAS_DJANGO):
            continue
        pk = set(ins.get_pk_constraint(t).get("constrained_columns", []))
        fks = {c: (f["referred_table"], f["referred_columns"][0])
               for f in ins.get_foreign_keys(t) for c in f["constrained_columns"]}
        uniq = {c for u in ins.get_unique_constraints(t) for c in u["column_names"]}
        for ix in ins.get_indexes(t):
            if ix.get("unique"):
                uniq |= set(ix["column_names"]) if len(ix["column_names"]) == 1 else set()
        cols = []
        for c in ins.get_columns(t):
            cols.append(dict(nombre=c["name"], tipo=str(c["type"]), nulo=bool(c["nullable"]),
                             pk=c["name"] in pk, fk=fks.get(c["name"]), unico=c["name"] in uniq))
        out[t] = dict(
            columnas=cols,
            indices=[dict(nombre=i["name"], columnas=i["column_names"], unico=bool(i.get("unique")))
                     for i in ins.get_indexes(t)],
            unicas=[u["column_names"] for u in ins.get_unique_constraints(t)],
            checks=[dict(nombre=c.get("name"), sql=c["sqltext"]) for c in ins.get_check_constraints(t)],
        )
    return out


def esquema_modelos() -> dict:
    """Tablas y columnas declaradas en los modelos de SQLAlchemy (para compararlas con la base)."""
    return {t.name: sorted(c.name for c in t.columns) for t in Base.metadata.sorted_tables}


def diferencias() -> list[str]:
    real = {k: sorted(c["nombre"] for c in v["columnas"]) for k, v in esquema_db().items()
            if not k.startswith(PROPIAS_DJANGO)}
    modelo = esquema_modelos()
    d: list[str] = []
    for t in sorted(set(real) | set(modelo)):
        if t not in real:
            d.append(f"tabla {t}: está en los modelos y no en la base")
        elif t not in modelo:
            d.append(f"tabla {t}: está en la base y no en los modelos")
        elif [c.lower() for c in real[t]] != [c.lower() for c in modelo[t]]:
            d.append(f"tabla {t}: columnas distintas {real[t]} vs {modelo[t]}")
    return d
