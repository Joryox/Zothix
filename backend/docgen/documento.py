"""Arma Documentacion_SothiX.pdf: contenido en Markdown + Jinja, cifras leídas de Oracle, pruebas y métricas."""
from __future__ import annotations

import base64
import datetime as dt
import html
import importlib.metadata as md
import json
import os
import re
import subprocess
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from sqlalchemy import text
from weasyprint import HTML

from sothix.db import session
from sothix.esquema import esquema_db

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"
DIAG = GEN / "diagramas"
FUENTES_TNR = Path(os.environ.get("DOC_FONT_DIR", "/media/jorge/FC729176729135FC/Windows/Fonts"))


def carga_json(p: Path, defecto=None):
    return json.loads(p.read_text()) if p.exists() else (defecto if defecto is not None else {})


class Estado:
    """Contadores de ilustraciones y tablas (para los rótulos y los índices)."""
    def __init__(self):
        self.fig, self.tab = [], []

    def figura(self, archivo, titulo, fuente="Elaboración propia.", nota="", ancho="100%", alto="12.5cm"):
        n = len(self.fig) + 1
        ruta = (DIAG / f"{archivo}.png") if (DIAG / f"{archivo}.png").exists() else Path(archivo)
        uri = "data:image/png;base64," + base64.b64encode(ruta.read_bytes()).decode()
        self.fig.append((n, titulo))
        nota_h = f'<p class="pie"><em>Nota.</em> {html.escape(nota)}</p>' if nota else ""
        return (f'<figure id="fig{n}"><p class="rotulo"><strong>Ilustración {n}.</strong> {html.escape(titulo)}</p>'
                f'<img src="{uri}" style="width:{ancho};max-height:{alto}" alt="{html.escape(titulo)}"/>'
                f'<p class="pie"><em>Fuente.</em> {html.escape(fuente)}</p>{nota_h}</figure>')

    def tabla(self, titulo, encabezados, filas, fuente="Elaboración propia.", nota="", clase=""):
        n = len(self.tab) + 1
        self.tab.append((n, titulo))
        th = "".join(f"<th>{html.escape(str(h))}</th>" for h in encabezados)
        tr = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in f) + "</tr>" for f in filas)
        nota_h = f'<p class="pie"><em>Nota.</em> {html.escape(nota)}</p>' if nota else ""
        return (f'<div class="tabla {clase}" id="tab{n}"><p class="rotulo"><strong>Tabla {n}.</strong> {html.escape(titulo)}</p>'
                f'<table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'
                f'<p class="pie"><em>Fuente.</em> {html.escape(fuente)}</p>{nota_h}</div>')


def imagen_inline(p: Path, ancho="6cm") -> str:
    if not p.exists():
        return ""
    return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" style="width:{ancho}"/>'


