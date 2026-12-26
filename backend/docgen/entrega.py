"""make entrega: arma Entrega_SothiX/ (fuera de git) con todo lo que se entrega junto al PDF: diagramas, casos de uso e
historias, capturas de las pantallas, la base de datos (diagrama, diccionario y respaldo SQL de las 9 tablas), los
modelos con sus métricas y el código fuente. Nunca incluye secretos: ni .env, ni la tabla auth_user (huellas de
contraseñas), ni la guía personal."""
from __future__ import annotations

import csv
import json
import shutil
import subprocess
import zipfile
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import yaml
from django.core.management import call_command
from django.db import connection

from docgen.esquema import esquema_db  # también prepara Django

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"
DEST = RAIZ / "Entrega_SothiX"
EXCLUIR_ZIP = (".env", "deploy/servidor.env", "Entrega_SothiX/", "guia_personal/", "docs/generado/documento.html",
               "CLAUDE.md", ".claude/")
DIAGRAMAS = ("casos_uso", "componentes", "despliegue", "clases", "actividad", "estados", "secuencia_analizar",
             "secuencia_reconocer", "secuencia_entrenar", "er", "er_catalogo", "er_analisis", "er_aprendizaje")


def copiar(origen: Path, destino: Path) -> None:
    destino.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(origen, destino)


def _sql(v) -> str:
    if hasattr(v, "read"):   # CLOB o BLOB de Oracle
        v = v.read()
    if v is None:
        return "NULL"
    if isinstance(v, bool):
        return "1" if v else "0"
    if isinstance(v, (int, float, Decimal)):
        return str(v)
    if isinstance(v, datetime):
        return f"TIMESTAMP '{v.replace(tzinfo=None).isoformat(sep=' ')[:26]}'"
    if isinstance(v, date):
        return f"DATE '{v.isoformat()}'"
    if isinstance(v, (bytes, memoryview)):
        return "NULL"   # los parámetros de los modelos (BLOB) van aparte, en 5_Modelos_y_resultados/modelos.zip
    if isinstance(v, (dict, list)):
        v = json.dumps(v, ensure_ascii=False, default=str)
    return "'" + str(v).replace("'", "''") + "'"


def respaldo_sql(salida: Path) -> int:
    """El DDL real de Oracle (DBMS_METADATA) y los datos como INSERT, de las 9 tablas del sistema, en orden de
    dependencias. Para restaurar la base completa (con los modelos) se usa el respaldo de Data Pump (make respaldo)."""
    esq = esquema_db()
    orden: list[str] = []

    def visita(t: str) -> None:
        if t in orden or t not in esq:
            return
        for col in esq[t]["columnas"]:
            if col["fk"] and col["fk"][0] != t:
                visita(col["fk"][0])
        orden.append(t)
    for t in esq:
        visita(t)
    n = 0
    with connection.cursor() as c, salida.open("w", encoding="utf-8") as f:
        f.write("-- Respaldo lógico de las 9 tablas de SothiX (Oracle), generado por backend/docgen/entrega.py.\n"
                "-- No incluye auth_user ni las tablas internas de Django. La columna modelo.parametros (BLOB) va\n"
                "-- vacía: los modelos están en 5_Modelos_y_resultados/modelos.zip (python manage.py importar_modelos).\n\n")
        c.execute("begin dbms_metadata.set_transform_param(dbms_metadata.session_transform, 'SQLTERMINATOR', true); "
                  "dbms_metadata.set_transform_param(dbms_metadata.session_transform, 'STORAGE', false); end; ")  # el espacio final: Django quita un «;» final
        for t in orden:
            c.execute("select dbms_metadata.get_ddl('TABLE', %s) from dual", [t.upper()])
            ddl = c.fetchone()[0]
            f.write(str(ddl.read() if hasattr(ddl, "read") else ddl).strip() + "\n\n")
        for t in orden:
            cols = [col["nombre"] for col in esq[t]["columnas"]]
            c.execute(f'select {", ".join(cols)} from "{t.upper()}" order by 1')  # noqa: S608 (tablas de esquema_db)
            for fila in c.fetchall():
                f.write(f"INSERT INTO {t} ({', '.join(cols)}) VALUES ({', '.join(_sql(v) for v in fila)});\n")
                n += 1
        f.write("COMMIT;\n")
    return n


