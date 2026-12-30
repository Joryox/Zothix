"""Arma Documentacion_SothiX.pdf: el contenido está en docgen/contenido (Markdown con Jinja) y todas las cifras se leen
de donde viven: el esquema y los conteos de Oracle, las métricas medidas (docs/generado/*.json), los requisitos, casos
de uso, objetivos y glosario (docs/fuentes/*.yaml), la API de Django Ninja y los resultados de las pruebas. Nada se
escribe a mano dos veces: si el código cambia, el documento cambia."""
from __future__ import annotations

import base64
import datetime as dt
import html
import importlib.metadata as md
import inspect
import json
import math
import re
from pathlib import Path

import yaml
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown_it import MarkdownIt
from weasyprint import HTML

from docgen.esquema import GRUPOS, diferencias, esquema_db  # también prepara Django

RAIZ = Path(__file__).resolve().parents[2]
GEN = RAIZ / "docs" / "generado"
DIAG = GEN / "diagramas"
FUENTES = RAIZ / "docs" / "fuentes"
FECHA_ENTREGA = dt.date(2027, 1, 6)
MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
         "noviembre", "diciembre"]
MIME = {".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg"}


def carga_json(p: Path, defecto=None):
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else (defecto if defecto is not None else {})


def carga_yaml(nombre: str):
    return yaml.safe_load((FUENTES / nombre).read_text(encoding="utf-8"))


def _uri(ruta: Path) -> str:
    return f"data:{MIME[ruta.suffix.lower()]};base64," + base64.b64encode(ruta.read_bytes()).decode()