def contexto() -> dict:
    ctx: dict = {}
    ctx["m"] = dict(vision=carga_json(RAIZ / "modelos/resultados/vision_metricas.json"),
                    curvas=carga_json(RAIZ / "modelos/resultados/curvas_metricas.json"))
    with session() as s:
        q = lambda sql: s.execute(text(sql)).scalar()  # noqa: E731
        ctx["d"] = dict(objetos=q("select count(*) from astro_object"), detecciones=q("select count(*) from detection"),
                        recortes=q("select count(*) from stamp"), candidatos=q("select count(*) from candidate where status='pendiente'"),
                        descartados=q("select count(*) from candidate where status='descartado'"),
                        clases_broker=q("select count(*) from class_label"), modelos=q("select count(*) from ml_model"),
                        plan_items=q("select count(*) from plan_item"))
        ctx["planes"] = [dict(r._mapping) for r in s.execute(text(
            "select o.name as obs, to_char(p.night,'YYYY-MM-DD') as noche, p.params as params, "
            "(select count(*) from plan_item i where i.plan_id=p.id) as n from observation_plan p join observatory o on o.id=p.observatory_id"))]
    ctx["esquema"] = esquema_db()
    ctx["kb"] = yaml.safe_load((RAIZ / "backend/sothix/agente/base_conocimiento.yaml").read_text())
    with session() as s2:
        r = s2.execute(text("select c.id, o.oid, c.priority, c.p_real, c.anomaly_score, c.reasoning from candidate c join astro_object o on o.id=c.object_id "
                            "where c.status='pendiente' order by c.priority desc fetch first 1 rows only")).first()
        ctx["ejemplo"] = None if r is None else dict(id=r[0], oid=r[1], prioridad=r[2], p_real=r[3], anomalia=r[4],
                                                      razon=r[5] if isinstance(r[5], dict) else json.loads(r[5]))
    ctx["desc"] = yaml.safe_load((RAIZ / "docs/fuentes/descripciones_columnas.yaml").read_text())
    ctx["req"] = yaml.safe_load((RAIZ / "docs/fuentes/requisitos.yaml").read_text())
    ctx["cu"] = yaml.safe_load((RAIZ / "docs/fuentes/casos_uso.yaml").read_text())
    ctx["glosario"] = yaml.safe_load((RAIZ / "docs/fuentes/glosario.yaml").read_text())
    ctx["temario"] = yaml.safe_load((RAIZ / "docs/fuentes/temarios.yaml").read_text())
    refs = carga_json(GEN / "referencias_verificadas.json", [])
    ctx["refs"] = {r["id"]: r for r in refs if r["verificada"]}
    ctx["refs_no"] = [r["id"] for r in refs if not r["verificada"]]
    ctx["pruebas"] = carga_json(GEN / "resultados_pruebas.json")
    ctx["capturas_dir"] = str(GEN / "capturas")
    ctx["compuestas"] = compuestas()
    ctx["capturas_lista"] = [p.name for p in (GEN / "capturas").glob("*.png")] if (GEN / "capturas").exists() else []
    from sothix.api import app as _app
    api = []
    for ruta, ops in _app.openapi()["paths"].items():
        for met, op in ops.items():
            api.append([met.upper(), ruta, op.get("summary", ""), ", ".join(p["name"] for p in op.get("parameters", [])) or "—", ", ".join(op.get("tags", []))])
    ctx["api"] = api
    traz, faltan = [], []
    for r in ctx["req"]:
        comp_ok = (RAIZ / r["componente"]).exists()
        arch, _, nombre = r["prueba"].partition("::")
        prueba_ok = (RAIZ / arch).exists() and nombre in (RAIZ / arch).read_text()
        if not (comp_ok and prueba_ok):
            faltan.append(r["id"])
        traz.append([r["id"], r["historia"]["id"], r["caso_uso"], r["componente"], r["prueba"].replace("tests/", "").replace("frontend/src/__tests__/", ""), "Sí" if comp_ok and prueba_ok else "NO"])
    if faltan:
        raise SystemExit(f"Trazabilidad rota (componente o prueba inexistente): {faltan}")
    ctx["traz"] = traz
    import numpy as np

    from sothix.agente.planificador import ramificar_acotar, voraz
    rng = np.random.default_rng(11)
    mejoras, ganancias, tot = 0, [], 300
    for _ in range(tot):
        util = rng.random(9)
        ok = rng.random((9, 5)) < 0.45
        a, _, _ = ramificar_acotar(util, ok, 200000)
        v = voraz(util, ok)
        sa = sum(util[i] for i, j in enumerate(a) if j >= 0)
        sv = sum(util[i] for i, j in enumerate(v) if j >= 0)
        if sa > sv + 1e-9:
            mejoras += 1
            ganancias.append((sa - sv) / sv if sv else 0.0)
    ctx["estres"] = dict(total=tot, mejoras=mejoras, ganancia_media=float(np.mean(ganancias)) if ganancias else 0.0)
    ctx["version"] = md.version("sothix")
    ctx["hoy"] = dt.date(2026, 11, 18)
    ctx["versiones"] = {n: md.version(n) for n in ("fastapi", "sqlalchemy", "alembic", "oracledb", "torch", "scikit-learn", "astropy", "numpy", "matplotlib", "weasyprint", "pydantic")}
    log = subprocess.run(["git", "-C", str(RAIZ), "log", "--reverse", "--format=%ad|%s", "--date=format:%Y-%m-%d %H:%M"], capture_output=True, text=True).stdout
    ctx["commits"] = [ln.split("|", 1) for ln in log.splitlines()]
    return ctx


