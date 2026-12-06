"""Genera todos los diagramas. El ER sale de Oracle; el resto, de definiciones en este archivo."""
from __future__ import annotations

import json
from pathlib import Path

from docgen.dibujo import caja, flecha, guardar, lienzo, secuencia
from sothix.esquema import esquema_db

GEN = Path(__file__).resolve().parents[2] / "docs" / "generado"


def c4_contexto():
    fig, ax = lienzo(6, 3.8, "C4 nivel 1 · Contexto del sistema")
    u = caja(ax, 1, 40, 20, 18, "Revisor humano (astrónomo o estudiante)", "persona")
    s = caja(ax, 40, 36, 24, 26, "SothiX: filtra, clasifica y prioriza alertas", "sistema")
    a = caja(ax, 79, 62, 20, 16, "ALeRCE: broker de alertas ZTF", "externo")
    z = caja(ax, 79, 24, 20, 16, "Observatorios de México (coordenadas públicas)", "externo")
    sv = caja(ax, 40, 6, 24, 14, "SkyView (NASA): imágenes del cielo", "externo", tam=6)
    flecha(ax, u, s, "revisa candidatos y plan", ancho=14); flecha(ax, a, s, "alertas, curvas y recortes (HTTPS)", ancho=14)
    flecha(ax, s, z, "calcula visibilidad", ancho=14)
    flecha(ax, sv, s, "recortes DSS2", ancho=14)
    ax.text(50, 92, "Los candidatos no se envían a catálogos oficiales (TNS, MPC).", ha="center", fontsize=6, style="italic")
    guardar(fig, "c4_contexto")


def c4_contenedores():
    fig, ax = lienzo(6, 4.2, "C4 nivel 2 · Contenedores")
    nav = caja(ax, 3, 42, 18, 14, "Interfaz web", "contenedor", sub="React + TypeScript")
    api = caja(ax, 30, 42, 20, 14, "API REST", "contenedor", sub="FastAPI, Python")
    ml = caja(ax, 30, 12, 20, 14, "Modelos y agente", "contenedor", sub="PyTorch, scikit-learn")
    ing = caja(ax, 60, 12, 18, 14, "Ingesta", "contenedor", sub="httpx, Python")
    db = caja(ax, 60, 42, 22, 14, "Base de datos Oracle", "datos", sub="contenedor Docker")
    al = caja(ax, 82, 12, 16, 14, "ALeRCE", "externo", tam=6)
    u = caja(ax, 3, 70, 18, 10, "Revisor", "persona")
    flecha(ax, u, nav); flecha(ax, nav, api, "JSON/HTTP"); flecha(ax, api, db, "SQL (oracledb)")
    flecha(ax, api, ml, "inferencia"); flecha(ax, ml, db, "lee y escribe"); flecha(ax, ing, db, "inserta")
    flecha(ax, ing, al, "consulta") 
    guardar(fig, "c4_contenedores")


def c4_componentes():
    fig, ax = lienzo(6, 4.4, "C4 nivel 3 · Componentes del backend")
    r = caja(ax, 3, 62, 22, 12, "Rutas REST (api.py)", "componente")
    p = caja(ax, 36, 62, 24, 12, "Pipeline (pipeline.py)", "componente")
    m = caja(ax, 70, 62, 26, 12, "Motor de reglas, Bayes y difusa (agente/motor.py)", "acento")
    pl = caja(ax, 70, 38, 26, 12, "Planificador de observación (agente/planificador.py)", "acento")
    v = caja(ax, 3, 36, 22, 12, "Visión: CNN y Grad-CAM (vision.py)", "componente")
    c = caja(ax, 36, 36, 24, 12, "Curvas y anomalías (curvas.py)", "componente")
    d = caja(ax, 36, 10, 24, 12, "Acceso a datos (datos.py, models.py, db.py)", "datos")
    i = caja(ax, 3, 10, 22, 12, "Ingesta (ingest.py)", "componente")
    voc = caja(ax, 70, 14, 26, 10, "Vocabulario claro (vocabulario.yaml)", "componente", tam=6)
    seg = caja(ax, 3, 84, 22, 10, "Sesión y revisión (seguridad.py)", "componente", tam=6)
    viv = caja(ax, 36, 84, 26, 10, "En vivo: bitácora y SSE (vivo.py, eventos.py)", "acento", tam=5.6)
    cie = caja(ax, 70, 84, 26, 10, "Imágenes del cielo (cielo.py)", "componente", tam=6)
    con = caja(ax, 70, 1, 26, 10, "Agente conversacional (agente/conversacion.py)", "acento", tam=5.6)
    for a_, b_ in ((r, p), (p, m), (p, pl), (p, v), (p, c), (v, d), (c, d), (i, d), (r, d), (r, voc), (r, seg), (m, voc), (r, viv), (viv, i), (r, cie), (r, con), (con, m), (con, d)):
        flecha(ax, a_, b_, curva={(id(r), id(d)): -0.25, (id(viv), id(i)): 0.2}.get((id(a_), id(b_)), 0.0))
    guardar(fig, "c4_componentes")


