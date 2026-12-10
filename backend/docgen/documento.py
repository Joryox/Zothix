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

from sothix.core.db import session
from sothix.models.esquema import esquema_db
from sothix.services import vocabulario as V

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

    def figura(self, archivo, titulo, fuente="", nota="", ancho="100%", alto="12cm"):
        n = len(self.fig) + 1
        ruta = (DIAG / f"{archivo}.png") if (DIAG / f"{archivo}.png").exists() else Path(archivo)
        mime = "image/svg+xml" if str(ruta).endswith(".svg") else "image/png"
        uri = f"data:{mime};base64," + base64.b64encode(ruta.read_bytes()).decode()
        self.fig.append((n, titulo))
        return (f'<figure id="fig{n}"><img src="{uri}" style="width:{ancho};max-height:{alto}" alt="{html.escape(titulo)}"/>'
                f'<figcaption><strong>Figura {n}.</strong> {html.escape(titulo)}</figcaption></figure>')

    def tabla(self, titulo, encabezados, filas, fuente="", nota="", clase=""):
        n = len(self.tab) + 1
        self.tab.append((n, titulo))
        th = "".join(f"<th>{html.escape(str(h))}</th>" for h in encabezados)
        tr = "".join("<tr>" + "".join(f"<td>{html.escape(str(c))}</td>" for c in f) + "</tr>" for f in filas)
        return (f'<div class="tabla {clase}" id="tab{n}"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'
                f'<p class="pie"><strong>Tabla {n}.</strong> {html.escape(titulo)}</p></div>')


def imagen_svg(p: Path, ancho="5cm") -> str:
    if not p.exists():
        return ""
    return f'<img src="data:image/svg+xml;base64,{base64.b64encode(p.read_bytes()).decode()}" style="width:{ancho}"/>'


def imagen_inline(p: Path, ancho="6cm") -> str:
    if not p.exists():
        return ""
    return f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}" style="width:{ancho}"/>'