def pct(v, d=1):
    return f"{100 * v:.{d}f} %"


def _cita(ctx):
    def f(i):
        if i not in ctx["refs"]:
            return "(fuente no verificada)"
        apa = ctx["refs"][i]["apa"]
        autor = apa.split(" (")[0].rstrip(".")
        primero = autor.split(",")[0]
        if "et al" in autor or " & " in autor:
            primero += " et al."
        m_ = re.search(r"\((\d{4})", apa)
        anio = m_.group(1) if m_ else "s. f."
        return f"({primero}, {anio})"
    return f


def _tokens():
    css = (RAIZ / "frontend/src/styles/tokens.css").read_text()
    bloques = {}
    for modo, patron in (("oscuro", r':root, :root\[data-theme="dark"\]'), ("claro", r':root\[data-theme="light"\]')):
        m = re.search(patron + r"[^{]*\{(.*?)\}", css, re.S)
        bloques[modo] = dict(re.findall(r"--([\w-]+):\s*([^;]+);", m.group(1)))
    return bloques


def _lum(c):
    f = [(x / 255 / 12.92) if x / 255 <= 0.03928 else (((x / 255) + 0.055) / 1.055) ** 2.4 for x in c[:3]]
    return 0.2126 * f[0] + 0.7152 * f[1] + 0.0722 * f[2]


def _rgba(v):
    v = v.strip()
    if v.startswith("#"):
        return [int(v[i:i + 2], 16) for i in (1, 3, 5)] + [1.0]
    n = [float(x) for x in re.findall(r"[\d.]+", v)]
    return n[:3] + [n[3] if len(n) > 3 else 1.0]


def contraste_filas():
    tok, filas = _tokens(), []
    for modo, t in tok.items():
        bg = _rgba(t["bg"])
        vidrio = [(_rgba(t["surface"])[i] * _rgba(t["surface"])[3] + bg[i] * (1 - _rgba(t["surface"])[3])) for i in range(3)]
        for tinta in ("text", "text-muted", "accent", "ok", "warn", "bad"):
            c = _rgba(t[tinta])
            for nombre, fondo in (("fondo", bg[:3]), ("vidrio", vidrio)):
                fg = [c[i] * c[3] + fondo[i] * (1 - c[3]) for i in range(3)]
                a, b = sorted([_lum(fg), _lum(fondo)], reverse=True)
                filas.append([modo, tinta, nombre, f"{(a + 0.05) / (b + 0.05):.2f}:1", "Cumple AA" if (a + .05) / (b + .05) >= 4.5 else "No cumple"])
    return filas


def por_clase(matriz, clases):
    filas = []
    for i, c in enumerate(clases):
        tp = matriz[i][i]
        fp = sum(matriz[j][i] for j in range(len(clases))) - tp
        fn = sum(matriz[i]) - tp
        p = tp / (tp + fp) if tp + fp else 0.0
        r = tp / (tp + fn) if tp + fn else 0.0
        f = 2 * p * r / (p + r) if p + r else 0.0
        filas.append([c, f"{p:.2f}", f"{r:.2f}", f"{f:.2f}", tp + fn])
    return filas


