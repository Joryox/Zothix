"""Guías personales en PDF (fuera de la entrega): la guía de estudio y la hoja de comandos. Sin contraseñas."""
from __future__ import annotations

import base64
import datetime as dt
import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader
from markdown_it import MarkdownIt
from weasyprint import HTML

from docgen.documento import GEN, RAIZ, contexto, pct
from sothix.services import vocabulario as V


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


def img(p: Path, ancho: str) -> str:
    if not p.exists():
        return ""
    return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" style="width:{ancho};border:1px solid #ccc"/>'


PATRON_LLM = re.compile(r"\b(openai|anthropic|ollama|langchain|transformers|llama_cpp|llama\.cpp|huggingface|gpt-?[345])\b", re.I)


def buscar_llm() -> tuple[int, int]:
    """Cuenta archivos de código y dependencias revisados y coincidencias con bibliotecas o servicios de LLM."""
    rutas = [*(RAIZ / "backend" / "sothix").rglob("*.py"), *(RAIZ / "backend" / "sothix").rglob("*.yaml"),
             *(RAIZ / "frontend" / "src").rglob("*.ts*"), RAIZ / "backend" / "pyproject.toml", RAIZ / "frontend" / "package.json"]
    hallados = sum(len(PATRON_LLM.findall(p.read_text(encoding="utf-8", errors="ignore"))) for p in rutas)
    return len(rutas), hallados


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


def navegacion() -> dict:
    """Valores reales para los ejercicios: se leen de Oracle al generar la guía, así las soluciones coinciden."""
    from zoneinfo import ZoneInfo

    from sqlalchemy import text

    from sothix.core.db import session
    n: dict = {}
    with session() as s:
        def q(sql: str, **k):
            return s.execute(text(sql), k).first()
        top = q("select c.id, o.oid, o.survey_id, round(c.priority, 3), round(c.p_real, 3) from candidate c "
                "join astro_object o on o.id = c.object_id where c.status = 'pendiente' "
                "order by c.priority desc fetch first 1 rows only")
        n["top"] = dict(id=top[0], oid=top[1], survey="Rubin" if top[2] == 2 else "ZTF", prioridad=top[3], p_real=top[4])
        z = q("select c.id, o.oid, round(c.priority, 3) from candidate c join astro_object o on o.id = c.object_id "
              "where c.status = 'pendiente' and o.survey_id = 1 order by c.priority desc fetch first 1 rows only")
        n["ztf"] = dict(id=z[0], oid=z[1], prioridad=z[2])
        r = q("select c.id, o.oid, o.n_det from candidate c join astro_object o on o.id = c.object_id "
              "where c.status = 'pendiente' and o.survey_id = 2 order by o.n_det desc fetch first 1 rows only")
        bandas = s.execute(text("select distinct b.name from detection d join band b on b.id = d.band_id "
                                "where d.object_id = (select id from astro_object where oid = :oid)"), {"oid": r[1]}).scalars().all()
        n["rubin_curva"] = dict(id=r[0], oid=r[1], n_det=r[2], bandas=", ".join(sorted(bandas, key="ugrizy".index)))
        p = q("select ob.name, ob.timezone, o.oid, i.start_utc from plan_item i "
              "join observation_plan pl on pl.id = i.plan_id join observatory ob on ob.id = pl.observatory_id "
              "join candidate c on c.id = i.candidate_id join astro_object o on o.id = c.object_id "
              "where ob.name like '%Cananea%' order by i.start_utc fetch first 1 rows only")
        if p:
            utc = p[3].replace(tzinfo=dt.UTC)
            n["plan"] = dict(obs=p[0], oid=p[2], utc=utc.strftime("%H:%M"), local=utc.astimezone(ZoneInfo(p[1])).strftime("%H:%M"),
                             zona=p[1])
        else:
            n["plan"] = None
        g = q("select id, wavelength_nm from band where survey_id = 2 and name = 'g'")
        n["rubin_g"] = dict(codigo=g[0], nm=g[1])
        n["revisiones"] = s.execute(text("select count(*) from human_review")).scalar()
        n["preguntas"] = s.execute(text("select count(*) from chat_turn")).scalar()
        n["eventos"] = s.execute(text("select count(*) from system_event")).scalar()
        n["tablas"] = s.execute(text("select count(*) from user_tables")).scalar()
        n["pendientes"] = dict(s.execute(text("select o.survey_id, count(*) from candidate c join astro_object o "
                                              "on o.id = c.object_id where c.status = 'pendiente' group by o.survey_id")).all())
    n["llm_archivos"], n["llm_coincidencias"] = buscar_llm()
    from sothix.services.ia.agente.conversacion import interpretar
    n["frases"] = {}
    for clave, frase in (("plan", "¿Qué miro esta noche desde Cananea?"), ("futbol", "¿quién ganó el partido?"),
                         ("corta", "¿Qué es una supernova?"), ("larga", "Explícame qué es una supernova")):
        r = interpretar(frase)
        n["frases"][clave] = dict(frase=frase, intencion=r["intencion"], conf=f"{r['confianza']:.2f}",
                                  bayes=r["candidatas"][0][0])
    return n