def despliegue():
    fig, ax = lienzo(6, 3.8, "Diagrama de despliegue")
    ax.add_patch(__import__("matplotlib").patches.Rectangle((2, 8), 70, 70, fc="#f9fafb", ec="#6b7280", lw=1))
    ax.text(4, 75, "«device» Computadora del alumno (Debian)", fontsize=6.4, fontweight="bold")
    n = caja(ax, 6, 52, 18, 14, "Navegador", "externo")
    w = caja(ax, 30, 52, 18, 14, "Vite / sitio estático :5173", "contenedor", tam=6)
    a = caja(ax, 30, 26, 18, 14, "Uvicorn + FastAPI :8000", "contenedor", tam=6)
    dk = caja(ax, 52, 26, 18, 14, "«container» oracle23c :1521", "datos", tam=6)
    ax.add_patch(__import__("matplotlib").patches.Rectangle((76, 38), 22, 30, fc="#f9fafb", ec="#6b7280", lw=1))
    ax.text(78, 65, "«node» Internet", fontsize=6.4, fontweight="bold")
    al = caja(ax, 79, 44, 16, 14, "api.alerce.online", "externo", tam=6)
    flecha(ax, n, w, "HTTP"); flecha(ax, w, a, "proxy /api"); flecha(ax, a, dk, "SQL"); flecha(ax, a, al, "HTTPS", curva=-0.2)
    guardar(fig, "despliegue")


def casos_uso():
    fig, ax = lienzo(6, 6.2, "Casos de uso")
    ax.add_patch(__import__("matplotlib").patches.Rectangle((30, 2), 66, 93, fc="white", ec="#374151", lw=1))
    ax.text(63, 92.5, "Sistema SothiX", ha="center", fontsize=7, fontweight="bold")
    rev = caja(ax, 2, 58, 22, 9, "Revisor humano", "persona")
    ses = caja(ax, 2, 34, 22, 9, "Revisor con sesión", "persona")
    vis = caja(ax, 2, 18, 22, 8, "Visitante", "persona")
    ope = caja(ax, 2, 4, 22, 8, "Operador (técnico)", "persona")
    casos = [("CU-01 Ver el panel de la noche", rev), ("CU-02 Revisar un candidato", rev), ("CU-03 Consultar el plan de observación", rev),
             ("CU-04 Consultar modelos y métricas", rev), ("CU-07 Recorrer «Cómo piensa SothiX»", rev), ("CU-08 Explorar el mapa del cielo", rev),
             ("CU-10 Centro de control en vivo", rev), ("CU-11 Explorador y cielo de esta noche", rev), ("CU-05 Marcar revisado o descartado", ses),
             ("CU-09 Jugar el reto «¿Humano o IA?»", vis), ("CU-12 Galería de agujeros negros", vis), ("CU-13 Pregúntale a SothiX", vis), ("CU-06 Ingerir muestra de ALeRCE", ope)]
    for k, (t, actor) in enumerate(casos):
        c = caja(ax, 40, 88 - k * 6.75, 48, 4.9, t, "acento" if actor is rev else "contenedor", tam=6.1)
        flecha(ax, actor, c, estilo="-")
    guardar(fig, "casos_uso")


def sec_flujo():
    secuencia("secuencia_flujo", "Secuencia: de la alerta al plan de la noche",
              ["Operador", "Ingesta", "ALeRCE", "Oracle", "Modelos", "Agente", "Planificador"],
              [(0, 1, "make ingest"), (1, 2, "objetos, curvas, recortes"), (2, 1, "datos públicos"),
               (1, 3, "guarda objetos y recortes"), (0, 4, "make entrenar"), (4, 3, "lee datos; guarda métricas"),
               (0, 5, "make candidatos"), (5, 3, "predicciones"), (5, 5, "reglas + Bayes + difusa"),
               (5, 6, "candidatos y utilidades"), (6, 6, "búsqueda con restricciones"), (6, 3, "guarda el plan")])