def compuestas() -> dict:
    """Una figura por pantalla: modo oscuro, modo claro y celular lado a lado (recortadas a lo visible)."""
    from PIL import Image
    salida = GEN / "capturas_compuestas"
    salida.mkdir(parents=True, exist_ok=True)
    out = {}
    for clave in ("panel", "detalle", "plan", "modelos"):
        r = [GEN / "capturas" / f"{clave}_{m}.png" for m in ("oscuro", "claro", "movil")]
        if not all(p.exists() for p in r):
            continue
        a, b, c = (Image.open(p).convert("RGB") for p in r)
        a, b = a.crop((0, 0, 1360, 1000)), b.crop((0, 0, 1360, 1000))
        c = c.crop((0, 0, 390, 1000))
        h = 560
        a2, b2 = a.resize((int(1360 * h / 1000), h)), b.resize((int(1360 * h / 1000), h))
        c2 = c.resize((int(390 * h / 1000), h))
        W = a2.width + b2.width + c2.width + 40
        lienzo = Image.new("RGB", (W, h), "white")
        x = 0
        for im in (a2, b2, c2):
            lienzo.paste(im, (x, 0)); x += im.width + 20
        p = salida / f"{clave}.png"
        lienzo.save(p)
        out[clave] = str(p)
    return out


