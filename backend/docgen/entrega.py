"""Arma Entrega_SothiX/ (fuera de git): PDF, diagramas, casos de uso, wireframes, base y modelos y código."""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import zipfile
from decimal import Decimal
from pathlib import Path

import yaml
from sqlalchemy import text

from sothix.core.db import engine
from sothix.models.esquema import esquema_db

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"
DEST = RAIZ / "Entrega_SothiX"
EXCLUIR_ZIP = ("CLAUDE.md", ".env", "Entrega_SothiX/", "guia_personal/", "docs/generado/documento.html")


def copiar(origen: Path, destino: Path):
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origen, destino)


def respaldo_sql(salida: Path) -> int:
    """DDL real (DBMS_METADATA) y datos como INSERT; los recortes (BLOB) se omiten por tamaño."""
    cnt = 0
    esq = esquema_db()
    with engine().connect() as c, salida.open("w", encoding="utf-8") as f:
        f.write("-- Respaldo lógico del esquema SOTHIX (Oracle). Los recortes (tabla STAMP) no se incluyen:\n"
                "-- se regeneran con make ingest. Orden de carga: tablas sin dependencias primero.\n\n")
        c.exec_driver_sql("begin dbms_metadata.set_transform_param(dbms_metadata.session_transform,'SQLTERMINATOR',true); "
                          "dbms_metadata.set_transform_param(dbms_metadata.session_transform,'STORAGE',false); end;")
        for (t,) in c.exec_driver_sql("select table_name from user_tables where table_name <> 'ALEMBIC_VERSION' order by 1").fetchall():
            ddl = c.exec_driver_sql(f"select dbms_metadata.get_ddl('TABLE','{t}') from dual").scalar()
            f.write(str(ddl).strip() + "\n\n")
        orden, hechos = [], set()
        def visita(t):
            if t in hechos:
                return
            for col in esq[t]["columnas"]:
                if col["fk"] and col["fk"][0] != t:
                    visita(col["fk"][0])
            hechos.add(t); orden.append(t)
        for t in esq:
            visita(t)
        for t in orden:
            if t == "stamp":
                continue
            cols = [col["nombre"] for col in esq[t]["columnas"]]
            for fila in c.execute(text(f"select {', '.join(cols)} from {t}")).fetchall():
                vals = []
                for v in fila:
                    if v is None:
                        vals.append("NULL")
                    elif isinstance(v, bool):
                        vals.append("TRUE" if v else "FALSE")
                    elif isinstance(v, Decimal):
                        vals.append(str(v))
                    elif isinstance(v, (int, float)):
                        vals.append(repr(v))
                    elif isinstance(v, (dict, list)):
                        vals.append("'" + json.dumps(v, ensure_ascii=False, default=str).replace("'", "''") + "'")
                    elif hasattr(v, "isoformat"):
                        vals.append(f"TIMESTAMP '{v.isoformat(sep=' ')[:26]}'" if not hasattr(v, "hour") or True else "")
                    else:
                        vals.append("'" + str(v).replace("'", "''") + "'")
                f.write(f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join(vals)});\n")
                cnt += 1
        f.write("COMMIT;\n")
    return cnt


def diccionario_csv(salida: Path):
    desc = yaml.safe_load((RAIZ / "docs/fuentes/descripciones_columnas.yaml").read_text())
    with salida.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tabla", "columna", "tipo", "nulo", "llave", "descripcion"])
        for t, v in esquema_db().items():
            for c in v["columnas"]:
                w.writerow([t, c["nombre"], c["tipo"], c["nulo"], ("PK " if c["pk"] else "") + (f"FK->{c['fk'][0]}.{c['fk'][1]}" if c["fk"] else ""),
                            desc.get(t, {}).get(c["nombre"], "")])


def casos_y_historias(salida: Path):
    req = yaml.safe_load((RAIZ / "docs/fuentes/requisitos.yaml").read_text())
    cu = yaml.safe_load((RAIZ / "docs/fuentes/casos_uso.yaml").read_text())
    L = ["# Historias de usuario y casos de uso de SothiX\n"]
    for r in req:
        h = r["historia"]
        L.append(f"## {h['id']} · {h['texto']}\n- Requisito: {r['id']} ({r['prioridad']})\n- Caso de uso: {r['caso_uso']}\n- Criterios de aceptación: " + "; ".join(h["criterios"]) + "\n")
    for c in cu:
        L.append(f"## {c['id']} · {c['nombre']}\n- Actor: {c['actor']}\n- Precondición: {c['pre']}\n- Flujo: " + " → ".join(c["flujo"]) + f"\n- Alterno: {c['alterno']}\n- Postcondición: {c['post']}\n")
    salida.write_text("\n".join(L), encoding="utf-8")


def zip_codigo(salida: Path):
    lista = subprocess.run(["git", "-C", str(RAIZ), "ls-files"], capture_output=True, text=True).stdout.splitlines()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in lista:
            if any(rel == e or rel.startswith(e) for e in EXCLUIR_ZIP):
                continue
            p = RAIZ / rel
            if p.is_file():
                z.write(p, f"sothix/{rel}")


def armar():
    pdf = DEST / "Documentacion_SothiX.pdf"  # make docs lo escribe aquí; se conserva y se rehace lo demás
    if not pdf.exists():
        raise SystemExit("Primero genera el PDF: make docs")
    for x in DEST.iterdir():
        if x != pdf:
            shutil.rmtree(x) if x.is_dir() else x.unlink()
    d = GEN / "diagramas"
    for n in ("c4_contexto", "c4_contenedores", "c4_componentes", "despliegue", "clases", "secuencia_flujo", "secuencia_revision", "secuencia_vivo", "secuencia_pregunta", "secuencia_tu_cielo", "actividad", "estados_candidato", "modelo_conceptual", "mapa_navegacion"):
        for ext in ("png", "svg"):
            copiar(d / f"{n}.{ext}", DEST / "1_Diagramas_UML_y_C4" / f"{n}.{ext}")
    for ext in ("png", "svg"):
        copiar(d / f"casos_uso.{ext}", DEST / "2_Casos_de_uso_e_historias" / f"casos_uso.{ext}")
    casos_y_historias(DEST / "2_Casos_de_uso_e_historias" / "historias_y_casos_de_uso.md")
    for n in ("wireframe_panel", "wireframe_detalle"):
        for ext in ("png", "svg"):
            copiar(d / f"{n}.{ext}", DEST / "3_Wireframes_y_mockups" / f"{n}.{ext}")
    for p in sorted((GEN / "capturas").glob("*.png")) if (GEN / "capturas").exists() else []:
        copiar(p, DEST / "3_Wireframes_y_mockups" / "mockups" / p.name)
    for ext in ("png", "svg"):
        copiar(d / f"er.{ext}", DEST / "4_Base_de_datos" / f"entidad_relacion.{ext}")
    diccionario_csv(DEST / "4_Base_de_datos" / "diccionario_de_datos.csv")
    n = respaldo_sql(DEST / "4_Base_de_datos" / "respaldo_sothix.sql")
    for p in (RAIZ / "modelos" / "resultados").glob("*"):
        copiar(p, DEST / "5_Modelos_y_resultados" / p.name)
    zip_codigo(DEST / "6_Codigo_fuente.zip")
    print("Entrega lista:", DEST, "· filas en el respaldo SQL:", n)