def sec_revision():
    secuencia("secuencia_revision", "Secuencia: revisión de un candidato",
              ["Revisor", "Interfaz", "API", "Oracle"],
              [(0, 1, "abre el panel"), (1, 2, "GET /candidatos"), (2, 3, "SELECT priorizados"), (3, 2, "filas"),
               (2, 1, "JSON"), (0, 1, "elige un candidato"), (1, 2, "GET /candidatos/{id}"),
               (2, 3, "curva, modelos, razonamiento"), (1, 2, "GET recorte .png"), (1, 0, "imágenes, curva y traza")])


def sec_vivo():
    secuencia("secuencia_vivo", "Secuencia: ingesta en vivo y actualización de la interfaz",
              ["Persona", "Interfaz", "API", "ALeRCE", "Modelos y agente", "Oracle"],
              [(0, 1, "«Ingerir más ahora»"), (1, 2, "POST /vivo/ingerir"), (2, 2, "candado + 1 por minuto"),
               (2, 3, "objetos recientes (con pausa)"), (3, 2, "detecciones, recortes, clases"), (2, 5, "guarda + evento"),
               (2, 4, "red neuronal, curvas, agente"), (4, 5, "predicción y candidato + evento"),
               (1, 2, "GET /vivo/eventos (SSE)"), (2, 5, "lee bitácora cada 1 s"), (2, 1, "eventos en vivo"), (1, 0, "contador y punto nuevo")])


def sec_pregunta():
    secuencia("secuencia_pregunta", "Secuencia: «Pregúntale a SothiX»",
              ["Persona", "Interfaz", "API", "Agente conversacional", "Oracle"],
              [(0, 1, "escribe la pregunta"), (1, 2, "POST /preguntar"), (2, 3, "interpretar"), (3, 3, "normaliza + Bayes ingenuo"),
               (3, 3, "reglas: objeto, contexto, observatorio"), (3, 4, "consulta candidatos, plan o modelos"), (4, 3, "datos"),
               (3, 4, "guarda pregunta, respuesta, fuentes y traza"), (2, 1, "respuesta + fuentes + traza"), (1, 0, "«De dónde sale» y «por qué»")])


def actividad():
    fig, ax = lienzo(6, 3.0, "Actividad: canalización de datos")
    pasos = ["Ingerir alertas", "Etiquetar y partir\n(train/val/test)", "Entrenar visión\ny curvas", "Evaluar contra\nmodelo base",
             "Agente: reglas,\nBayes, difusa", "Plan con\nrestricciones", "Revisión humana"]
    xs = [2 + k * 13.6 for k in range(len(pasos))]
    cajas = [caja(ax, x, 50 if k % 2 == 0 else 14, 12.4, 26, t, "acento" if k in (4, 5) else "componente", tam=5.6)
             for k, (x, t) in enumerate(zip(xs, pasos, strict=True))]
    for a_, b_ in zip(cajas, cajas[1:], strict=False):
        flecha(ax, a_, b_)
    ax.text(50, 88, "● inicio  →  ...  →  revisión humana ◉ fin", ha="center", fontsize=6)
    guardar(fig, "actividad")


def estados():
    fig, ax = lienzo(6, 3.0, "Estados de un candidato")
    ini = caja(ax, 2, 40, 18, 18, "evaluado por el agente", "neutro", tam=6.2)
    pen = caja(ax, 38, 40, 18, 18, "pendiente", "acento")
    rev = caja(ax, 76, 66, 20, 16, "revisado", "contenedor")
    des = caja(ax, 76, 12, 20, 16, "descartado", "externo")
    flecha(ax, ini, pen, "utilidad > 0"); flecha(ax, ini, des, "una regla lo descarta", curva=0.3)
    flecha(ax, pen, rev, "lo valida una persona"); flecha(ax, pen, des, "lo descarta una persona")
    guardar(fig, "estados_candidato")