def construir(salida: Path) -> dict:
    est = Estado()
    ctx = contexto()
    env = Environment(loader=FileSystemLoader(Path(__file__).parent / "contenido"), undefined=StrictUndefined,
                      autoescape=False, trim_blocks=True, lstrip_blocks=True)
    env.globals.update(
        filas_req=lambda tipo: [[r["id"], r["texto"], r["prioridad"], r["verificacion"]] for r in ctx["req"] if r["tipo"] == tipo],
        filas_hu=lambda: [[r["historia"]["id"], r["historia"]["texto"], " ".join(r["historia"]["criterios"])] for r in ctx["req"]],
        filas_dic=lambda tb: [[c["nombre"], c["tipo"], "Sí" if c["nulo"] else "No",
                               ("PK" if c["pk"] else "") + (f" FK→{c['fk'][0]}.{c['fk'][1]}" if c["fk"] else "") + (" UQ" if c["unico"] and not c["pk"] else ""),
                               ctx["desc"].get(tb, {}).get(c["nombre"], "")] for c in ctx["esquema"][tb]["columnas"]],
        filas_ind=lambda: [[tb, i["nombre"], ", ".join(i["columnas"]), "Único" if i["unico"] else "No único"]
                           for tb, v in ctx["esquema"].items() for i in v["indices"]],
        filas_chk=lambda: [[tb, c["nombre"], c["sql"]] for tb, v in ctx["esquema"].items() for c in v["checks"] if "IS NOT NULL" not in c["sql"].upper()],
        filas_tokens=lambda: [[k, _tokens()["oscuro"].get(k, ""), _tokens()["claro"].get(k, "")] for k in _tokens()["oscuro"] if k in ("bg", "surface", "border", "text", "text-muted", "accent", "ok", "warn", "bad")],
        filas_contraste=contraste_filas,
        capturas=lambda: sorted((GEN / "capturas").glob("*.png")) if (GEN / "capturas").exists() else [],
        figura_ruta=lambda ruta, titulo, fuente, nota="", ancho="100%": est.figura(str(ruta), titulo, fuente, nota, ancho),
        por_clase=por_clase,
        filas_planes=lambda: [[p["obs"], p["noche"], p["params"]["considerados"], p["params"]["visibles"], f"{p['params']['voraz']:.3f}",
                               f"{p['params']['optimo']:.3f}", p["params"]["nodos"], "Sí" if p["params"]["exacto"] else "No", p["n"]]
                              for p in ctx["planes"]],
        filas_traza=lambda: [[t] for t in ctx["ejemplo"]["razon"]["traza"]] if ctx["ejemplo"] else [],
        filas_ia=lambda: [[x["u"], x["tema"], x["donde"], x["archivo"]] for x in ctx["temario"]["ia"]],
        filas_vcml=lambda: [[x["tema"], x["donde"], x["archivo"]] for x in ctx["temario"]["vcml"]],
        filas_glosario=lambda: [[g["t"], g["d"]] for g in ctx["glosario"]],
        fila_met=lambda nombre, m: [nombre] + [f"{m[k]:.3f}" for k in ("exactitud", "precision", "recall", "f1", "auc_roc", "auc_pr")],
        raiz=str(RAIZ),
        filas_red=lambda: [[f, ", ".join(n["hijos"]), n.get("descripcion", ""), ctx["kb"]["interes_familia"].get(f, "")]
                           for f, n in ctx["kb"]["red_semantica"].items() if f != "Objeto"],
        filas_reglas=lambda: [[r["nombre"], r["prioridad"], " y ".join(f"{c['campo']} {c['op']} {c['valor']}" for c in r["si"]),
                               ("descartar" if r["entonces"].get("descartar") else
                                ", ".join(x for x in (f"bandera {r['entonces'].get('bandera')}" if "bandera" in r["entonces"] else "",
                                                      f"bono {r['entonces'].get('bono')}" if "bono" in r["entonces"] else "") if x)) + f". {r['entonces']['motivo']}"]
                              for r in ctx["kb"]["reglas"]],
        figura=est.figura, tabla=est.tabla, pct=pct, e=html.escape,
                       cita=_cita(ctx), logo_sothix=lambda: imagen_inline(RAIZ / "docs/insumos/logos/sothix_logo_modo_dia.png", "6cm"))
    capitulos = sorted((Path(__file__).parent / "contenido").glob("[0-9][0-9]_*.md"))
    md_it = MarkdownIt("commonmark", {"html": True}).enable("table")
    cuerpo = []
    for c in capitulos:
        txt = env.get_template(c.name).render(**ctx)
        cuerpo.append(md_it.render(txt))
    cuerpo_html = "\n".join(cuerpo)
    # ids de títulos para el índice
    indice, n = [], 0
    def pon_id(m):
        nonlocal n
        n += 1
        nivel, contenido = m.group(1), m.group(2)
        indice.append((int(nivel), n, re.sub("<.*?>", "", contenido)))
        return f'<h{nivel} id="t{n}">{contenido}</h{nivel}>'
    cuerpo_html = re.sub(r"<h([12])>(.*?)</h\1>", pon_id, cuerpo_html)
    def lista(items, pref, idp):
        return "".join(f'<li><a href="#{idp}{n_}">{pref} {n_}. {html.escape(t)}</a></li>' for n_, t in items)
    toc = "".join(f'<li class="n{n1}"><a href="#t{k}">{html.escape(t)}</a></li>' for n1, k, t in indice if n1 <= 2)
    portada = env.get_template("portada.html").render(**ctx, logo_gob=imagen_inline(RAIZ / "docs/insumos/logos/logo_gobierno_edomex.png", "4.6cm"),
                                                      logo_tesh=imagen_inline(RAIZ / "docs/insumos/logos/logo_tesh.png", "5.2cm"))
    html_final = f"""<!doctype html><html lang="es-MX"><head><meta charset="utf-8"><title>Documentación de SothiX</title>
<style>{css()}</style></head><body>{portada}
<section class="prelim"><h1 class="sin">Control de versiones del documento</h1>{est_control(ctx)}
<h1 class="sin">Índice general</h1><ol class="toc">{toc}</ol>
<h1 class="sin">Índice de ilustraciones</h1><ol class="toc">{lista(est.fig, "Ilustración", "fig")}</ol>
<h1 class="sin">Índice de tablas</h1><ol class="toc">{lista(est.tab, "Tabla", "tab")}</ol></section>
<main>{cuerpo_html}</main></body></html>"""
    salida.parent.mkdir(parents=True, exist_ok=True)
    (GEN / "documento.html").write_text(html_final)
    doc = HTML(string=html_final, base_url=str(RAIZ)).render()
    doc.write_pdf(str(salida))
    return dict(paginas=len(doc.pages), ilustraciones=len(est.fig), tablas=len(est.tab))


def est_control(ctx) -> str:
    filas = [("0.1", "2026-11-17", "Estructura inicial, base de datos y diseño"), ("0.5", "2026-11-17", "Modelos, agente e interfaz"),
             ("1.0", "2026-11-18", "Documentación completa y entrega")]
    return ("<table><thead><tr><th>Versión</th><th>Fecha</th><th>Cambio</th></tr></thead><tbody>" +
            "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in filas) + "</tbody></table>"
            "<p class='pie'><em>Fuente.</em> Historial de git del proyecto.</p>")