def contexto() -> dict:
    ctx: dict = {}
    ctx["m"] = dict(vision=carga_json(RAIZ / "modelos/resultados/vision_metricas.json"),
                    curvas=carga_json(RAIZ / "modelos/resultados/curvas_metricas.json"),
                    rubin=carga_json(RAIZ / "modelos/resultados/vision_rubin_metricas.json"))
    with session() as s:
        q = lambda sql: s.execute(text(sql)).scalar()  # noqa: E731
        ctx["rubin"] = dict(
            objetos=q("select count(*) from astro_object where survey_id=2"),
            detecciones=q("select count(*) from detection d join astro_object o on o.id=d.object_id where o.survey_id=2"),
            recortes=q("select count(*) from stamp t join detection d on d.id=t.detection_id "
                       "join astro_object o on o.id=d.object_id where o.survey_id=2"),
            minutos_ingesta=q("select round(sum((cast(finished_at as date) - cast(started_at as date)) * 1440)) "
                              "from ingest_run where note like 'Rubin%' and finished_at is not null"),
            dec_max=q("select round(max(dec_deg), 1) from astro_object where survey_id=2"),
            # La detección que dispara la alerta (la única de un objeto nuevo, o la última) frente al historial
            unica_n=q("select count(*) from astro_object where survey_id=2 and n_det=1"),
            unica_min=q("select round(min(d.broker_rb), 3) from detection d join astro_object o on o.id=d.object_id "
                        "where o.survey_id=2 and o.n_det=1"),
            ultima_n=q("select count(*) from (select d.broker_rb rb, row_number() over (partition by d.object_id "
                       "order by d.mjd desc) k from detection d join astro_object o on o.id=d.object_id "
                       "where o.survey_id=2) where k=1"),
            ultima_bajo=q("select count(*) from (select d.broker_rb rb, row_number() over (partition by d.object_id "
                          "order by d.mjd desc) k from detection d join astro_object o on o.id=d.object_id "
                          "where o.survey_id=2) where k=1 and rb < 0.5"),
            todas_n=q("select count(*) from detection d join astro_object o on o.id=d.object_id where o.survey_id=2"),
            todas_bajo=q("select count(*) from detection d join astro_object o on o.id=d.object_id "
                         "where o.survey_id=2 and d.broker_rb < 0.5"),
            al_norte_de_menos30=q("select count(*) from astro_object where survey_id=2 and dec_deg > -30"))
        ctx["d"] = dict(objetos=q("select count(*) from astro_object"), detecciones=q("select count(*) from detection"),
                        objetos_ztf=q("select count(*) from astro_object where survey_id=1"),
                        recortes=q("select count(*) from stamp"), candidatos=q("select count(*) from candidate where status='pendiente'"),
                        descartados=q("select count(*) from candidate where status='descartado'"),
                        clases_broker=q("select count(*) from class_label"), modelos=q("select count(*) from ml_model"),
                        plan_items=q("select count(*) from plan_item"))
        ctx["planes"] = [dict(r._mapping) for r in s.execute(text(
            "select o.name as obs, to_char(p.night,'YYYY-MM-DD') as noche, p.params as params, "
            "(select count(*) from plan_item i where i.plan_id=p.id) as n from observation_plan p join observatory o on o.id=p.observatory_id"))]
    ctx["esquema"] = esquema_db()
    from sothix.routers.recorrido import recorrido as _recorrido
    with session() as s3:
        try:
            ctx["recorrido"] = _recorrido(None, s3)
        except Exception:  # noqa: BLE001
            ctx["recorrido"] = None
    ctx["modelos_bd"] = []
    with session() as s4:
        for nm, task, base_, met, par in s4.execute(text("select name, task, is_baseline, metrics, params from ml_model order by id")):
            met = met if isinstance(met, dict) else json.loads(met)
            par = par if isinstance(par, dict) else json.loads(par)
            ctx["modelos_bd"].append(dict(codigo=nm, nombre=V.modelo(nm)["nombre"], tarea=task, base=bool(base_),
                                          principal=bool(par.get("principal")), m=met))
    from sothix.services.ia.agente.conversacion import UMBRAL
    from sothix.services.ia.agente.conversacion import evaluar as _ev_conv
    from sothix.services.ia.agente.motor import RUTA as BASE_CONOCIMIENTO
    ctx["conv"] = dict(_ev_conv(), umbral=UMBRAL)
    ctx["kb"] = yaml.safe_load(BASE_CONOCIMIENTO.read_text())
    with session() as s2:
        r = s2.execute(text("select c.id, o.oid, c.priority, c.p_real, c.anomaly_score, c.reasoning from candidate c join astro_object o on o.id=c.object_id "
                            "where c.status='pendiente' order by c.priority desc fetch first 1 rows only")).first()
        ctx["ejemplo"] = None if r is None else dict(id=r[0], oid=r[1], prioridad=r[2], p_real=r[3], anomalia=r[4],
                                                      razon=r[5] if isinstance(r[5], dict) else json.loads(r[5]))
    ctx["desc"] = yaml.safe_load((RAIZ / "docs/fuentes/descripciones_columnas.yaml").read_text())
    ctx["req"] = yaml.safe_load((RAIZ / "docs/fuentes/requisitos.yaml").read_text())
    ctx["cu"] = yaml.safe_load((RAIZ / "docs/fuentes/casos_uso.yaml").read_text())
    ctx["glosario"] = V.vocab()["glosario"]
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

    from sothix.services.ia.agente.planificador import ramificar_acotar, voraz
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
    ctx["hoy"] = dt.date(2026, 12, 10)
    def _ver(n):
        try:
            return md.version(n)
        except md.PackageNotFoundError:
            return None
    ctx["versiones"] = {n: v for n in ("django", "django-ninja", "uvicorn", "sqlalchemy", "alembic", "oracledb", "torch", "scikit-learn",
                                       "astropy", "numpy", "pillow", "matplotlib", "weasyprint", "pydantic") if (v := _ver(n))}
    log = subprocess.run(["git", "-C", str(RAIZ), "log", "--reverse", "--format=%ad|%s", "--date=format:%Y-%m-%d %H:%M"], capture_output=True, text=True).stdout
    ctx["commits"] = [ln.split("|", 1) for ln in log.splitlines()]
    return ctx