def clases():
    fig, ax = lienzo(6, 4.4, "Clases principales de servicio")
    def uml(x, y, w, nombre, attrs, ops):
        h = 5 + 3.6 * (len(attrs) + len(ops))
        ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y), w, h, fc="#eef4fb", ec="#2b6cb0"))
        ax.plot([x, x + w], [y + h - 4.2, y + h - 4.2], color="#2b6cb0", lw=0.8)
        ax.plot([x, x + w], [y + 3.6 * len(ops) + 0.6, y + 3.6 * len(ops) + 0.6], color="#2b6cb0", lw=0.8)
        ax.text(x + w / 2, y + h - 2.1, nombre, ha="center", va="center", fontsize=6.6, fontweight="bold")
        for k, t in enumerate(attrs):
            ax.text(x + 1.2, y + h - 6.8 - 3.2 * k, t, fontsize=5.4, va="center")
        for k, t in enumerate(ops):
            ax.text(x + 1.2, y + 3.6 * (len(ops) - k) - 1.4, t, fontsize=5.4, va="center")
        return (x, y, w, h)
    a = uml(2, 50, 28, "Alerce", ["client: httpx.Client"], ["get(path, params)", "stamp(oid, candid, kind)", "paquete(objeto)"])
    b = uml(36, 54, 28, "Red (nn.Module)", ["c1..c4: bloques conv", "fc: Linear"], ["forward(x)", "gradcam(red, x)"])
    c = uml(70, 54, 28, "Evaluacion", ["posterior: float", "utilidad: float", "traza: list[str]"], ["evaluar(hechos, base)"])
    d = uml(2, 14, 28, "Cand", ["candidate_id", "ra, dec", "utilidad"], [])
    e = uml(36, 10, 28, "Planificador", ["ranuras: list[Time]"], ["visibilidad()", "voraz()", "ramificar_acotar()"])
    f = uml(70, 14, 28, "Pipeline", [], ["generar_candidatos(s)", "crear_plan(s, obs, fecha)"])
    flecha(ax, f, c, "usa", estilo="-|>"); flecha(ax, f, e, "usa"); flecha(ax, e, d, "recibe", estilo="-|>")
    flecha(ax, a, a if False else b, "", estilo="-") if False else None
    guardar(fig, "clases")


def dominio():
    fig, ax = lienzo(6, 3.6, "Modelo conceptual (entidades y relaciones)")
    e = {k: caja(ax, x, y, 22, 14, k, "componente", tam=6.2) for k, x, y in [
        ("Objeto astronómico", 38, 70), ("Detección", 8, 70), ("Recorte", 8, 46), ("Clase del broker", 70, 70),
        ("Modelo", 70, 20), ("Predicción", 70, 46), ("Candidato", 38, 46), ("Plan de observación", 38, 20), ("Observatorio", 8, 20)]}
    for a, b, t in [("Objeto astronómico", "Detección", "tiene"), ("Detección", "Recorte", "tiene 3"),
                    ("Objeto astronómico", "Clase del broker", "recibe"), ("Objeto astronómico", "Predicción", "recibe"),
                    ("Modelo", "Predicción", "produce"), ("Objeto astronómico", "Candidato", "puede ser"),
                    ("Candidato", "Plan de observación", "se asigna a"), ("Plan de observación", "Observatorio", "ocurre en")]:
        flecha(ax, e[a], e[b], t, estilo="-")
    guardar(fig, "modelo_conceptual")


def er():
    """Diagrama entidad-relación generado desde Oracle; guarda er.json para la prueba de coincidencia."""
    esq = esquema_db()
    GEN.mkdir(parents=True, exist_ok=True)
    (GEN / "er.json").write_text(json.dumps(esq, indent=1, ensure_ascii=False))
    nivel: dict[str, int] = {}
    def prof(t, vis=()):
        if t in nivel:
            return nivel[t]
        padres = {c["fk"][0] for c in esq[t]["columnas"] if c["fk"] and c["fk"][0] != t and c["fk"][0] in esq}
        nivel[t] = 0 if not padres else 1 + max(prof(p) for p in padres)
        return nivel[t]
    for t in esq:
        prof(t)
    cols: dict[int, list[str]] = {}
    for t, n in sorted(nivel.items(), key=lambda kv: (kv[1], kv[0])):
        cols.setdefault(n, []).append(t)
    W = 7.4
    alturas = {n: sum(3.0 + 2.55 * len(esq[t]["columnas"]) + 3.0 for t in ts) for n, ts in cols.items()}
    top = max(alturas.values()) + 4
    H = W * top / 100
    fig, ax = plt_fig(W, H)
    pos = {}
    ancho_col = 100 / len(cols)
    for n, ts in cols.items():
        y = top - 2
        for t in ts:
            filas = esq[t]["columnas"]
            h = 3.0 + 2.55 * len(filas)
            x = n * ancho_col + 1.0
            y -= h + 3.0
            pos[t] = (x, y, ancho_col - 2.6, h)
    for t, (x, y, w, h) in pos.items():
        ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y), w, h, fc="#ffffff", ec="#2b6cb0", lw=0.8))
        ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y + h - 3.0), w, 3.0, fc="#2b6cb0", ec="#2b6cb0"))
        ax.text(x + 0.8, y + h - 1.5, t.upper(), fontsize=4.7, color="white", va="center", fontweight="bold")
        for k, c in enumerate(esq[t]["columnas"]):
            marca = "PK " if c["pk"] else ("FK " if c["fk"] else "   ")
            ax.text(x + 0.8, y + h - 4.1 - 2.55 * k, f"{marca}{c['nombre']}", fontsize=3.9, va="center",
                    fontweight="bold" if c["pk"] else "normal", color="#0a5c9e" if c["fk"] else "#111827",
                    family="monospace")
    for t, v in esq.items():
        for k, c in enumerate(v["columnas"]):
            if c["fk"] and c["fk"][0] in pos:
                x, y, w, h = pos[t]
                px, py, pw, ph = pos[c["fk"][0]]
                a = (x if px + pw < x else x + w, y + h - 4.1 - 2.55 * k)
                b = (px + pw if px + pw < x else px, py + ph - 4.1)
                ax.add_patch(__import__("matplotlib").patches.FancyArrowPatch(
                    a, b, arrowstyle="-|>", mutation_scale=5, lw=0.5, color="#6b7280",
                    connectionstyle="arc3,rad=0.12"))
    guardar(fig, "er")