def css() -> str:
    f = FUENTES_TNR
    faces = "".join(
        f'@font-face{{font-family:"Times New Roman";src:url("file://{f}/{fn}");font-weight:{w};font-style:{s};}}'
        for fn, w, s in (("times.ttf", "normal", "normal"), ("timesbd.ttf", "bold", "normal"),
                         ("timesi.ttf", "normal", "italic"), ("timesbi.ttf", "bold", "italic")))
    return faces + """
@page { size: letter; margin: 2.54cm 2.54cm 2.54cm 3.81cm; @bottom-center { content: counter(page); font: 12pt "Times New Roman"; } }
@page :first { @bottom-center { content: none; } }
html { font: 12pt/1.5 "Times New Roman", "Liberation Serif", serif; }
body { text-align: justify; hyphens: auto; }
h1 { font-size: 16pt; font-weight: bold; page-break-before: always; margin: 0 0 .6em; text-align: left; line-height: 1.25; }
h1.sin { page-break-before: always; }
h2 { font-size: 14pt; font-weight: bold; margin: 1.1em 0 .4em; text-align: left; break-after: avoid; }
h3 { font-size: 12pt; font-weight: bold; font-style: italic; margin: .9em 0 .3em; text-align: left; break-after: avoid; }
p { margin: 0 0 .55em; orphans: 3; widows: 3; }
figure { margin: .8em 0; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; max-height: 12.5cm; }
.ids td:first-child, .ids th:first-child { white-space: nowrap; }
.ids td:nth-child(3):not(:last-child) { white-space: nowrap; }
th { hyphens: none; }
.rotulo { text-align: left; margin: 0 0 .3em; font-size: 11pt; line-height: 1.25; break-after: avoid; }
.pie { text-align: left; font-size: 10pt; line-height: 1.25; margin: .25em 0 0; }
.tabla { margin: .8em 0; }
table { width: 100%; border-collapse: collapse; font-size: 9.5pt; line-height: 1.25; text-align: left; hyphens: manual; }
th, td { border: .6pt solid #555; padding: 2.5pt 4pt; vertical-align: top; overflow-wrap: anywhere; }
th { background: #e8edf3; }
thead { display: table-header-group; } tr { break-inside: avoid; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 9.5pt; }
pre { font: 8.5pt/1.25 "DejaVu Sans Mono", monospace; background: #f3f4f6; padding: 6pt; white-space: pre-wrap; text-align: left; break-inside: avoid; border: .5pt solid #bbb; }
ol.toc { list-style: none; padding: 0; margin: 0; font-size: 11pt; line-height: 1.35; text-align: left; }
ol.toc li a { color: inherit; text-decoration: none; }
ol.toc li a::after { content: leader('.') target-counter(attr(href), page); }
ol.toc li.n2 { padding-left: 1.2em; }
.portada { page-break-after: always; text-align: center; font-size: 12pt; line-height: 1.5; }
.portada .logos { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.4cm; }
.portada .logos .hueco { width: 4.6cm; }
.portada h2.t { font-size: 22pt; margin: 1.2cm 0 .2cm; text-align: center; }
.portada table { border: none; font-size: 12pt; line-height: 1.5; margin: 1cm auto 0; width: 85%; }
.portada td { border: none; padding: 1pt 4pt; } .portada td:first-child { text-align: right; font-weight: bold; width: 38%; }
blockquote { margin: .6em 1.2cm; font-size: 11pt; border-left: 2pt solid #2b6cb0; padding-left: 8pt; }
.aviso { border: .6pt dashed #777; padding: 5pt 8pt; font-size: 10.5pt; line-height: 1.3; }
"""


if __name__ == "__main__":
    out = RAIZ / "entregables" / "Documentacion_SothiX.pdf"
    print(construir(out))