def _celda(c) -> str:
    """El texto de una celda; lo que va entre acentos graves sale como código."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(str(c)))


class Estado:
    """Contadores de figuras y tablas (para los rótulos y las referencias)."""
    def __init__(self):
        self.fig, self.tab = [], []

    def figura(self, archivo, titulo, ancho="auto", alto="21cm"):
        """`archivo` es el nombre de un diagrama de docs/generado/diagramas (se usa su PNG) o una ruta a una imagen.
        Con ancho «auto» un diagrama se imprime a escala fija (760 px = el ancho del texto, unos 17 cm): así la letra de
        todos los diagramas sale del mismo tamaño y ninguno se agranda de más."""
        ruta = DIAG / f"{archivo}.png"
        ruta = ruta if ruta.exists() else Path(archivo)
        if not ruta.exists():
            raise SystemExit(f"Falta la imagen de la figura «{titulo}»: {ruta}")
        if ancho == "auto":
            from PIL import Image
            with Image.open(ruta) as im:
                ancho = f"{min(17.0, im.width * 17.0 / 760, float(alto[:-2]) * im.width / im.height):.1f}cm"
        n = len(self.fig) + 1
        self.fig.append((n, titulo))
        return (f'<figure id="fig{n}"><img src="{_uri(ruta)}" style="width:{ancho};max-height:{alto};object-fit:contain" '
                f'alt="{html.escape(titulo)}"/><figcaption><strong>Figura {n}.</strong> {html.escape(titulo)}'
                f'</figcaption></figure>')

    def tabla(self, titulo, encabezados, filas, clase=""):
        n = len(self.tab) + 1
        self.tab.append((n, titulo))
        th = "".join(f"<th>{html.escape(str(h))}</th>" for h in encabezados)
        tr = "".join("<tr>" + "".join(f"<td>{_celda(c)}</td>" for c in f) + "</tr>" for f in filas)
        return (f'<div class="tabla {clase}" id="tab{n}"><table><thead><tr>{th}</tr></thead><tbody>{tr}</tbody>'
                f'</table><p class="pie"><strong>Tabla {n}.</strong> {html.escape(titulo)}</p></div>')

    def siguiente_figura(self) -> int:
        return len(self.fig) + 1

    def siguiente_tabla(self) -> int:
        return len(self.tab) + 1


def imagen_inline(p: Path, ancho="6cm") -> str:
    return f'<img src="{_uri(p)}" style="width:{ancho}"/>' if p.exists() else ""


def pct(v, d=1):
    return "—" if v is None else f"{100 * v:.{d}f} %"


def num(v, d=0):
    """Número con separador de miles (espacio fino que no se parte, como pide la norma para el español) y punto decimal."""
    if v is None:
        return "—"
    texto = f"{v:,.{d}f}".replace(",", "\u202f")
    return texto


def fecha_larga(d: dt.date) -> str:
    return f"{d.day} de {MESES[d.month - 1]} de {d.year}"


def _version(paquete: str):
    try:
        return md.version(paquete)
    except md.PackageNotFoundError:
        return None


CON_ARTICULO = {"regla": "la regla escrita a mano", "regresion_logistica": "la regresión logística",
                "bosque_aleatorio": "el bosque aleatorio", "red_convolucional": "la red neuronal convolucional"}
ESCENAS_TEXTO = {"arboles": "con árboles", "despejado": "de cielo despejado", "edificios": "con edificios",
                 "nubes": "con nubes", "techo": "con techos", "otra": "de otro tipo"}


def lectura(seg: dict) -> dict:
    """Lo que el texto dice de los modelos, sacado de las cifras: si se vuelve a entrenar, el texto cambia con ellas."""
    modelos = seg["modelos"]
    caida = {t: m["en_entrenamiento"]["exactitud"] - m["exactitud"] for t, m in modelos.items() if t != "regla"}
    validacion = {t: m["validacion"]["exactitud"] for t, m in modelos.items()}
    en_prueba = max(modelos, key=lambda t: modelos[t]["exactitud"])
    escenas = {t: modelos[t]["por_escena"] for t in ("regla", seg["activo"])}
    peor = {t: min(v, key=lambda e: v[e]["exactitud"]) for t, v in escenas.items()}
    ordenados = sorted(validacion, key=validacion.get, reverse=True)
    vueltas = {t: m["validacion"]["vueltas"] for t, m in modelos.items()}
    ganadas = sum(max(vueltas, key=lambda t: vueltas[t][k]) == seg["activo"] for k in range(len(vueltas[seg["activo"]])))
    return dict(activo=CON_ARTICULO[seg["activo"]], segundo=CON_ARTICULO[ordenados[1]],
                ventaja=validacion[ordenados[0]] - validacion[ordenados[1]], ganadas=ganadas,
                mejor_en_prueba=CON_ARTICULO[en_prueba], coincide=en_prueba == seg["activo"],
                que_mas_baja=max(caida, key=caida.get), que_menos_baja=min(caida, key=caida.get), caida=caida,
                peor_regla=(ESCENAS_TEXTO[peor["regla"]], escenas["regla"][peor["regla"]]),
                peor_activo=(ESCENAS_TEXTO[peor[seg["activo"]]], escenas[seg["activo"]][peor[seg["activo"]]]))


META_LUZ = 18   # de las 20 fotos del examen de la Luna y de las 20 del Sol; se fijó antes de medir (objetivos.yaml)


def logros(obj: dict, seg: dict, rec: dict, servidor: dict, explicadas: dict) -> dict:
    """Lo medido para cada meta de cada objetivo específico, en el orden de objetivos.yaml, y si se cumple (None = aún no
    se mide)."""
    out = {}
    if seg.get("modelos"):
        m = seg["modelos"][seg["activo"]]
        out["E1"] = [(f"{pct(m['exactitud'])} con {CON_ARTICULO[seg['activo']]} en {seg['fotos_prueba']} fotografías de prueba "
                      f"({num(m['cuadritos'])} cuadritos); IoU {m['iou']:.3f}", m["exactitud"] >= 0.90)]
    else:
        out["E1"] = [("Falta make entrenar", None)]
    s, b = rec.get("simulados"), rec.get("con_brujula")
    if s and s["casos"] >= 100:
        mal = s["equivocados"] + (b["equivocados"] if b else 0) + sum(g["aceptados"] for g in rec["espejo"].values())
        ex = rec.get("examen", {}).get("aptas")
        estrellas = (f"{pct(s['tasa_10'])} de {s['casos_10']} cielos con 10 o más estrellas "
                     f"({pct(s['tasa'])} de los {s['casos']}, contando los que tienen menos); {mal} equivocados aceptados" +
                     (f". En fotos reales nuevas: {ex['reconocidas']} de {ex['fotos']}, con {ex['equivocadas']} equivocadas"
                      if ex else ""),
                     s["tasa_10"] >= 0.95 and mal == 0)
        error = s["error_px_medio"] / 1024
        dibujo = (f"{s['error_px_medio']:.2f} px de 1 024 ({pct(error, 2)} del ancho) en cielos simulados", error < 0.01)
    else:
        estrellas = dibujo = ("Falta make evaluar (300 cielos)", None)
    if x := rec.get("luna", {}).get("examen"):
        solo, con = x["solo_foto"], x["con_fecha"]
        seguros, parece = (max(solo[k], con[k]) for k in ("focos_seguro", "focos_parece"))
        lunas = (f"Encontró la Luna en {solo['reconocidas']} de {x['lunas']} con solo la foto, y en {con['reconocidas']} con "
                 "una fecha y un lugar de prueba", solo["reconocidas"] >= META_LUZ)
        focos = (f"Dijo «Es» o «Casi seguro» de {seguros} de {x['focos']} focos, y «Parece» de {parece}", seguros == 0)
    else:
        lunas = focos = ("Falta make evaluar", None)
    if x := rec.get("sol"):
        solo, sin, con = x["solo_foto"], x["sin_datos"], x["con_fecha"]
        seguros, parece = (max(g[k] for g in (solo, sin, con)) for k in ("otras_seguro", "otras_parece"))
        soles = (f"Encontró el Sol en {solo['reconocidos']} de {x['soles']} con la foto como la guardó la cámara; sin los "
                 f"datos de la cámara, en {sin['reconocidos']}", solo["reconocidos"] >= META_LUZ)
        nubes = (f"Dijo «Es» o «Casi seguro» en {seguros} de {x['otras']} fotos sin el Sol, y «Parece» en {parece}",
                 seguros == 0)
    else:
        soles = nubes = ("Falta make evaluar", None)
    out["E2"] = [estrellas, lunas, focos, soles, nubes]
    respaldo = (f"{num(explicadas['datos'])} nombres y números en {explicadas['explicaciones']} explicaciones de "
                f"{explicadas['fotos']} fotos de desarrollo: {explicadas['sin_respaldo']} sin respaldo",
                explicadas["sin_respaldo"] == 0) if explicadas else ("Falta make evaluar", None)
    out["E3"] = [dibujo, respaldo, ("Falta la prueba con personas", None)]
    if servidor.get("fotos"):
        out["E4"] = [(f"En línea por HTTPS (certificado de {servidor['certificado']['emisor']}); el análisis más lento "
                      f"tardó {servidor['segundos_max']:.1f} s; el puerto 1521 "
                      f"{'responde' if servidor['puertos']['1521'] else 'no responde'} desde internet",
                      servidor["cumple"])]
    else:
        out["E4"] = [("Se mide en el servidor con `python -m docgen.servidor`", None)]
    return out


def trazabilidad(req: list[dict]) -> list[list]:
    filas, faltan = [], []
    for r in req:
        if r.get("falta"):   # aún no está hecho como dice el requisito: se dice, no se da por cumplido
            filas.append([r["id"], r["objetivo"], f"Paso {r['paso']}" if r.get("paso") else "—", r["caso_uso"], "—", "—",
                          "Falta"])
            continue
        comp_ok = (RAIZ / r["componente"]).exists()
        arch, _, nombre = r["prueba"].partition("::")
        prueba_ok = (RAIZ / arch).exists() and nombre in (RAIZ / arch).read_text(encoding="utf-8")
        if not (comp_ok and prueba_ok):
            faltan.append(r["id"])
        filas.append([r["id"], r["objetivo"], f"Paso {r['paso']}" if r.get("paso") else "—", r["caso_uso"],
                      r["componente"].replace("backend/sothix/", "").replace("backend/", ""),
                      r["prueba"].replace("tests/", "").replace("frontend/src/__tests__/", ""),
                      "Sí" if comp_ok and prueba_ok else "NO"])
    if faltan:
        raise SystemExit(f"Trazabilidad rota (componente o prueba inexistente): {faltan}")
    return filas


def rutas_api() -> list[list[str]]:
    from sothix.api import app
    filas = []
    for ruta, ops in app.openapi()["paths"].items():
        for metodo, op in ops.items():
            filas.append([metodo.upper(), ruta, op.get("summary", ""), ", ".join(op.get("tags", []))])
    return filas


def contexto() -> dict:
    ctx: dict = {}
    ctx["seg"] = carga_json(GEN / "segmentacion.json")
    ctx["rec"] = carga_json(GEN / "reconocimiento.json")
    ctx["pasos"] = carga_json(GEN / "pasos" / "pasos.json")
    ctx["servidor"] = carga_json(GEN / "servidor.json")
    ctx["explicadas"] = carga_json(GEN / "explicacion.json")
    ctx["pruebas"] = carga_json(GEN / "resultados_pruebas.json", {"resumen": [], "casos": []})
    ctx["esquema"] = esquema_db()
    ctx["diferencias"] = diferencias(ctx["esquema"])
    ctx["grupos"] = GRUPOS
    ctx["filas_bd"] = {t: v["filas"] for t, v in ctx["esquema"].items()}
    ctx["desc"] = carga_yaml("descripciones_columnas.yaml")
    ctx["req"] = carga_yaml("requisitos.yaml")
    ctx["cu"] = carga_yaml("casos_uso.yaml")
    ctx["obj"] = carga_yaml("objetivos.yaml")
    ctx["glosario"] = carga_yaml("glosario.yaml")
    ctx["logros"] = logros(ctx["obj"], ctx["seg"], ctx["rec"], ctx["servidor"], ctx["explicadas"])
    ctx["lectura"] = lectura(ctx["seg"]) if ctx["seg"].get("modelos") else {}
    ctx["con_articulo"] = CON_ARTICULO
    examen = ctx["rec"].get("examen", {}).get("lista", [])
    probadas = [f["hipotesis"] for f in examen if not f["reconocida"] and f["hipotesis"]]
    justa = min((f for f in examen if f["reconocida"]), key=lambda f: f["evidencia"], default=None)
    ctx["evidencia"] = dict(menor_reconocida=justa and justa["evidencia"],
                            mas_justa=justa and f"`{justa['archivo']}` ({justa['nota'][0].lower() + justa['nota'][1:]})",
                            mayor_rechazada=max((f["evidencia"] for f in examen if not f["reconocida"]), default=None),
                            hipotesis=round(sum(probadas) / len(probadas), -4) if probadas else None)
    ctx["api"] = rutas_api()
    ctx["traz"] = trazabilidad(ctx["req"])
    from sothix.services.ia import (
        analisis,
        calidad,
        cuerpos,
        deteccion,
        recomendacion,
        reconocimiento,
        segmentacion,
        sol,
    )
    ctx["ia"] = dict(
        bloque=segmentacion.BLOQUE, min_cielo=segmentacion.MIN_CIELO, medidas=len(segmentacion.MEDIDAS),
        parametros_red=sum(p.numel() for p in segmentacion._red().parameters()),
        epocas=inspect.signature(segmentacion.entrenar).parameters["epocas"].default,
        n_triangulo=reconocimiento.N_TRIANGULO, min_estrellas=reconocimiento.MIN_ESTRELLAS,
        trios=math.comb(reconocimiento.N_TRIANGULO, 3), n_conteo=reconocimiento.N_CONTEO, mejores=reconocimiento.MEJORES,
        campos=len(reconocimiento.campos_a_probar(None)), campo_min=round(reconocimiento.CAMPO_MIN),
        campo_max=round(reconocimiento.CAMPO_MAX),
        mag_indice=reconocimiento.MAG_INDICE, distancia_pista=reconocimiento.DISTANCIA_PISTA,
        conj_alcance=calidad.CONJ_ALCANCE, conj_fondo=calidad.CONJ_FONDO, valor=calidad.VALOR, reglas=calidad.REGLAS)
    ctx["luna"] = dict(reglas=[[n, *r] for n, r in enumerate(cuerpos.REGLAS, 1)], error_altura=cuerpos.ERROR_ALTURA,
                       error_rumbo=cuerpos.ERROR_RUMBO, camino=cuerpos.CAMINO_DE_LA_LUNA,
                       cerca_planeta=cuerpos.CERCA_DE_UN_PLANETA, arco=deteccion.ARCO)
    ctx["experto"] = dict(reglas=[[n, si[0].upper() + si[1:], valor] for n, (si, valor) in enumerate(recomendacion.REGLAS, 1)],
                          flechas=len(recomendacion.FLECHAS), cuantas=recomendacion.CUANTAS, conviene=recomendacion.CONVIENE,
                          altura=recomendacion.ALTURA_MINIMA)
    aprendido = carga_json(GEN / "sol.json")
    cortes = {t["corte"]: t for t in aprendido["tabla"]}
    ctx["sol"] = dict(aprendido, reglas=[[n, *r] for n, r in enumerate(cuerpos.REGLAS_DEL_SOL, cuerpos.PRIMERA_DEL_SOL)],
                      propuestas=sol.PROPUESTAS, parece=sol.SE_PARECE, mucho=sol.SE_PARECE_MUCHO, de_dia=analisis.LUZ_DE_DIA,
                      parametros=sum(p.numel() for p in sol.crear_red().parameters()),
                      cruzada=cortes[sol.SE_PARECE], noche_parece=cortes[sol.SE_PARECE]["falsas_de_noche"],
                      noche_mucho=cortes[sol.SE_PARECE_MUCHO]["falsas_de_noche"],
                      primero=carga_json(RAIZ / "tests" / "fotos" / "sol" / "primer_examen.json"))
    from sothix_web import datos
    cat = datos.catalogo()
    ctx["catalogo"] = dict(estrellas=len(cat.hip), constelaciones=len(cat.constelaciones), lineas=len(cat.lineas),
                           con_nombre=int(sum(1 for n in cat.nombre if n)))
    from sothix.services.ia import reconocimiento as rc
    ctx["catalogo"]["triangulos"] = int(len(rc.indice(cat).lados))
    import tomllib
    ctx["version"] = tomllib.loads((RAIZ / "backend" / "pyproject.toml").read_text())["project"]["version"]
    ctx["hoy"] = FECHA_ENTREGA
    ctx["fecha_larga"] = fecha_larga(FECHA_ENTREGA)
    ctx["versiones"] = {n: v for n in ("django", "django-ninja", "uvicorn", "oracledb", "torch", "scikit-learn",
                                       "astropy", "numpy", "scipy", "pillow", "pygeomag", "weasyprint") if (v := _version(n))}
    pkg = carga_json(RAIZ / "frontend" / "package.json")
    deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
    ctx["versiones_web"] = {n: deps[n].lstrip("^~") for n in ("react", "react-router-dom", "vite", "typescript")
                            if n in deps}
    ctx["capturas"] = compuestas()
    from django.db.models import Count

    from sothix_web import models as m
    fotos = m.FotoEntrenamiento.objects
    ctx["fotos"] = dict(total=fotos.count(), revisadas=fotos.filter(revisada__isnull=False).count(),
                        revisadas_equipo=fotos.filter(revisada_por__isnull=False).count(),
                        por_fuente={r["fuente"]: r["n"] for r in fotos.values("fuente").annotate(n=Count("id"))},
                        por_conjunto={r["conjunto"]: r["n"] for r in fotos.values("conjunto").annotate(n=Count("id"))},
                        por_escena={r["escena"]: r["n"] for r in fotos.values("escena").annotate(n=Count("id"))})
    ctx["fichas"] = dict(total=m.Ficha.objects.count(), aprobadas=m.Ficha.objects.filter(aprobada=True).count())
    if examen:
        ctx["examen_autores"] = _examen_autores_repetidos(ctx["rec"], fotos.values_list("autor", flat=True))
    return ctx


def _lista_def(pares, clase="glos") -> str:
    """Lista de definiciones (término en negritas y su explicación) en lugar de una tabla de dos columnas."""
    items = "".join(f"<dt>{html.escape(str(t))}</dt><dd>{html.escape(str(d))}</dd>" for t, d in pares)
    return f'<dl class="{clase}">{items}</dl>'


def _lista_html(items, clase="") -> str:
    return f'<ul class="{clase}">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"


def _dic_lista(tb, ctx) -> str:
    """Diccionario de datos de una tabla: una ficha con la lista de sus columnas."""
    e = html.escape
    cols = []
    for c in ctx["esquema"][tb]["columnas"]:
        partes = [c["tipo"].lower()]
        if c["pk"]:
            partes.append("llave primaria")
        if c["fk"]:
            partes.append(f"llave foránea a {c['fk'][0]}")
        if c["unico"] and not c["pk"]:
            partes.append("única")
        if c["nulo"] and not c["pk"]:
            partes.append("opcional")
        cols.append(f'<code>{e(c["nombre"])}</code> <span class="meta">({e(", ".join(partes))})</span>. '
                    f'{e(ctx["desc"].get(tb, {}).get(c["nombre"], ""))}')
    extra = []
    for u in ctx["esquema"][tb]["unicas"]:
        extra.append(f'<li class="meta">Combinación única: {e(", ".join(u))}.</li>')
    return (f'<h3 class="ficha">Tabla {e(tb)} · {num(ctx["esquema"][tb]["filas"])} filas</h3>'
            f'<p class="desc-tabla">{e(ctx["desc"][tb]["_"])}</p>' + _lista_html(cols, "dd") +
            (f'<ul class="dd">{"".join(extra)}</ul>' if extra else ""))


def _api_grupos(api) -> str:
    """Rutas agrupadas por área, en listas cortas."""
    grupos: dict = {}
    for met, ruta, resumen, grupo in api:
        grupos.setdefault(grupo or "otros", []).append((met, ruta, resumen))
    out = []
    for g, rs in grupos.items():
        filas = "".join(f"<li><code>{m} {html.escape(r)}</code>: {html.escape(s)}{'' if s.endswith('?') else '.'}</li>" for m, r, s in rs)
        out.append(f'<li><strong>{html.escape(g.capitalize())}</strong><ul class="api-rutas">{filas}</ul></li>')
    return '<ul class="api">' + "".join(out) + "</ul>"


ARCHIVOS_PRUEBA = {
    "analisis": ("los 6 pasos y el análisis completo", "tests/test_analisis.py"),
    "reconocimiento": ("el reconocimiento de estrellas y la cámara", "tests/test_reconocimiento.py"),
    "cuerpos": ("la Luna, el Sol, los planetas y los focos", "tests/test_cuerpos.py"),
    "segmentacion": ("la separación del cielo y los modelos", "tests/test_segmentacion.py"),
    "explicacion": ("la explicación: que no invente y que se lea fácil", "tests/test_explicacion.py"),
    "recomendacion": ("lo que recomienda el sistema experto y por qué", "tests/test_recomendacion.py"),
    "fichas": ("las fichas y su revisión", "tests/test_fichas.py"),
    "api": ("la API, Oracle, las cuentas y el admin", "tests/test_api.py"),
    "despliegue": ("los archivos del servidor de AWS", "tests/test_despliegue.py"),
    "interfaz": ("la interfaz", "tests/test_interfaz.py y frontend/src/__tests__/"),
    "contraste": ("el contraste de colores", "tests/test_contraste.py"),
}


def _resumen_pruebas(casos) -> str:
    grupos: dict = {}
    for g, _c, r in casos:
        grupos.setdefault(g, [0, 0])
        grupos[g][0] += 1
        grupos[g][1] += 1 if str(r).lower().startswith("pas") else 0
    items = []
    for g, (n, ok) in sorted(grupos.items(), key=lambda kv: -kv[1][0]):
        nombre, archivo = ARCHIVOS_PRUEBA.get(g, (g.replace("_", " "), ""))
        items.append(f"<li><strong>{n}</strong> sobre {nombre} (<code>{archivo}</code>): {ok} pasan.</li>")
    return "<ul>" + "".join(items) + "</ul>"


def compuestas() -> dict:
    """Una figura por pantalla: modo oscuro, modo claro y celular lado a lado (recortadas a lo visible)."""
    from PIL import Image

    from docgen.capturas import PAGINAS, RECORTE
    salida = GEN / "capturas_compuestas"
    salida.mkdir(parents=True, exist_ok=True)
    out = {}
    for clave in PAGINAS:
        r = [GEN / "capturas" / f"{clave}_{m}.png" for m in ("oscuro", "claro", "movil")]
        if not all(p.exists() for p in r):
            continue
        a, b, c = (Image.open(p).convert("RGB") for p in r)
        y, yc = RECORTE.get(clave, (0, 0))
        a, b = a.crop((0, y, 1360, y + 1000)), b.crop((0, y, 1360, y + 1000))
        c = c.crop((0, yc, 390, yc + 1000))
        h = 560
        a2, b2 = a.resize((int(1360 * h / 1000), h)), b.resize((int(1360 * h / 1000), h))
        c2 = c.resize((int(390 * h / 1000), h))
        lienzo = Image.new("RGB", (a2.width + b2.width + c2.width + 40, h), "white")
        x = 0
        for im in (a2, b2, c2):
            lienzo.paste(im, (x, 0))
            x += im.width + 20
        p = salida / f"{clave}.png"
        lienzo.save(p)
        out[clave] = str(p)
    return out


def _filas_modelos(seg: dict) -> list[list]:
    from sothix.services.ia.segmentacion import NOMBRES
    filas = []
    for t, m in seg.get("modelos", {}).items():
        filas.append([NOMBRES[t] + (" (activo)" if t == seg["activo"] else ""), pct(m["exactitud"]), f"{m['iou']:.3f}",
                      pct(m["precision"]), pct(m["sensibilidad"]),
                      pct(m["en_entrenamiento"]["exactitud"]) if t != "regla" else "—",
                      f"{m['segundos_entrenar']:.0f} s" if t != "regla" else "—", f"{m['segundos_por_foto']:.2f} s"])
    return filas


def _filas_validacion(seg: dict) -> list[list]:
    from sothix.services.ia.segmentacion import NOMBRES
    return [[NOMBRES[t] + (" (elegido)" if t == seg["activo"] else "")] + [pct(v) for v in m["validacion"]["vueltas"]]
            + [pct(m["validacion"]["exactitud"])] for t, m in seg.get("modelos", {}).items()]


ESCENAS = {"arboles": "Árboles", "despejado": "Despejado", "edificios": "Edificios", "nubes": "Nubes",
           "techo": "Techos", "otra": "Otra"}


def _filas_escenas(seg: dict) -> list[list]:
    from sothix.services.ia.segmentacion import NOMBRES
    filas = []
    for esc in seg.get("escenas_prueba", []):
        fila = [ESCENAS.get(esc, esc), seg["modelos"][seg["activo"]]["por_escena"][esc]["fotos"]]
        fila += [pct(m["por_escena"][esc]["exactitud"]) for m in seg["modelos"].values()]
        filas.append(fila)
    return filas, ["Escena", "Fotos"] + [NOMBRES[t] for t in seg.get("modelos", {})]


def _filas_rec(rec: dict) -> list[list]:
    nombres = {"simulados": "Cielos simulados, a ciegas", "con_brujula": "Los mismos, con brújula (error de 5 a 20°)",
               "con_techos": "Dibujados con techo y foco (pasos 2, 3 y 4)"}
    filas = []
    for clave, nombre in nombres.items():
        r = rec.get(clave)
        if not r:
            continue
        filas.append([nombre, r["casos"], pct(r["tasa"]), pct(r["tasa_10"]) if r["tasa_10"] is not None else "—",
                      r["equivocados"], f"{r['error_px_medio']:.2f}" if r["error_px_medio"] is not None else "—"])
    return filas


def _filas_por_estrellas(rec: dict) -> list[list]:
    filas = []
    for g in rec.get("simulados", {}).get("por_estrellas", []):
        rango = f"{g['desde']} a {g['hasta']}" if g["hasta"] else f"{g['desde']} o más"
        filas.append([rango, g["casos"], pct(g["tasa"])])
    return filas


def _filas_examen(rec: dict) -> list[list]:
    """El examen con fotos nuevas, por grupo. Solo se cuentan como equivocadas las que se comprobaron y no eran."""
    nombres = {"celular": "Aptas, tomadas con celular", "camara": "Aptas, tomadas con cámara",
               "aptas": "Todas las aptas", "no_aptas": "No aptas (se esperaba «no pude reconocer»)"}
    ex = rec["examen"]
    return [[nombre, ex[k]["fotos"], f"{ex[k]['reconocidas']} ({pct(ex[k]['reconocidas'] / ex[k]['fotos'], 0)})",
             ex[k]["equivocadas"]] for k, nombre in nombres.items() if ex[k]["fotos"]]


def _examen_no_reconocidas(rec: dict) -> str:
    """Qué tenían las fotos aptas que no se reconocieron (la nota se escribió al clasificarlas)."""
    faltan = [f for f in rec["examen"]["lista"] if f["apta"] and not f["reconocida"]]
    if not faltan:
        return "Se reconocieron todas las aptas."
    return "Las aptas que no se reconocieron: " + "; ".join(
        f"`{f['archivo']}` ({f['nota'][0].lower() + f['nota'][1:]})" for f in faltan) + "."


def _filas_luna(rec: dict) -> list[list]:
    """El examen de la Luna: cada foto se analizó dos veces, con más o menos datos."""
    x = rec["luna"]["examen"]
    return [[nombre, f"{x[k]['reconocidas']} de {x['lunas']}", f"{x[k]['focos_parece']} de {x['focos']}",
             f"{x[k]['focos_seguro']} de {x['focos']}"]
            for k, nombre in (("solo_foto", "Solo la foto"), ("con_fecha", "También la fecha y el lugar"))]


def _luna_fallas(rec: dict) -> str:
    """Qué tenían las fotos del examen de la Luna en las que falló sin saber nada más (la nota describe la foto, y se
    escribió después de medir), y en cuáles se dio cuenta de que la fecha de la prueba no era la suya."""
    notas = {f["archivo"]: f for f in carga_json(RAIZ / "tests" / "fotos" / "luna" / "luna.json", [])}
    examen = [f for f in rec["luna"]["lista"] if f["grupo"] == "examen"]

    def cuales(clase, fallo):
        return "; ".join(f"`{f['archivo']}` ({notas[f['archivo']]['nota']})" for f in examen
                         if notas[f["archivo"]]["clase"] == clase and fallo(f["solo_foto"]))
    no_vio = cuales("luna", lambda r: not r["en_su_lugar"])
    confundio = cuales("foco", lambda r: r["respuesta"] is not None)
    otra_noche = ", ".join(f"`{f['archivo']}`" for f in examen if f["con_fecha"]["respuesta"] == "no cuadra")
    return (f"Con solo la foto no encontró la Luna en: {no_vio}. " if no_vio else "") + \
        (f"Los focos que tomó por ella: {confundio}." if confundio else "") + \
        (f"\n\nLa fecha y el lugar de la segunda fila son los de la prueba, no los de cada foto. En {otra_noche} el sistema "
         "reconoció las estrellas y con ellas lo notó: respondió «La fecha o el lugar no cuadran con la foto». Es lo "
         "correcto, aunque aquí cuenta como que no la encontró." if otra_noche else "")


def _filas_sol(rec: dict, primero: dict) -> list[list]:
    """Los dos exámenes del Sol. El primero fue con reglas escritas a mano y con otras 40 fotos."""
    return [[nombre, f"{x[k]['reconocidos']} de {x['soles']}", f"{x[k]['otras_parece']} de {x['otras']}",
             f"{x[k]['otras_seguro']} de {x['otras']}"]
            for nombre, x, k in (("Primer examen, con reglas escritas a mano", primero, "solo_foto"),
                                 ("Segundo examen, con las tres redes", rec["sol"], "solo_foto"),
                                 ("Las mismas fotos, sin los datos de la cámara", rec["sol"], "sin_datos"),
                                 ("Las mismas fotos, con una fecha y un lugar de prueba", rec["sol"], "con_fecha"))]


def _sol_fallas(rec: dict) -> str:
    """Qué tenían las fotos del segundo examen del Sol en las que falló con la foto como la guardó la cámara. La nota
    describe la foto y se escribió después de medir."""
    notas = {f["archivo"]: f.get("nota", "") for f in carga_json(RAIZ / "tests" / "fotos" / "sol" / "examen.json", [])}

    def cuales(clase, fallo):
        return "; ".join(f"`{f['archivo']}` ({notas[f['archivo']]})" for f in rec["sol"]["lista"]
                         if f["clase"] == clase and fallo(f["solo_foto"]))
    no_vio = cuales("sol", lambda r: not r["en_su_lugar"])
    confundio = cuales("otra", lambda r: r["respuesta"] is not None)
    return (f"No encontró el Sol en: {no_vio}. " if no_vio else "Lo encontró en todas las fotos donde sale. ") + \
        (f"Dijo «Parece el Sol», sin que saliera, en: {confundio}." if confundio else "")


def _filas_cortes(sol: dict) -> list[list]:
    """Qué pasa con cada corte en la validación cruzada: de esta tabla salieron los dos que usa el sistema."""
    usos = {sol["parece"]: " (el de «Parece»)", sol["mucho"]: " (el de «Casi seguro»)"}
    return [[f"{t['corte']:.2f}{usos.get(t['corte'], '')}", f"{t['encontrados']} de {sol['soles_de_dia']}",
             f"{t['falsas']} de {sol['otras_de_dia']}"]
            for t in sol["tabla"] if t["corte"] in usos or round(100 * t["corte"]) % 20 == 0]


def _examen_autores_repetidos(rec: dict, autores) -> dict:
    """Las fotos aptas del examen cuyo autor también tiene fotos en el conjunto del paso 2, y el resultado sin ellas."""
    def llave(autor: str) -> str:
        return re.sub(r"\W+", "", (autor or "").lower())
    conocidos = {llave(a) for a in autores}
    ficha = carga_json(RAIZ / "tests" / "fotos" / "examen" / "examen.json", [])
    repetidas = {f["archivo"] for f in ficha if llave(f["autor"]) in conocidos}
    aptas = [f for f in rec["examen"]["lista"] if f["apta"]]
    resto = [f for f in aptas if f["archivo"] not in repetidas]
    return dict(repetidas=len(aptas) - len(resto), fotos=len(resto), reconocidas=sum(f["reconocida"] for f in resto))


def _examen_no_aptas(rec: dict) -> str:
    """Las que se dejaron para ver qué responde el sistema y que aun así se reconocieron."""
    ex = rec["examen"]
    si = [f for f in ex["lista"] if not f["apta"] and f["reconocida"]]
    if not si:
        return f"De las {ex['no_aptas']['fotos']} no aptas no se reconoció ninguna, como se esperaba."
    cuales = "; ".join(f"`{f['archivo']}` ({f['nota'][0].lower() + f['nota'][1:]})" for f in si)
    bien = ""
    if not ex["no_aptas"]["equivocadas"]:
        bien = " En todas, la orientación es la correcta."
        if any("ojo de pez" in f["nota"].lower() for f in si):
            bien += (" En la del lente ojo de pez, las líneas caen sobre las estrellas en el centro y se van separando hacia "
                     "las orillas, porque ese lente deforma la imagen más de lo que el paso 4 sabe corregir.")
    return (f"De las {ex['no_aptas']['fotos']} no aptas, el sistema respondió «no pude reconocer» en "
            f"{ex['no_aptas']['fotos'] - len(si)} y reconoció {len(si)}: {cuales}.{bien}")


def construir(salida: Path) -> dict:
    from docgen import graficas
    est = Estado()
    ctx = contexto()
    dibujos = graficas.todas()

    def grafica(nombre: str, titulo: str, ancho: str = "100%") -> str:
        return est.figura(str(dibujos[nombre]), titulo, ancho, "9cm") if nombre in dibujos else ""
    env = Environment(loader=FileSystemLoader(Path(__file__).parent / "contenido"), undefined=StrictUndefined,
                      autoescape=False, trim_blocks=True, lstrip_blocks=True)
    filas_esc, enc_esc = _filas_escenas(ctx["seg"]) if ctx["seg"] else ([], [])
    env.globals.update(
        filas_req=lambda tipo: [[r["id"], r["texto"], r["prioridad"], r["objetivo"], r["verificacion"]]
                                for r in ctx["req"] if r["tipo"] == tipo],
        filas_hu=lambda: [[r["historia"]["id"], r["id"], r["historia"]["texto"], " ".join(r["historia"]["criterios"])]
                          for r in ctx["req"] if r.get("historia")],
        fichas_cu=lambda: "".join(
            f'<h3 class="ficha">{html.escape(c["id"])} · {html.escape(c["nombre"])}</h3><ul class="dd">'
            f'<li><strong>Actor:</strong> {html.escape(c["actor"])}. <strong>Antes:</strong> {html.escape(c["pre"])}</li>'
            f'<li><strong>Flujo:</strong> ' + " ".join(f"({i}) {html.escape(x)}" for i, x in enumerate(c["flujo"], 1)) +
            f'</li><li><strong>Si algo falla:</strong> {html.escape(c["alterno"])}</li>'
            f'<li><strong>Después:</strong> {html.escape(c["post"])}</li></ul>' for c in ctx["cu"]),
        filas_obj=lambda: [[o["id"], "" if n else o["titulo"], meta, medido,
                            {True: "Cumple", False: "No cumple", None: "Pendiente"}[cumple]]
                           for o in ctx["obj"]["especificos"]
                           for n, (meta, (medido, cumple)) in enumerate(zip(o["metas"], ctx["logros"][o["id"]], strict=True))],
        filas_ind=lambda: [[tb, i["nombre"], ", ".join(i["columnas"]), "Único" if i["unico"] else "No único"]
                           for tb, v in ctx["esquema"].items() for i in v["indices"]],
        filas_tablas=lambda: [[g, tb, ctx["desc"][tb]["_"], num(ctx["esquema"][tb]["filas"])]
                              for g, tbs in GRUPOS.items() for tb in tbs],
        filas_modelos=lambda: _filas_modelos(ctx["seg"]), filas_escenas=lambda: filas_esc, enc_escenas=enc_esc,
        filas_validacion=lambda: _filas_validacion(ctx["seg"]), grafica=grafica,
        enc_validacion=["Modelo"] + [f"Vuelta {k}" for k in range(1, ctx["seg"].get("partes_validacion", 0) + 1)] + ["Promedio"],
        examen_no_aptas=lambda: _examen_no_aptas(ctx["rec"]),
        filas_rec=lambda: _filas_rec(ctx["rec"]), filas_por_estrellas=lambda: _filas_por_estrellas(ctx["rec"]),
        filas_examen=lambda: _filas_examen(ctx["rec"]), examen_no_reconocidas=lambda: _examen_no_reconocidas(ctx["rec"]),
        filas_luna=lambda: _filas_luna(ctx["rec"]), luna_fallas=lambda: _luna_fallas(ctx["rec"]),
        filas_sol=lambda: _filas_sol(ctx["rec"], ctx["sol"]["primero"]), filas_cortes=lambda: _filas_cortes(ctx["sol"]),
        sol_fallas=lambda: _sol_fallas(ctx["rec"]),
        filas_tokens=lambda: [[k, _tokens()["oscuro"].get(k, ""), _tokens()["claro"].get(k, "")]
                              for k in _tokens()["oscuro"]
                              if k in ("bg", "surface", "border", "text", "text-muted", "accent", "ok", "warn", "bad")],
        filas_contraste=lambda: [min((f for f in contraste_filas() if f[0] == modo and f[1] == tinta),
                                     key=lambda f: float(f[3].split(":")[0]))
                                 for modo in ("oscuro", "claro") for tinta in ("text", "text-muted", "accent", "ok",
                                                                                "warn", "bad")],
        filas_glosario=lambda: [[g["t"], g["d"]] for g in ctx["glosario"]],
        filas_versiones=lambda: [[k, v] for k, v in {**ctx["versiones"], **ctx["versiones_web"]}.items()],
        figura_ruta=lambda ruta, titulo, ancho="100%", alto="12cm": est.figura(str(ruta), titulo, ancho, alto),
        paso_img=lambda n, titulo, ancho="7.2cm", alto="10.5cm": est.figura(str(GEN / "pasos" / f"paso{n}.jpg"),
                                                                           titulo, ancho, alto),
        captura=lambda clave, titulo: est.figura(ctx["capturas"][clave], titulo, "100%", "9cm")
        if clave in ctx["capturas"] else "",
        nota=lambda t, titulo="Nota": f'<div class="nota"><strong>{titulo}</strong>{t}</div>',
        advertencia=lambda t, titulo="Advertencia": f'<div class="advertencia"><strong>{titulo}</strong>{t}</div>',
        clave=lambda t, titulo="En resumen": f'<div class="clave"><strong>{titulo}</strong>{t}</div>',
        lista_def=_lista_def, lista_html=_lista_html, api_grupos=lambda: _api_grupos(ctx["api"]),
        dic_lista=lambda tb: _dic_lista(tb, ctx), resumen_pruebas=lambda: _resumen_pruebas(ctx["pruebas"]["casos"]),
        figura=est.figura, tabla=est.tabla, pct=pct, num=num, e=html.escape,
        sig_fig=est.siguiente_figura, sig_tab=est.siguiente_tabla,
        logo_sothix=lambda: imagen_inline(RAIZ / "docs/insumos/logos/sothix_logo_modo_dia.png", "6cm"))
    capitulos = sorted((Path(__file__).parent / "contenido").glob("[0-9][0-9]_*.md"))
    md_it = MarkdownIt("commonmark", {"html": True}).enable("table")
    # Una línea en blanco después de cada bloque HTML (figuras, fichas): si no, Markdown pega el párrafo siguiente al
    # bloque y lo deja sin interpretar («**negritas**» y «## títulos» literales).
    # Lo mismo con un párrafo que empieza en negritas o cursivas después de un {% endif %}, que se come el salto de línea.
    def separa(t):
        t = re.sub(r"(</div>|</figure>|</ul>|</dl>|</p>)\n(?!\n)", r"\1\n\n", t)
        return re.sub(r"(?<!\n)\n(?=\*{1,2}[A-ZÁÉÍÓÚ¿])", "\n\n", t)
    cuerpo_html = "\n".join(md_it.render(separa(env.get_template(c.name).render(**ctx))) for c in capitulos)
    cuerpo_html = re.sub(r"10\^(\d+(?:\.\d+)?)", r"10<sup>\1</sup>", cuerpo_html)
    # Números de capítulo y sección, e ids para el índice.
    indice, n, c1, c2, anexo = [], 0, 0, 0, 0

    def pon_id(m):
        nonlocal n, c1, c2, anexo
        n += 1
        nivel, contenido = int(m.group(1)), m.group(2)
        texto = re.sub("<.*?>", "", contenido)
        if nivel == 1 and texto.startswith("Anexo"):
            anexo, c2 = anexo + 1, 0
            num_ = f"Anexo {chr(64 + anexo)}."
            contenido = re.sub(r"^Anexo\s*", "", contenido)
            cls = ' class="anexo"'
        elif nivel == 1:
            c1, c2 = c1 + 1, 0
            num_, cls = f"{c1}.", ""
        else:
            c2 += 1
            num_, cls = (f"{chr(64 + anexo)}.{c2}" if anexo else f"{c1}.{c2}"), ""
        indice.append((nivel, n, f"{num_} {re.sub('<.*?>', '', contenido)}"))
        return f'<h{nivel} id="t{n}"{cls}><span class="num">{num_}</span> {contenido}</h{nivel}>'
    cuerpo_html = re.sub(r"<h([12])>(.*?)</h\1>", pon_id, cuerpo_html)
    toc = "".join(f'<li class="n{n1}"><a href="#t{k}">{html.escape(t)}</a></li>' for n1, k, t in indice if n1 <= 2)
    portada = env.get_template("portada.html").render(
        **ctx, logo_tecnm=imagen_inline(RAIZ / "docs/insumos/logos/logo_tecnm.png", "5.2cm"),
        logo_tesh=imagen_inline(RAIZ / "docs/insumos/logos/logo_tesh.png", "4.4cm"))
    html_final = f"""<!doctype html><html lang="es-MX"><head><meta charset="utf-8">
