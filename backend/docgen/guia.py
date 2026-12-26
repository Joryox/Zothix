"""Hojas de apoyo del equipo en PDF, fuera de git y de la entrega (carpeta guia_personal/). Sin contraseñas.

- Comandos_SothiX.pdf sale de docgen/contenido/comandos.md.
- Si existe la carpeta guia_personal/fuentes, cada .md de PERSONALES se convierte también en un PDF. Esas plantillas
  pueden usar las mismas cifras que el documento."""
from __future__ import annotations

import base64
import datetime as dt
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from weasyprint import HTML

from docgen.documento import GEN, RAIZ, _examen_no_reconocidas, contexto, num, pct

SALIDA = RAIZ / "guia_personal"
FUENTES = SALIDA / "fuentes"
PERSONALES = {"guia.md": "Guia_Personal_SothiX.pdf", "examen.md": "Examen_de_practica_SothiX.pdf"}
SECRETO = re.compile(r"PASSWORD|SECRET|TOKEN|KEY|PWD", re.I)


def env_vals() -> dict:
    """Datos de conexión del .env (usuario, host, puerto, servicio) para las guías privadas.
    Nunca las contraseñas ni las claves: se descartan aquí, así ninguna plantilla puede imprimirlas."""
    d = {"ORACLE_HOST": "127.0.0.1", "ORACLE_PORT": "1521", "ORACLE_SERVICE": "FREEPDB1"}
    for ln in (RAIZ / ".env").read_text().splitlines():
        if "=" in ln and not ln.startswith("#"):
            k, v = ln.split("=", 1)
            if not SECRETO.search(k):
                d[k.strip()] = v.strip()
    return d


def img(p: Path, ancho: str, clase: str = "") -> str:
    if not p.exists():
        return ""
    mime = "image/jpeg" if p.suffix == ".jpg" else "image/png"
    return (f'<img class="{clase}" src="data:{mime};base64,{base64.b64encode(p.read_bytes()).decode()}" '
            f'style="width:{ancho};border:1px solid #ccc"/>')


def donde(archivo: str, patron: str) -> str:
    """«archivo:línea» de la primera coincidencia: así la guía siempre apunta a la línea real del código.
    Si el archivo no existe o el patrón no aparece, falla: la guía nunca debe señalar un lugar que no existe."""
    ruta = RAIZ / archivo
    if not ruta.is_file():
        raise ValueError(f"donde(): no existe el archivo {archivo!r} (¿se movió? corrige la guía)")
    for n, ln in enumerate(ruta.read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        if re.search(patron, ln):
            return f"{archivo}:{n}"
    raise ValueError(f"donde(): el patrón {patron!r} no aparece en {archivo} (corrige la guía)")


CSS = """@page{size:letter;margin:2cm;@bottom-center{content:counter(page);font:10pt sans-serif}}
    body{font:11pt/1.45 'DejaVu Sans',sans-serif;color:#111}h1{font-size:20pt;color:#0a5c9e;margin-top:0}h2{font-size:14pt;color:#0a5c9e;border-bottom:1pt solid #ccc;padding-bottom:2pt;margin-top:1.2em;break-after:avoid}
    h3{font-size:11.5pt;margin:.9em 0 .2em;break-after:avoid}code,pre{font:9.5pt 'DejaVu Sans Mono',monospace}pre{background:#f3f4f6;padding:6pt;border:.5pt solid #bbb;white-space:pre-wrap;break-inside:avoid}
    table{border-collapse:collapse;width:100%;font-size:10pt;margin:.5em 0}th,td{border:.6pt solid #666;padding:3pt 5pt;text-align:left;vertical-align:top}th{background:#e8edf3}
    .secreto{background:#fff6d6;border:.8pt solid #a16207;padding:6pt;font-size:10pt}tr{break-inside:avoid}img{max-width:100%}
    blockquote{margin:.6em 0;padding:.3em .8em;border-left:3pt solid #0a5c9e;background:#eef5fc}
    .q{margin:.9em 0 1.1em;break-inside:avoid}.q p{margin:.25em 0}.q p:first-child{font-size:11.5pt}
    .junto{float:right;margin:0 0 .5em 1em}h2,h3{clear:both}
    .bien td:first-child{width:46%}ul.casillas{list-style:none;padding-left:.2em}ul.casillas li{margin:.25em 0}sup,sub{font-size:.75em;line-height:0}"""


def _plantillas() -> Environment:
    return Environment(loader=FileSystemLoader([FUENTES, Path(__file__).parent / "contenido"]), autoescape=False,
                       undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)


def _pdf(txt: str, salida: Path, css_extra: str = "") -> int:
    """Markdown ya renderizado → PDF; devuelve el número de páginas."""
    cuerpo = MarkdownIt("commonmark", {"html": True}).enable("table").render(txt)
    cuerpo = re.sub(r"10\^(\d+(?:\.\d+)?)", r"10<sup>\1</sup>", cuerpo)
    doc = HTML(string=f"<html><head><meta charset='utf-8'><style>{CSS}{css_extra}</style></head><body>{cuerpo}</body></html>", base_url=str(RAIZ)).render()
    salida.parent.mkdir(parents=True, exist_ok=True)
    doc.write_pdf(str(salida))
    return len(doc.pages)


def construir(plantilla: str, salida: Path) -> int:
    ctx = contexto()
    txt = _plantillas().get_template(plantilla).render(
        **ctx, e=env_vals(), pct=pct, num=num, donde=donde,
        examen_no_reconocidas=lambda: _examen_no_reconocidas(ctx["rec"]),
        cap=lambda n, a="100%": img(GEN / "capturas" / f"{n}.png", a),
        paso=lambda n, a="6cm": img(GEN / "pasos" / f"paso{n}.jpg", a, "junto"),   # el texto queda a su lado
        logo=img(RAIZ / "docs/insumos/logos/sothix_logo_modo_dia.png", "5cm"))
    return _pdf(txt, salida)


def construir_comandos(salida: Path) -> int:
    """Hoja de comandos (Oracle en Docker, conexión, servidores, pruebas, respaldos, problemas y git)."""
    txt = _plantillas().get_template("comandos.md").render(e=env_vals(), hoy=dt.date.today(), donde=donde)
    return _pdf(txt, salida, "td:first-child{width:38%}td code{overflow-wrap:anywhere}")


def todas() -> dict[str, int]:
    """Genera los PDF que se puedan (los personales solo si está su plantilla) y dice cuántas páginas tiene cada uno."""
    paginas = {"Comandos_SothiX.pdf": construir_comandos(SALIDA / "Comandos_SothiX.pdf")}
    for plantilla, nombre in PERSONALES.items():
        if (FUENTES / plantilla).is_file():
            paginas[nombre] = construir(plantilla, SALIDA / nombre)
    return paginas