def diccionario_csv(salida: Path) -> None:
    desc = yaml.safe_load((RAIZ / "docs/fuentes/descripciones_columnas.yaml").read_text(encoding="utf-8"))
    with salida.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["tabla", "columna", "tipo", "acepta_nulo", "llave", "descripcion"])
        for t, v in esquema_db().items():
            for c in v["columnas"]:
                llave = ("PK " if c["pk"] else "") + (f"FK->{c['fk'][0]}.{c['fk'][1]}" if c["fk"] else "")
                w.writerow([t, c["nombre"], c["tipo"], "sí" if c["nulo"] else "no", llave.strip(),
                            desc.get(t, {}).get(c["nombre"], "")])


def casos_y_historias(salida: Path) -> None:
    req = yaml.safe_load((RAIZ / "docs/fuentes/requisitos.yaml").read_text(encoding="utf-8"))
    cu = yaml.safe_load((RAIZ / "docs/fuentes/casos_uso.yaml").read_text(encoding="utf-8"))
    lineas = ["# Historias de usuario y casos de uso de SothiX\n"]
    for r in req:
        if not r.get("historia"):
            continue
        h = r["historia"]
        lineas.append(f"## {h['id']} · {h['texto']}\n- Requisito: {r['id']} ({r['prioridad']}), objetivo {r['objetivo']}"
                      f"\n- Caso de uso: {r['caso_uso']}\n- Criterios de aceptación: " + "; ".join(h["criterios"]) + "\n")
    for c in cu:
        lineas.append(f"## {c['id']} · {c['nombre']}\n- Actor: {c['actor']}\n- Antes: {c['pre']}\n- Flujo: "
                      + " → ".join(c["flujo"]) + f"\n- Si algo falla: {c['alterno']}\n- Después: {c['post']}\n")
    salida.write_text("\n".join(lineas), encoding="utf-8")


def zip_codigo(salida: Path) -> None:
    lista = subprocess.run(["git", "-C", str(RAIZ), "ls-files"], capture_output=True, text=True).stdout.splitlines()
    with zipfile.ZipFile(salida, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in lista:
            if any(rel == e or rel.startswith(e) for e in EXCLUIR_ZIP):
                continue
            p = RAIZ / rel
            if p.is_file():
                z.write(p, f"sothix/{rel}")


def armar() -> None:
    pdf = DEST / "Documentacion_SothiX.pdf"  # make docs lo escribe aquí; se conserva y se rehace lo demás
    if not pdf.exists():
        raise SystemExit("Primero genera el PDF: make docs")
    for x in DEST.iterdir():
        if x != pdf:
            shutil.rmtree(x) if x.is_dir() else x.unlink()
    d = GEN / "diagramas"
    for n in DIAGRAMAS:
        carpeta = "4_Base_de_datos" if n.startswith("er") else \
            "2_Casos_de_uso_e_historias" if n == "casos_uso" else "1_Diagramas_UML"
        for ext in ("png", "svg", "puml"):
            if (d / f"{n}.{ext}").exists():
                copiar(d / f"{n}.{ext}", DEST / carpeta / f"{n}.{ext}")
    casos_y_historias(DEST / "2_Casos_de_uso_e_historias" / "historias_y_casos_de_uso.md")
    for p in sorted((GEN / "capturas").glob("*.png")):
        copiar(p, DEST / "3_Pantallas" / p.name)
    for p in sorted((GEN / "pasos").glob("*")):
        copiar(p, DEST / "3_Pantallas" / "los_5_pasos" / p.name)
    diccionario_csv(DEST / "4_Base_de_datos" / "diccionario_de_datos.csv")
    n = respaldo_sql(DEST / "4_Base_de_datos" / "respaldo_sothix.sql")
    destino_modelos = DEST / "5_Modelos_y_resultados"
    destino_modelos.mkdir(parents=True, exist_ok=True)
    call_command("exportar_modelos", str(destino_modelos / "modelos.zip"))
    for nombre in ("segmentacion.json", "reconocimiento.json", "servidor.json", "resultados_pruebas.json"):
        if (GEN / nombre).exists():
            copiar(GEN / nombre, destino_modelos / nombre)
    for p in sorted((GEN / "graficas").glob("*.svg")):
        copiar(p, destino_modelos / "graficas" / p.name)
    zip_codigo(DEST / "6_Codigo_fuente.zip")
    print("Entrega lista:", DEST, "· filas en el respaldo SQL:", n)