CSS = """@page{size:letter;margin:2cm;@bottom-center{content:counter(page);font:10pt sans-serif}}
    body{font:11pt/1.45 'DejaVu Sans',sans-serif;color:#111}h1{font-size:20pt;color:#0a5c9e;margin-top:0}h2{font-size:14pt;color:#0a5c9e;border-bottom:1pt solid #ccc;padding-bottom:2pt;margin-top:1.2em;break-after:avoid}
    h3{font-size:11.5pt;margin:.9em 0 .2em;break-after:avoid}code,pre{font:9.5pt 'DejaVu Sans Mono',monospace}pre{background:#f3f4f6;padding:6pt;border:.5pt solid #bbb;white-space:pre-wrap;break-inside:avoid}
    table{border-collapse:collapse;width:100%;font-size:10pt;margin:.5em 0}th,td{border:.6pt solid #666;padding:3pt 5pt;text-align:left;vertical-align:top}th{background:#e8edf3}
    .secreto{background:#fff6d6;border:.8pt solid #a16207;padding:6pt;font-size:10pt}tr{break-inside:avoid}img{max-width:100%}"""


def _plantillas() -> Environment:
    return Environment(loader=FileSystemLoader(Path(__file__).parent / "contenido"), autoescape=False, trim_blocks=True, lstrip_blocks=True)


def _pdf(txt: str, salida: Path, css_extra: str = "") -> int:
    """Markdown ya renderizado → PDF; devuelve el número de páginas."""
    cuerpo = MarkdownIt("commonmark", {"html": True}).enable("table").render(txt)
    doc = HTML(string=f"<html><head><meta charset='utf-8'><style>{CSS}{css_extra}</style></head><body>{cuerpo}</body></html>", base_url=str(RAIZ)).render()
    salida.parent.mkdir(parents=True, exist_ok=True)
    doc.write_pdf(str(salida))
    return len(doc.pages)


def construir(salida: Path) -> int:
    ctx = contexto()
    txt = _plantillas().get_template("guia.md").render(**ctx, e=env_vals(), nav=navegacion(), pct=pct, nombre_modelo=lambda c: V.modelo(c)["nombre"],
                                                       donde=donde, cap=lambda n, a="100%": img(GEN / "capturas" / f"{n}.png", a),
                                                       logo=img(RAIZ / "docs/insumos/logos/sothix_logo_modo_dia.png", "5cm"))
    return _pdf(txt, salida)


def construir_comandos(salida: Path) -> int:
    """Hoja de comandos (Oracle en Docker, conexión, servidores, pruebas, respaldos, problemas y git)."""
    txt = _plantillas().get_template("comandos.md").render(e=env_vals(), hoy=dt.date.today(), donde=donde)
    return _pdf(txt, salida, "td:first-child code{white-space:nowrap}")