def _lista_def(pares, clase="glos") -> str:
    """Lista de definiciones (término en negritas y su explicación) en lugar de una tabla de dos columnas."""
    items = "".join(f"<dt>{html.escape(str(t))}</dt><dd>{html.escape(str(d))}</dd>" for t, d in pares)
    return f'<dl class="{clase}">{items}</dl>'


def _lista_html(items, clase="") -> str:
    return f'<ul class="{clase}">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def _dic_lista(tb, ctx) -> str:
    """Diccionario de una tabla de la base como ficha con lista de columnas (no como tabla)."""
    e = html.escape
    cols = []
    for c in ctx["esquema"][tb]["columnas"]:
        llave = ("llave primaria" if c["pk"] else "") + (f"llave foránea a {c['fk'][0]}" if c["fk"] else "") + \
                (", única" if c["unico"] and not c["pk"] else "")
        meta = ", ".join(x for x in (c["tipo"].lower(), llave.strip(", "), "opcional" if c["nulo"] else "") if x)
        cols.append(f'<code>{e(c["nombre"])}</code> <span class="meta">({e(meta)})</span>. {e(ctx["desc"].get(tb, {}).get(c["nombre"], ""))}')
    return (f'<h3 class="ficha">Tabla {e(tb)}: {e(ctx["desc"][tb]["_"])}</h3>' + _lista_html(cols, "dd"))


def _api_grupos(api) -> str:
    """Rutas agrupadas por área, en listas cortas, en lugar de una tabla de más de cuarenta filas."""
    grupos = {}
    for met, ruta, resumen, _par, grupo in api:
        grupos.setdefault(grupo or "otros", []).append((met, ruta, resumen))
    out = []
    for g, rs in grupos.items():
        rutas = ", ".join(f"<code>{m} {html.escape(r)}</code>" for m, r, _ in rs)
        out.append(f"<li><strong>{html.escape(g.capitalize())}.</strong> {rutas}.</li>")
    return '<ul class="api">' + "".join(out) + "</ul>"


def _resumen_pruebas(casos) -> str:
    grupos = {}
    for g, _c, r in casos:
        grupos.setdefault(g, [0, 0])
        grupos[g][0] += 1
        grupos[g][1] += 1 if str(r).lower().startswith("pas") else 0
    nombres = {"agente": "el agente", "contraste": "el contraste de colores", "conversacion": "la conversación",
               "datos_y_modelos": "los datos y los modelos", "db_y_api": "la base y la API", "ingest": "la ingesta",
               "interfaz": "la interfaz", "rubin": "la integración con Rubin", "v2": "las mejoras de la versión 2",
               "v3": "las funciones de la versión 3", "tu_cielo": "«Mira tu cielo»",
               "autosuficiencia": "el funcionamiento sin conexión"}
    return "".join(f"<li>{n} pruebas sobre <strong>{nombres.get(g, g.replace('_', ' '))}</strong>.</li>"
                   for g, (n, _ok) in sorted(grupos.items(), key=lambda kv: -kv[1][0])).join(['<ul>', '</ul>'])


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


def _f3(v):
    from decimal import Decimal
    return f"{float(v):.3f}" if isinstance(v, (int, float, Decimal)) and not isinstance(v, bool) else "—"


