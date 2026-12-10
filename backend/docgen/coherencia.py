"""Comprobación automática de coherencia entre la base real, el código, los diagramas y la documentación."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

from docgen.diagramas import SECUENCIAS
from sothix.api import app
from sothix.core.db import session
from sothix.models.esquema import diferencias, esquema_db
from sothix.services import vocabulario as V

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"
PAGINAS = ("inicio", "tucielo", "panel", "detalle", "como-funciona", "explorador", "preguntale", "vivo")


def _norma(ruta: str) -> str:
    """/api/v1/candidatos/{cid} y /candidatos/{id} quedan iguales: los parámetros se comparan sin su nombre."""
    return re.sub(r"\{[^}]*\}", "{}", ruta)


def rutas_de_secuencias() -> list[tuple[str, str, str]]:
    """(diagrama, método, ruta) de cada «GET /…» o «POST /…» escrito en las etiquetas de los diagramas de secuencia."""
    out = []
    for nombre, (_t, _p, mensajes) in SECUENCIAS.items():
        for _a, _b, txt in mensajes:
            for met, ruta in re.findall(r"\b(GET|POST|PUT|PATCH|DELETE) (/[^\s()]+)", txt):
                out.append((nombre, met, ruta))
    return out


def revisar_secuencias() -> list[str]:
    """Cada ruta de un diagrama de secuencia debe existir en la API real (OpenAPI de sothix.api, bajo /api/v1)."""
    reales = {(m.upper(), _norma(r)) for r, ops in app.openapi()["paths"].items() for m in ops}
    return [f"Diagrama {d}: la ruta «{m} {r}» no existe en la API (se buscó {m} /api/v1{r})"
            for d, m, r in rutas_de_secuencias() if (m, _norma("/api/v1" + r)) not in reales]


def _existe(ruta: Path) -> bool:
    return any(ruta.parent.glob(ruta.name)) if "*" in ruta.name else ruta.exists()


def revisar_archivos_citados() -> list[str]:
    """Cada archivo o carpeta que el texto del documento cita (backend/…, frontend/…, tests/…, services/…) debe existir."""
    fallas = []
    raices = r"(?:backend|frontend|tests|scripts|infra|modelos|docs)/"
    capas = r"(?:services|routers|core|models|schemas|utils|setup)/"
    for md in sorted((Path(__file__).parent / "contenido").glob("[0-9][0-9]_*.md")):
        txt = md.read_text()
        for r in set(re.findall(rf"(?<![\w/.]){raices}[\w./*-]*[\w/*]", txt)):
            if not _existe(RAIZ / r):
                fallas.append(f"{md.name}: cita {r}, que no existe")
        for r in set(re.findall(rf"(?<![\w/.]){capas}[\w./*-]*[\w/*]", txt)):
            if not _existe(RAIZ / "backend" / "sothix" / r):
                fallas.append(f"{md.name}: cita {r} (en backend/sothix/), que no existe")
    return fallas


def revisar_objetivos() -> list[str]:
    """Un objetivo general y de 5 a 7 específicos, cada uno con «Dónde se ve» y al menos un archivo."""
    txt = (Path(__file__).parent / "contenido" / "02_objetivos.md").read_text()
    especificos = re.findall(r"^\d+\. \*\*.*$", txt, re.M)
    fallas = [] if "## Objetivo general" in txt else ["Falta el objetivo general"]
    if not 5 <= len(especificos) <= 7:
        fallas.append(f"Hay {len(especificos)} objetivos específicos (deben ser de 5 a 7)")
    fallas += [f"Objetivo sin «Dónde se ve» o sin archivo: {o[:60]}…" for o in especificos
               if "*Dónde se ve:*" not in o or not re.search(r"`(?:backend|frontend|scripts)/", o)]
    return fallas


def revisar() -> list[str]:
    fallas: list[str] = []
    esq = esquema_db()
    fallas += [f"Modelos y base difieren: {d}" for d in diferencias()]
    er = json.loads((GEN / "er.json").read_text()) if (GEN / "er.json").exists() else {}
    if {t: [c["nombre"] for c in v["columnas"]] for t, v in er.items()} != {t: [c["nombre"] for c in v["columnas"]] for t, v in esq.items()}:
        fallas.append("El diagrama entidad-relación no coincide con la base: ejecuta make docs")
    desc = yaml.safe_load((RAIZ / "docs/fuentes/descripciones_columnas.yaml").read_text())
    for t, v in esq.items():
        for c in v["columnas"]:
            if c["nombre"] not in desc.get(t, {}):
                fallas.append(f"Diccionario sin descripción: {t}.{c['nombre']}")
    for r in yaml.safe_load((RAIZ / "docs/fuentes/requisitos.yaml").read_text()):
        arch, _, nombre = r["prueba"].partition("::")
        if not (RAIZ / r["componente"]).exists():
            fallas.append(f"{r['id']}: componente inexistente {r['componente']}")
        if not (RAIZ / arch).exists() or nombre not in (RAIZ / arch).read_text():
            fallas.append(f"{r['id']}: prueba inexistente {r['prueba']}")
    with session() as s:
        from sqlalchemy import text
        for (n,) in s.execute(text("select distinct name from class_label")):
            if n not in V.vocab()["clases"]:
                fallas.append(f"Clase sin traducir: {n}")
    html = (GEN / "documento.html").read_text() if (GEN / "documento.html").exists() else ""
    for ruta in app.openapi()["paths"]:
        if ruta not in html:
            fallas.append(f"Ruta de la API ausente en el documento: {ruta}")
    for t in esq:
        if f"Tabla {t}:" not in html:
            fallas.append(f"Tabla de la base ausente en el diccionario del documento: {t}")
    fallas += revisar_secuencias()
    fallas += revisar_archivos_citados()
    fallas += revisar_objetivos()
    fuentes_md = "\n".join(p.read_text() for p in (Path(__file__).parent / "contenido").glob("[0-9][0-9]_*.md"))
    for palabra in ("# Anexo Referencias", "# Gestión del proyecto", "# Anexo Temarios", "cita(", "FastAPI"):
        if palabra in fuentes_md or palabra in html:
            fallas.append(f"El documento todavía contiene «{palabra}»")
    for p in PAGINAS:
        for m in ("oscuro", "claro", "movil"):
            if not (GEN / "capturas" / f"{p}_{m}.png").exists():
                fallas.append(f"Falta la captura {p}_{m}")
    paginas = re.findall(r"'paginas': (\d+)", (GEN / "ultimo_pdf.txt").read_text()) if (GEN / "ultimo_pdf.txt").exists() else []
    if paginas and not 50 <= int(paginas[-1]) <= 80:
        fallas.append(f"El PDF tiene {paginas[-1]} páginas (debe tener entre 50 y 80)")
    return fallas


if __name__ == "__main__":
    f = revisar()
    print("Coherencia: OK" if not f else "Coherencia: FALLAS\n- " + "\n- ".join(f))
    sys.exit(1 if f else 0)
