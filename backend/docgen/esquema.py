"""El esquema real de Oracle de las 12 tablas de SothiX (columnas, tipos, llaves, índices y restricciones), leído del
diccionario de datos de Oracle (user_tab_columns, user_constraints...). De aquí salen el diagrama entidad-relación y
el diccionario de datos del documento, y coherencia.py lo compara con los modelos de Django."""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "sothix_web.settings")
import django  # noqa: E402

django.setup()

from django.apps import apps  # noqa: E402
from django.db import connection  # noqa: E402

# Las tablas propias en el orden en que se presentan (catálogo, análisis, aprendizaje). auth_user es de Django.
GRUPOS = {
    "Catálogo": ["constelacion", "estrella", "linea_constelacion", "ficha"],
    "Análisis": ["analisis", "estrella_reconocida", "constelacion_reconocida", "cuerpo_reconocido", "recomendacion"],
    "Aprendizaje": ["foto_entrenamiento", "bloque_etiquetado", "modelo"],
}
TABLAS = [t for ts in GRUPOS.values() for t in ts]


def _tipo(data_type: str, largo, precision, escala, char_len) -> str:
    if data_type in ("NVARCHAR2", "VARCHAR2", "CHAR", "NCHAR"):
        return f"{data_type}({char_len})"
    if data_type == "NUMBER":
        if precision is None:
            return "NUMBER"
        return f"NUMBER({precision})" if not escala else f"NUMBER({precision},{escala})"
    if data_type == "FLOAT":
        return f"FLOAT({precision})"
    return data_type


def esquema_db() -> dict:
    """{tabla: {"columnas": [...], "indices": [...], "checks": [...], "filas": n}} de las 12 tablas, desde Oracle."""
    out: dict = {}
    with connection.cursor() as c:
        for t in TABLAS:
            T = t.upper()
            c.execute("select column_name, data_type, data_length, data_precision, data_scale, char_length, nullable "
                      "from user_tab_columns where table_name = %s order by column_id", [T])
            columnas = [dict(nombre=n.lower(), tipo=_tipo(dt, dl, p, s, cl), nulo=nl == "Y", pk=False, fk=None, unico=False)
                        for n, dt, dl, p, s, cl, nl in c.fetchall()]
            por_nombre = {x["nombre"]: x for x in columnas}
            c.execute("select k.constraint_name, k.constraint_type, cc.column_name, r.table_name, rc.column_name, "
                      "k.search_condition_vc from user_constraints k "
                      "left join user_cons_columns cc on cc.constraint_name = k.constraint_name "
                      "left join user_constraints r on r.constraint_name = k.r_constraint_name "
                      "left join user_cons_columns rc on rc.constraint_name = r.constraint_name "
                      "where k.table_name = %s order by k.constraint_name, cc.position", [T])
            checks, unicas = [], {}
            for nombre, tipo, col, rtabla, rcol, cond in c.fetchall():
                col = col.lower() if col else None
                if tipo == "P":
                    por_nombre[col]["pk"] = True
                elif tipo == "R":
                    por_nombre[col]["fk"] = (rtabla.lower(), rcol.lower())
                elif tipo == "U":
                    unicas.setdefault(nombre, []).append(col)
                elif tipo == "C" and cond and "IS NOT NULL" not in cond.upper():
                    checks.append(dict(nombre=nombre.lower(), sql=cond))
            for cols in unicas.values():
                if len(cols) == 1:
                    por_nombre[cols[0]]["unico"] = True
            c.execute("select i.index_name, i.uniqueness, ic.column_name from user_indexes i "
                      "join user_ind_columns ic on ic.index_name = i.index_name "
                      "where i.table_name = %s order by i.index_name, ic.column_position", [T])
            indices: dict = {}
            for nombre, unico, col in c.fetchall():
                indices.setdefault(nombre, dict(nombre=nombre.lower(), unico=unico == "UNIQUE", columnas=[]))
                indices[nombre]["columnas"].append(col.lower())
            c.execute(f'select count(*) from "{T}"')  # noqa: S608 (nombre de tabla de la lista fija TABLAS)
            out[t] = dict(columnas=columnas, indices=list(indices.values()), checks=checks,
                          unicas=[cols for cols in unicas.values() if len(cols) > 1], filas=c.fetchone()[0])
    return out


def diferencias(esq: dict | None = None) -> list[str]:
    """Lo que no coincide entre los modelos de Django (sothix_web/models.py) y las tablas reales de Oracle."""
    esq = esq or esquema_db()
    fallas = []
    modelos = {m._meta.db_table: m for m in apps.get_app_config("sothix_web").get_models()}
    if set(modelos) != set(TABLAS):
        fallas.append(f"Las tablas de los modelos {sorted(modelos)} no son las del documento {sorted(TABLAS)}")
    for t, m in modelos.items():
        if t not in esq or not esq[t]["columnas"]:
            fallas.append(f"La tabla {t} no existe en Oracle (¿falta migrate?)")
            continue
        reales = {c["nombre"]: c for c in esq[t]["columnas"]}
        for f in m._meta.concrete_fields:
            # Oracle guarda el texto vacío como NULL; por eso Django crea las columnas de texto como opcionales.
            nulo = f.null or (f.empty_strings_allowed and connection.features.interprets_empty_strings_as_nulls)
            if f.column not in reales:
                fallas.append(f"{t}.{f.column} está en el modelo y no en Oracle")
            elif nulo != reales[f.column]["nulo"] and not f.primary_key:
                fallas.append(f"{t}.{f.column}: el modelo dice nulo={nulo} y Oracle nulo={reales[f.column]['nulo']}")
        sobran = set(reales) - {f.column for f in m._meta.concrete_fields}
        fallas += [f"{t}.{c} está en Oracle y no en el modelo" for c in sorted(sobran)]
    return fallas


if __name__ == "__main__":
    e = esquema_db()
    for t, v in e.items():
        print(t, v["filas"], "filas |", ", ".join(f"{c['nombre']} {c['tipo']}{' PK' if c['pk'] else ''}"
                                                  f"{' FK→' + c['fk'][0] if c['fk'] else ''}{' UQ' if c['unico'] else ''}"
                                                  for c in v["columnas"]))
        for i in v["indices"]:
            print("   índice", i)
        for k in v["checks"]:
            print("   check", k)
        for u in v["unicas"]:
            print("   única", u)
    print("diferencias:", diferencias(e))
