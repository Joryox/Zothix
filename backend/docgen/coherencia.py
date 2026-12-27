"""make coherencia: comprueba que el documento diga la verdad sobre el sistema. Compara la base real de Oracle, los
modelos de Django, la API, los diagramas, las fuentes del documento (docs/fuentes) y el HTML generado. Sale con 1 si
algo no coincide, para que no se entregue un documento desactualizado."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

from docgen.esquema import diferencias, esquema_db  # también prepara Django

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"
CONTENIDO = Path(__file__).parent / "contenido"
FUENTES = RAIZ / "docs" / "fuentes"
PAGINAS_PDF = (40, 70)
# Frases que el profesor señaló como confusas, y «web» o «sitio» como sustantivo («la web», «un sitio»).
PROHIBIDAS = [r"\btu cielo\b", r"\bel cielo de una persona\b", r"\bcielo de cada persona\b",
              r"\b(?:la|una|en la|de la) web\b", r"\b(?:el|un|del|este) sitio\b"]


def _norma(ruta: str) -> str:
    """/analisis/{aid} y /analisis/{id} quedan iguales: los parámetros se comparan sin su nombre."""
    return re.sub(r"\{[^}]*\}", "{}", ruta)


def _rutas_api() -> set[tuple[str, str]]:
    from sothix.api import app
    return {(m.upper(), _norma(r)) for r, ops in app.openapi()["paths"].items() for m in ops}


def revisar_secuencias() -> list[str]:
    """Cada «GET /…» o «POST /…» escrito en un diagrama de secuencia debe existir en la API (bajo /api/v1)."""
    from docgen.diagramas import SECUENCIAS
    reales = _rutas_api()
    fallas = []
    for nombre, texto in SECUENCIAS.items():
        for met, ruta in re.findall(r"\b(GET|POST|PUT|PATCH|DELETE) (/[^\s()\\\"]+)", texto):
            if (met, _norma("/api/v1" + ruta)) not in reales:
                fallas.append(f"Diagrama {nombre}: la ruta «{met} {ruta}» no existe en la API")
    return fallas


# Archivos que el documento cita a propósito aunque no estén en git: se generan o los crea cada quien desde su ejemplo.
NO_EN_GIT = {"docs/generado/servidor.json": "docs/generado", "deploy/servidor.env": "deploy/servidor.env.example"}


def _existe(ruta: Path) -> bool:
    relativa = ruta.relative_to(RAIZ).as_posix() if ruta.is_relative_to(RAIZ) else ""
    if relativa in NO_EN_GIT:
        return (RAIZ / NO_EN_GIT[relativa]).exists()
    return any(ruta.parent.glob(ruta.name)) if "*" in ruta.name else ruta.exists()


def revisar_archivos_citados(textos: dict[str, str]) -> list[str]:
    """Cada archivo o carpeta que cita el documento (backend/…, frontend/…, tests/…, deploy/…) debe existir."""
    fallas = []
    raices = r"(?:backend|frontend|tests|scripts|deploy|fotos_entrenamiento|docs)/"
    for nombre, txt in textos.items():
        for r in sorted(set(re.findall(rf"(?<![\w/.]){raices}[\w./*-]*[\w/*]", txt))):
            if not _existe(RAIZ / r):
                fallas.append(f"{nombre}: cita {r}, que no existe")
    return fallas


def revisar_objetivos(req: list[dict]) -> list[str]:
    """Un objetivo general y exactamente cuatro específicos (E1–E4); cada requisito apunta a uno de ellos y cada
    objetivo tiene al menos un requisito."""
    obj = yaml.safe_load((FUENTES / "objetivos.yaml").read_text(encoding="utf-8"))
    fallas = [] if obj.get("general") else ["Falta el objetivo general"]
    ids = [o["id"] for o in obj.get("especificos", [])]
    if ids != ["E1", "E2", "E3", "E4"]:
        fallas.append(f"Los objetivos específicos deben ser E1–E4 y son {ids}")
    for o in obj.get("especificos", []):
        if not (o.get("metas") and o.get("donde")):
            fallas.append(f"{o['id']}: le faltan las metas o dónde se comprueban")
    for r in req:
        if r.get("objetivo") not in ids:
            fallas.append(f"{r['id']}: apunta al objetivo {r.get('objetivo')}, que no existe")
    sin_req = set(ids) - {r.get("objetivo") for r in req}
    fallas += [f"El objetivo {o} no tiene ningún requisito" for o in sorted(sin_req)]
    return fallas


def revisar_requisitos(req: list[dict]) -> list[str]:
    fallas = []
    casos = {c["id"] for c in yaml.safe_load((FUENTES / "casos_uso.yaml").read_text(encoding="utf-8"))}
    if pendientes := [f"{r['id']} ({r['falta']})" for r in req if r.get("falta")]:
        fallas.append("Requisitos sin terminar: " + ", ".join(pendientes))
    for r in req:
        if r["caso_uso"] not in casos:
            fallas.append(f"{r['id']}: caso de uso inexistente {r['caso_uso']}")
        if r.get("falta"):
            continue
        arch, _, nombre = r["prueba"].partition("::")
        if not (RAIZ / r["componente"]).exists():
            fallas.append(f"{r['id']}: componente inexistente {r['componente']}")
        if not (RAIZ / arch).exists() or f"{nombre}(" not in (RAIZ / arch).read_text(encoding="utf-8") \
                and f"{nombre}\"" not in (RAIZ / arch).read_text(encoding="utf-8"):
            fallas.append(f"{r['id']}: prueba inexistente {r['prueba']}")
    sin_requisito = casos - {r["caso_uso"] for r in req}
    fallas += [f"El caso de uso {c} no tiene requisitos" for c in sorted(sin_requisito)]
    return fallas


def revisar_er(esq: dict) -> list[str]:
    """El diagrama entidad-relación (er.json se escribe al dibujarlo) debe tener las mismas tablas, columnas y llaves
    foráneas que Oracle."""
    ruta = GEN / "er.json"
    if not ruta.exists():
        return ["Falta docs/generado/er.json: ejecuta make docs"]
    er = json.loads(ruta.read_text(encoding="utf-8"))

    def firma(e):
        return {t: [(c["nombre"], tuple(c["fk"]) if c["fk"] else None) for c in v["columnas"]] for t, v in e.items()}
    return [] if firma(er) == firma(esq) else ["El diagrama entidad-relación no coincide con Oracle: ejecuta make docs"]


def revisar() -> list[str]:
    fallas: list[str] = []
    esq = esquema_db()
    fallas += [f"Modelos de Django y Oracle difieren: {d}" for d in diferencias(esq)]
    fallas += revisar_er(esq)
    desc = yaml.safe_load((FUENTES / "descripciones_columnas.yaml").read_text(encoding="utf-8"))
    for t, v in esq.items():
        if "_" not in desc.get(t, {}):
            fallas.append(f"Diccionario sin descripción de la tabla {t}")
        for c in v["columnas"]:
            if c["nombre"] not in desc.get(t, {}):
                fallas.append(f"Diccionario sin descripción: {t}.{c['nombre']}")
        sobran = set(desc.get(t, {})) - {c["nombre"] for c in v["columnas"]} - {"_"}
        fallas += [f"El diccionario describe {t}.{c}, que no existe en Oracle" for c in sorted(sobran)]
    req = yaml.safe_load((FUENTES / "requisitos.yaml").read_text(encoding="utf-8"))
    fallas += revisar_requisitos(req)
    fallas += revisar_objetivos(req)
    fallas += revisar_secuencias()

    html = (GEN / "documento.html").read_text(encoding="utf-8") if (GEN / "documento.html").exists() else ""
    if not html:
        fallas.append("Falta docs/generado/documento.html: ejecuta make docs")
    from sothix.api import app
    for ruta in app.openapi()["paths"]:
        if ruta not in html:
            fallas.append(f"Ruta de la API ausente en el documento: {ruta}")
    for t in esq:
        if f"Tabla {t} ·" not in html:
            fallas.append(f"Tabla de la base ausente en el diccionario del documento: {t}")
    textos = {p.name: p.read_text(encoding="utf-8") for p in sorted(CONTENIDO.glob("[0-9][0-9]_*.md"))}
    textos["docs/despliegue.md"] = (RAIZ / "docs" / "despliegue.md").read_text(encoding="utf-8")
    fallas += revisar_archivos_citados(textos)
    visible = re.sub(r"<[^>]+>", " ", re.sub(r'src="data:[^"]+"', "", html))
    for patron in PROHIBIDAS:
        for donde, txt in [("documento", visible), *textos.items()]:
            if m := re.search(patron, txt, re.I):
                fallas.append(f"{donde}: frase prohibida «{m.group(0)}»")
    for viejo in ("supernova", "ZTF", "Rubin", "ALeRCE", "SQLAlchemy", "Alembic"):
        if re.search(rf"\b{viejo}", visible, re.I):
            fallas.append(f"El documento todavía menciona «{viejo}» (de la versión 5)")
    if "Pendiente" in visible:
        fallas.append("Hay objetivos «Pendiente» de medir (make entrenar, make evaluar o python -m docgen.servidor)")
    from docgen.capturas import PAGINAS
    for p in PAGINAS:
        for modo in ("oscuro", "claro", "movil"):
            if not (GEN / "capturas" / f"{p}_{modo}.png").exists():
                fallas.append(f"Falta la captura {p}_{modo}: ejecuta python -m docgen --capturas")
    for n in range(1, 6):
        if not (GEN / "pasos" / f"paso{n}.jpg").exists():
            fallas.append(f"Falta la imagen del paso {n}: ejecuta python -m docgen.pasos")
    ultimo = (GEN / "ultimo_pdf.txt").read_text() if (GEN / "ultimo_pdf.txt").exists() else ""
    if paginas := re.findall(r"'paginas': (\d+)", ultimo):
        if not PAGINAS_PDF[0] <= int(paginas[-1]) <= PAGINAS_PDF[1]:
            fallas.append(f"El PDF tiene {paginas[-1]} páginas (debe tener de {PAGINAS_PDF[0]} a {PAGINAS_PDF[1]})")
    return fallas


if __name__ == "__main__":
    f = revisar()
    print("Coherencia: OK" if not f else "Coherencia: FALLAS\n- " + "\n- ".join(f))
    sys.exit(1 if f else 0)