def plt_fig(W, H):
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(W, H))
    ax.set_xlim(0, 100); ax.set_ylim(0, 100 * H / W); ax.axis("off"); ax.set_aspect("equal")
    return fig, ax


def navegacion():
    fig, ax = lienzo(6, 3.4, "Mapa de navegación")
    p = caja(ax, 36, 40, 26, 18, "Panel de la noche (/)", "acento")
    hijos = [("Detalle (/candidato/:id)", 2, 74), ("Cómo piensa (/como-piensa)", 26, 78), ("Explorador (/explorador)", 50, 78), ("Mapa (/mapa)", 74, 74),
             ("Plan (/plan)", 1, 8), ("Modelos (/modelos)", 21, 8), ("Reto (/reto)", 41, 8), ("Glosario (/glosario)", 61, 8), ("En vivo (/vivo)", 81, 8)]
    for t, x, y in hijos:
        flecha(ax, p, caja(ax, x, y, 21 if y > 50 else 18, 14, t, "componente", tam=5.4))
    caja(ax, 72, 40, 26, 14, "Bienvenida y sesión (ventanas)", "neutro", tam=5.8)
    guardar(fig, "mapa_navegacion")


def wireframes():
    for nombre, titulo, bloques in [
        ("wireframe_panel", "Wireframe · Panel de la noche",
         [(2, 84, 96, 8, "Barra: logo · navegación · modo claro/oscuro"), (2, 56, 96, 24, "Encabezado con cielo estrellado"),
          (2, 40, 22, 12, "KPI"), (27, 40, 22, 12, "KPI"), (52, 40, 22, 12, "KPI"), (77, 40, 21, 12, "KPI"),
          (2, 28, 96, 8, "01 Candidato · chips · prioridad"), (2, 17, 96, 8, "02 Candidato"), (2, 6, 96, 8, "03 Candidato")]),
        ("wireframe_detalle", "Wireframe · Detalle del candidato",
         [(2, 84, 96, 8, "Barra de navegación"), (2, 56, 46, 24, "Recortes: ciencia · plantilla · diferencia"),
          (52, 56, 46, 24, "Curva de luz"), (2, 24, 46, 28, "Por qué este orden (traza)"),
          (52, 24, 46, 28, "Modelos y broker"), (2, 8, 96, 10, "Aviso: candidato para revisión humana")]),
        ("wireframe_plan", "Wireframe · Plan de observación",
         [(2, 84, 96, 8, "Barra de navegación"), (2, 68, 60, 10, "Selector de observatorio · Recalcular"),
          (2, 52, 96, 10, "08:10–08:30  ZTF…  altura · Luna"), (2, 38, 96, 10, "08:30–08:50  ZTF…"),
          (2, 24, 96, 10, "08:50–09:10  ZTF…")])]:
        fig, ax = lienzo(3.0, 3.4, titulo)
        for x, y, w, h, t in bloques:
            ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y * 0.95), w, h * 0.95, fc="#f3f4f6", ec="#6b7280", lw=0.8))
            ax.text(x + w / 2, y * 0.95 + h * 0.475, t, ha="center", va="center", fontsize=4.6, wrap=True)
        guardar(fig, nombre)


def todos():
    for f in (c4_contexto, c4_contenedores, c4_componentes, despliegue, casos_uso, sec_flujo, sec_revision, sec_vivo, sec_pregunta, actividad,
              estados, clases, dominio, er, navegacion, wireframes):
        f()
    return sorted(p.stem for p in (GEN / "diagramas").glob("*.png"))


if __name__ == "__main__":
    print(todos())