def compuestas() -> dict:
    """Una figura por pantalla: modo oscuro, modo claro y celular lado a lado (recortadas a lo visible)."""
    from PIL import Image
    salida = GEN / "capturas_compuestas"
    salida.mkdir(parents=True, exist_ok=True)
    out = {}
    from docgen.coherencia import PAGINAS
    for clave in PAGINAS:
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
    env.filters["clase_es_f"] = lambda c: V.clase(c)["es"]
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
        figura_ruta=lambda ruta, titulo, fuente="", nota="", ancho="100%", alto="12cm": est.figura(str(ruta), titulo, fuente, nota, ancho, alto),
        por_clase=por_clase,
        filas_clases=lambda: [[k, x["es"], x["que_es"]] for k, x in V.vocab()["clases"].items()],
        filas_frases=lambda: [[f] for f in (ctx["ejemplo"]["razon"].get("frases") or ctx["ejemplo"]["razon"]["traza"])] if ctx["ejemplo"] else [],
        filas_planes_v2=lambda: [[p["obs"], p["params"]["considerados"], p["params"]["visibles"], f"{p['params']['voraz']:.3f}",
                                  f"{p['params']['optimo']:.3f}", p["params"]["nodos"], "Sí" if p["params"]["exacto"] else "No", p["n"]]
                                 for p in ctx["planes"]],
        filas_modelos=lambda tarea: [[x["nombre"] + (" (elegido)" if x["principal"] else ""), "Línea base" if x["base"] else "Candidato",
                                      _f3(x["m"].get("val_auc", x["m"].get("val_f1_macro"))), _f3(x["m"].get("exactitud")),
                                      _f3(x["m"].get("f1", x["m"].get("f1_macro"))), _f3(x["m"].get("auc_roc"))]
                                     for x in ctx["modelos_bd"] if x["tarea"] == tarea],
        filas_por_clase=lambda: [[V.clase(f[0])["es"]] + f[1:] for f in por_clase(ctx["m"]["curvas"]["principal_metricas"]["matriz"],
                                                                                    ctx["m"]["curvas"]["principal_metricas"]["clases"])],
        filas_recorrido=lambda: [[f"{p['n']}. {p['titulo']}", "IA" if p["materia"] == "IA" else "Visión y ML", p["texto"]]
                                 for p in ctx["recorrido"]["pasos"]] if ctx["recorrido"] else [],
        filas_cu=lambda: [[f'{c["id"]} · {c["nombre"]}', f'{c["actor"]}. Antes: {c["pre"]}', " → ".join(c["flujo"]) + f' (Alterno: {c["alterno"]})', c["post"]] for c in ctx["cu"]],
        nota=lambda t, titulo="Nota": f'<div class="nota"><strong>{titulo}</strong>{t}</div>',
        advertencia=lambda t, titulo="Advertencia": f'<div class="advertencia"><strong>{titulo}</strong>{t}</div>',
        clave=lambda t, titulo="En resumen": f'<div class="clave"><strong>{titulo}</strong>{t}</div>',
        nombre_modelo=lambda c: V.modelo(c)["nombre"],
        clase_es=lambda c: V.clase(c)["es"],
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
        pares_clases=lambda: [[f"{c[1]} ({c[0]})", c[2]] for c in [[k, x["es"], x["que_es"]] for k, x in V.vocab()["clases"].items()]],
        lista_def=_lista_def, lista_html=_lista_html, api_grupos=lambda: _api_grupos(ctx["api"]),
        dic_lista=lambda tb: _dic_lista(tb, ctx), resumen_pruebas=lambda: _resumen_pruebas(ctx["pruebas"]["casos"]),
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
    indice, n, c1, c2, anexo = [], 0, 0, 0, 0
    def pon_id(m):
        nonlocal n, c1, c2, anexo
        n += 1
        nivel, contenido = int(m.group(1)), m.group(2)
        texto = re.sub("<.*?>", "", contenido)
        if nivel == 1 and texto.startswith("Anexo"):
            anexo += 1
            num = f"Anexo {chr(64 + anexo)}."
            contenido = re.sub(r"^Anexo\s*", "", contenido)
            cls = ' class="anexo"'
        elif nivel == 1:
            c1, c2 = c1 + 1, 0
            num, cls = f"{c1}.", ""
        else:
            c2 += 1
            num, cls = (f"{chr(64 + anexo)}.{c2}" if anexo else f"{c1}.{c2}"), ""
        titulo = f"{num} {re.sub('<.*?>', '', contenido)}"
        indice.append((nivel, n, titulo))
        return f'<h{nivel} id="t{n}"{cls}><span class="num">{num}</span> {contenido}</h{nivel}>'
    cuerpo_html = re.sub(r"<h([12])>(.*?)</h\1>", pon_id, cuerpo_html)
    def lista(items, pref, idp):
        return "".join(f'<li><a href="#{idp}{n_}">{pref} {n_}. {html.escape(t)}</a></li>' for n_, t in items)
    toc = "".join(f'<li class="n{n1}"><a href="#t{k}">{html.escape(t)}</a></li>' for n1, k, t in indice if n1 <= 2)
    portada = env.get_template("portada.html").render(
        **ctx, logo_tecnm=imagen_svg(RAIZ / "docs/insumos/logos/logo_tecnm.svg", "5.4cm"),
        logo_tesh=imagen_inline(RAIZ / "docs/insumos/logos/logo_tesh.png", "4.6cm"))
    html_final = f"""<!doctype html><html lang="es-MX"><head><meta charset="utf-8"><title>SothiX · Documentación de software</title>
<style>{css()}</style></head><body>{portada}
<section class="prelim"><h1 class="sin">Control del documento</h1>{est_control(ctx)}
<h1 class="sin">Contenido</h1><ol class="toc">{toc}</ol>
<h1 class="sin">Figuras</h1><ol class="toc">{lista(est.fig, "Figura", "fig")}</ol>
<h1 class="sin">Tablas</h1><ol class="toc">{lista(est.tab, "Tabla", "tab")}</ol></section>
<main>{cuerpo_html}</main></body></html>"""
    salida.parent.mkdir(parents=True, exist_ok=True)
    (GEN / "documento.html").write_text(html_final)
    doc = HTML(string=html_final, base_url=str(RAIZ)).render()
    doc.write_pdf(str(salida))
    return dict(paginas=len(doc.pages), ilustraciones=len(est.fig), tablas=len(est.tab))