<title>SothiX · Documentación técnica del sistema</title><style>{css()}</style></head><body>{portada}
<section class="prelim"><h1 class="sin">Contenido</h1><ol class="toc">{toc}</ol></section>
<main>{cuerpo_html}</main></body></html>"""
    salida.parent.mkdir(parents=True, exist_ok=True)
    (GEN / "documento.html").write_text(html_final, encoding="utf-8")
    doc = HTML(string=html_final, base_url=str(RAIZ)).render()
    doc.write_pdf(str(salida))
    return dict(paginas=len(doc.pages), ilustraciones=len(est.fig), tablas=len(est.tab))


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


def css() -> str:
    f = RAIZ / "docs" / "fuentes" / "fonts"
    faces = "".join(
        f'@font-face{{font-family:"Inter";src:url("file://{f}/inter-latin-{w}-{st}.woff");font-weight:{w};font-style:{st};}}'
        for w in (400, 600, 700) for st in ("normal", "italic"))
    return faces + """
@page { size: letter; margin: 2.4cm 2.1cm 2.2cm 2.1cm;
  @top-left { content: ""; width: 3.2cm; background: url("file://RAIZ_/docs/insumos/logos/logo_tesh.png") left center / contain no-repeat; }
  @top-center { content: "SothiX · Documentación técnica del sistema"; font: 8pt "Inter"; color: #6b7280; }
  @top-right { content: ""; width: 3.6cm; background: url("file://RAIZ_/docs/insumos/logos/logo_tecnm.png") right center / contain no-repeat; }
  @bottom-right { content: "Página " counter(page) " de " counter(pages); font: 8pt "Inter"; color: #6b7280; }
  @bottom-left { content: "TESH · Ingeniería en Sistemas Computacionales"; font: 8pt "Inter"; color: #9ca3af; } }
@page :first { @top-left { content: none; } @top-center { content: none; } @top-right { content: none; } @bottom-right { content: none; } @bottom-left { content: none; } }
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
table { width: 100%; margin: .5em 0 .9em; border-collapse: collapse; font-size: 8.6pt; line-height: 1.3; hyphens: manual; }
th, td { border-bottom: .5pt solid #d1d5db; padding: 3.5pt 5pt; vertical-align: top; text-align: left; overflow-wrap: break-word; }
.tabla table { margin: 0; break-inside: auto; } .traz td:nth-child(5), .traz td:nth-child(6) { overflow-wrap: anywhere; }
.traz table { font-size: 6.8pt; } .traz td, .traz th { padding: 1.8pt 3pt; }
sup, sub { font-size: .75em; line-height: 0; }
thead th code { background: none; color: inherit; padding: 0; }
thead th { background: #0b2a4a; color: #fff; font-weight: 600; border-bottom: none; }
tbody tr:nth-child(even) td { background: #f5f7fa; }
th { hyphens: none; } thead { display: table-header-group; } tr { break-inside: avoid; }
.ids td:first-child, .ids th:first-child { white-space: nowrap; }
.req td:nth-child(3), .req th:nth-child(3) { white-space: nowrap; }
.traz td:nth-child(-n+4), .traz th:nth-child(-n+4) { white-space: nowrap; }
.pie { break-before: avoid; }
table { break-after: avoid-page; break-inside: avoid; }
code { font: 8.6pt "DejaVu Sans Mono", monospace; background: #f3f4f6; padding: 0 2pt; border-radius: 2pt; hyphens: none; }
pre { font: 8pt/1.35 "DejaVu Sans Mono", monospace; background: #0f172a; color: #e5e7eb; padding: 8pt 10pt; white-space: pre-wrap;
      border-radius: 4pt; break-inside: avoid; }
pre code { background: none; color: inherit; padding: 0; }
.nota, .advertencia, .clave { border-radius: 4pt; padding: 7pt 10pt; margin: .7em 0; font-size: 9.2pt; break-inside: avoid; }
.nota { background: #eef5fc; border-left: 3pt solid #0a5c9e; }
.advertencia { background: #fff7e6; border-left: 3pt solid #b45309; }
.clave { background: #f0fdf4; border-left: 3pt solid #15803d; }
.nota strong:first-child, .advertencia strong:first-child, .clave strong:first-child { display: block; margin-bottom: 2pt; }
.prelim h1 { border-bottom: 2pt solid #0a5c9e; }
ol.toc { list-style: none; padding: 0; margin: 0; font-size: 9.2pt; line-height: 1.42; }
ol.toc li a { color: inherit; text-decoration: none; }
ol.toc li a::after { content: leader('.') target-counter(attr(href), page); color: #6b7280; }
ol.toc li.n1 { font-weight: 600; margin-top: 3pt; } ol.toc li.n2 { padding-left: 1.4em; }
.portada { page-break-after: always; height: 23cm; display: flex; flex-direction: column; }
.portada .logos { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1.6cm; }
.portada .inst { font-size: 11pt; color: #374151; line-height: 1.5; }
.portada .titulo { margin-top: 2.2cm; border-left: 5pt solid #0a5c9e; padding-left: 14pt; }
.portada .titulo h2 { font-size: 34pt; margin: 0; color: #0b2a4a; letter-spacing: -.02em; }
.portada .titulo p { font-size: 13pt; color: #374151; margin: .3em 0 0; }
.portada .tipo { margin-top: .6cm; font-size: 10pt; text-transform: uppercase; letter-spacing: .12em; color: #0a5c9e; font-weight: 600; }
.portada table { margin-top: 5.5cm; font-size: 10pt; width: 100%; }
.portada td, .portada th { border: none; padding: 2.5pt 0; background: none !important; }
.portada th { color: #6b7280; font-weight: 400; width: 30%; }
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
ul.api > li { margin: .3em 0 .5em; line-height: 1.45; }
ul.api-rutas { list-style: none; padding-left: 1em; margin: .1em 0 .3em; }
p.desc-tabla { font-size: 9pt; margin: .1em 0 .3em; color: #374151; }
.pasos { text-align: center; }
.pasos figure { display: inline-block; width: 48%; vertical-align: top; margin: .4em .5%; }
.obj td:nth-child(5) { white-space: nowrap; font-weight: 600; }
ul.cols { columns: 2; column-gap: 1cm; }
ul.cols li { break-inside: avoid; margin: .15em 0; }
""".replace("RAIZ_", str(RAIZ))


if __name__ == "__main__":
    print(construir(RAIZ / "Entrega_SothiX" / "Documentacion_SothiX.pdf"))
