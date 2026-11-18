"""Guía personal en PDF (fuera de la entrega): instalación, direcciones, credenciales, recorrido, guion y preguntas."""
from __future__ import annotations

import base64
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markdown_it import MarkdownIt
from weasyprint import HTML

from docgen.documento import GEN, RAIZ, contexto


def env_vals() -> dict:
    d = {}
    for ln in (RAIZ / ".env").read_text().splitlines():
        if "=" in ln and not ln.startswith("#"):
            k, v = ln.split("=", 1)
            d[k] = v
    return d


def img(p: Path, ancho: str) -> str:
    if not p.exists():
        return ""
    return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" style="width:{ancho};border:1px solid #ccc"/>'


def construir(salida: Path) -> int:
    ctx = contexto()
    e = env_vals()
    env = Environment(loader=FileSystemLoader(Path(__file__).parent / "contenido"), autoescape=False, trim_blocks=True, lstrip_blocks=True)
    txt = env.get_template("guia.md").render(**ctx, e=e, cap=lambda n, a="100%": img(GEN / "capturas" / f"{n}.png", a),
                                              logo=img(RAIZ / "docs/insumos/logos/sothix_logo_modo_dia.png", "5cm"))
    cuerpo = MarkdownIt("commonmark", {"html": True}).enable("table").render(txt)
    css = """@page{size:letter;margin:2cm;@bottom-center{content:counter(page);font:10pt sans-serif}}
    body{font:11pt/1.45 'DejaVu Sans',sans-serif;color:#111}h1{font-size:20pt;color:#0a5c9e;margin-top:0}h2{font-size:14pt;color:#0a5c9e;border-bottom:1pt solid #ccc;padding-bottom:2pt;margin-top:1.2em;break-after:avoid}
    h3{font-size:11.5pt;margin:.9em 0 .2em;break-after:avoid}code,pre{font:9.5pt 'DejaVu Sans Mono',monospace}pre{background:#f3f4f6;padding:6pt;border:.5pt solid #bbb;white-space:pre-wrap;break-inside:avoid}
    table{border-collapse:collapse;width:100%;font-size:10pt;margin:.5em 0}th,td{border:.6pt solid #666;padding:3pt 5pt;text-align:left;vertical-align:top}th{background:#e8edf3}
    .secreto{background:#fff6d6;border:.8pt solid #a16207;padding:6pt;font-size:10pt}tr{break-inside:avoid}img{max-width:100%}"""
    doc = HTML(string=f"<html><head><meta charset='utf-8'><style>{css}</style></head><body>{cuerpo}</body></html>", base_url=str(RAIZ)).render()
    salida.parent.mkdir(parents=True, exist_ok=True)
    doc.write_pdf(str(salida))
    return len(doc.pages)