def est_control(ctx) -> str:
    info = [("Documento", "SothiX · Documentación de software"), ("Versión", "5.0"), ("Fecha", "10 de diciembre de 2026"),
            ("Autor", "Ramos Alvarado Jorge Raúl (22090591)"), ("Estado", "Entregado"),
            ("Materias", "Inteligencia artificial; Visión por computadora y machine learning")]
    hist = [("1.0", "2026-11-18", "Primera entrega: sistema completo y documentación."),
            ("2.0", "2026-11-18", "Interfaz en lenguaje claro, «Cómo piensa SothiX», mapa del cielo, reto, revisión humana con "
                                  "sesión, selección de modelos por validación y documentación con formato profesional."),
            ("3.0", "2026-11-18", "Correcciones (recorrido sin control del scroll, mapa con imágenes reales sin WebGL, ventanas accesibles), "
                                  "centro de control en vivo, explorador del cielo, galería de agujeros negros, «Pregúntale a SothiX», "
                                  "sonido de la curva, modo presentación y fuentes públicas evaluadas."),
            ("3.1", "2026-11-18", "Conexión con las alertas públicas de Rubin vía ALeRCE (seis filtros, flujos en nJy, recortes "
                                  "de 31 × 31), medición del cambio de dominio y reentrenamiento de la red para Rubin."),
            ("4.0", "2026-12-10", "Capa web con Django y Django Ninja sobre la misma base Oracle y admin de Django; «Mira tu cielo» "
                                  "(ciencia ciudadana con fotos del usuario: visión por computadora, lógica difusa y astronomía sin "
                                  "conexión); autosuficiencia sin internet; Luna corregida; desarrollo guiado por especificaciones."),
            ("5.0", "2026-12-10", "Backend por capas (routers, schemas, utils, core, models, services, setup); interfaz enfocada en "
                                  "ocho páginas (se retiran el reto, el glosario, la galería y el mapa; el plan pasa a Supernovas y los "
                                  "modelos a «Cómo funciona»); «Mira tu cielo» muestra solo el resultado y primero comprueba que la "
                                  "foto sea de cielo; acceso desde el celular con make celular.")]
    t1 = "".join(f"<tr><th style='width:22%'>{a}</th><td>{b}</td></tr>" for a, b in info)
    t2 = "".join(f"<tr><td>{a}</td><td>{b}</td><td>{c}</td></tr>" for a, b, c in hist)
    return (f"<table>{t1}</table><h2 class='sin'>Historial de versiones</h2>"
            f"<table class='hist'><thead><tr><th>Versión</th><th>Fecha</th><th>Cambios</th></tr></thead><tbody>{t2}</tbody></table>")


def css() -> str:
    f = RAIZ / "docs" / "fuentes" / "fonts"
    faces = "".join(
        f'@font-face{{font-family:"Inter";src:url("file://{f}/inter-latin-{w}-{st}.woff");font-weight:{w};font-style:{st};}}'
        for w in (400, 600, 700) for st in ("normal", "italic"))
    return faces + """
@page { size: letter; margin: 2.4cm 2.1cm 2.2cm 2.1cm;
  @top-left { content: "SothiX · Documentación de software"; font: 8pt "Inter"; color: #6b7280; }
  @top-right { content: "Versión 5.0"; font: 8pt "Inter"; color: #6b7280; }
  @bottom-right { content: "Página " counter(page) " de " counter(pages); font: 8pt "Inter"; color: #6b7280; }
  @bottom-left { content: "TESH · Ingeniería en Sistemas Computacionales"; font: 8pt "Inter"; color: #9ca3af; } }
@page :first { @top-left { content: none; } @top-right { content: none; } @bottom-right { content: none; } @bottom-left { content: none; } }
html { font: 10pt/1.42 "Inter", "DejaVu Sans", sans-serif; color: #111827; }
body { text-align: left; hyphens: auto; }
h1 { font-size: 19pt; font-weight: 700; page-break-before: always; margin: 0 0 .5em; color: #0b2a4a; letter-spacing: -.01em;
     border-bottom: 2pt solid #0a5c9e; padding-bottom: 4pt; }
h1 .num, h2 .num { color: #0a5c9e; }
h2 { font-size: 13pt; font-weight: 700; margin: 1.15em 0 .35em; color: #0b2a4a; break-after: avoid; }
h2.sin { font-size: 12pt; }
h3 { font-size: 10.5pt; font-weight: 600; margin: .9em 0 .25em; break-after: avoid; }
p { margin: 0 0 .6em; orphans: 3; widows: 3; }
ul, ol { margin: .2em 0 .7em; padding-left: 1.3em; } li { margin: .15em 0; }
figure { margin: .9em 0; text-align: center; break-inside: avoid; }
figure img { max-width: 100%; }
figcaption, .pie { font-size: 8.5pt; color: #4b5563; text-align: left; margin: .35em 0 0; line-height: 1.3; }
.tabla { margin: .8em 0 1em; }
table { width: 100%; border-collapse: collapse; font-size: 8.6pt; line-height: 1.3; hyphens: manual; }
th, td { border-bottom: .5pt solid #d1d5db; padding: 3.5pt 5pt; vertical-align: top; text-align: left; overflow-wrap: anywhere; }
thead th { background: #0b2a4a; color: #fff; font-weight: 600; border-bottom: none; }
tbody tr:nth-child(even) td { background: #f5f7fa; }
th { hyphens: none; } thead { display: table-header-group; } tr { break-inside: avoid; }
.ids td:first-child, .ids th:first-child { white-space: nowrap; }
.req td:nth-child(3), .req th:nth-child(3) { white-space: nowrap; }
.traz td:nth-child(-n+3), .traz th:nth-child(-n+3) { white-space: nowrap; }
.pie { break-before: avoid; }
table { break-after: avoid-page; }
code { font: 8.6pt "DejaVu Sans Mono", monospace; background: #f3f4f6; padding: 0 2pt; border-radius: 2pt; }
pre { font: 8pt/1.35 "DejaVu Sans Mono", monospace; background: #0f172a; color: #e5e7eb; padding: 8pt 10pt; white-space: pre-wrap;
      border-radius: 4pt; break-inside: avoid; }
pre code { background: none; color: inherit; padding: 0; }
.nota, .advertencia, .clave { border-radius: 4pt; padding: 7pt 10pt; margin: .7em 0; font-size: 9.2pt; break-inside: avoid; }
.nota { background: #eef5fc; border-left: 3pt solid #0a5c9e; }
.advertencia { background: #fff7e6; border-left: 3pt solid #b45309; }
.clave { background: #f0fdf4; border-left: 3pt solid #15803d; }
.nota strong:first-child, .advertencia strong:first-child, .clave strong:first-child { display: block; margin-bottom: 2pt; }
.prelim h1 { border-bottom: 2pt solid #0a5c9e; }
ol.toc { list-style: none; padding: 0; margin: 0; font-size: 9.5pt; line-height: 1.55; }
ol.toc li a { color: inherit; text-decoration: none; }
ol.toc li a::after { content: leader('.') target-counter(attr(href), page); color: #6b7280; }
ol.toc li.n1 { font-weight: 600; margin-top: 4pt; } ol.toc li.n2 { padding-left: 1.4em; }
.portada { page-break-after: always; height: 23cm; display: flex; flex-direction: column; }
.portada .logos { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.6cm; }
.portada .inst { font-size: 11pt; color: #374151; line-height: 1.5; }
.portada .titulo { margin-top: 2.2cm; border-left: 5pt solid #0a5c9e; padding-left: 14pt; }
.portada .titulo h2 { font-size: 34pt; margin: 0; color: #0b2a4a; letter-spacing: -.02em; }
.portada .titulo p { font-size: 13pt; color: #374151; margin: .3em 0 0; }
.portada .tipo { margin-top: .6cm; font-size: 10pt; text-transform: uppercase; letter-spacing: .12em; color: #0a5c9e; font-weight: 600; }
.portada table { margin-top: auto; font-size: 10pt; width: 100%; }
.portada td, .portada th { border: none; padding: 2.5pt 0; background: none !important; }
.portada th { color: #6b7280; font-weight: 400; width: 30%; }
.ref { padding-left: 1.2cm; text-indent: -1.2cm; font-size: 9pt; margin-bottom: .5em; }
.dic table { font-size: 8.2pt; }
.compacta table { font-size: 7.6pt; line-height: 1.22; }
.compacta th, .compacta td { padding: 2.2pt 4pt; }
.cols2 { columns: 2; column-gap: 1cm; }
.hist td:nth-child(-n+2), .hist th:nth-child(-n+2) { white-space: nowrap; width: 1%; }
dl.glos { margin: .3em 0 1em; columns: 2; column-gap: 1cm; font-size: 9pt; line-height: 1.35; }
dl.glos dt { font-weight: 700; color: #0b2a4a; margin-top: .55em; break-after: avoid; break-inside: avoid; }
dl.glos dd { margin: .05em 0 0; break-inside: avoid; }
dl.paginas { margin: .3em 0 1em; font-size: 9.4pt; line-height: 1.4; }
dl.paginas dt { font-weight: 700; color: #0b2a4a; margin-top: .6em; break-after: avoid; }
dl.paginas dd { margin: .05em 0 0; }
h3.ficha { font-size: 10pt; margin: 1em 0 .2em; color: #0a5c9e; border-bottom: .5pt solid #d1d5db; padding-bottom: 2pt; }
ul.dd, ul.api, ul.cols { font-size: 8.8pt; line-height: 1.35; list-style: none; padding-left: 0; margin: .2em 0 .6em; }
ul.dd li { padding-left: .9em; text-indent: -.9em; margin: .12em 0; }
ul.dd .meta { color: #6b7280; }
ul.api li { margin: .3em 0 .5em; line-height: 1.55; }
ul.cols { columns: 2; column-gap: 1cm; }
ul.cols li { break-inside: avoid; margin: .15em 0; }
"""


if __name__ == "__main__":
    out = RAIZ / "entregables" / "Documentacion_SothiX.pdf"
    print(construir(out))
