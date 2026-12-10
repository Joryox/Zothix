"""Genera todos los diagramas. El ER sale de Oracle; el resto, de definiciones en este archivo."""
from __future__ import annotations

import json
from pathlib import Path

from docgen.dibujo import caja, flecha, guardar, lienzo, secuencia
from sothix.models.esquema import esquema_db

GEN = Path(__file__).resolve().parents[2] / "docs" / "generado"


def c4_contexto():
    fig, ax = lienzo(6, 3.8, "C4 nivel 1 · Contexto del sistema")
    u = caja(ax, 1, 58, 20, 16, "Revisor humano (astrónomo o estudiante)", "persona", tam=6.2)
    e = caja(ax, 1, 22, 20, 16, "Estudiante o club de astronomía", "persona", tam=6.2)
    s = caja(ax, 40, 36, 24, 26, "SothiX: prioriza alertas y lee el cielo de tus fotos", "sistema")
    a = caja(ax, 79, 62, 20, 16, "ALeRCE: alertas de ZTF y Rubin (solo para actualizar)", "externo", tam=6)
    z = caja(ax, 79, 24, 20, 16, "Observatorios de México (solo coordenadas guardadas)", "externo", tam=6)
    sv = caja(ax, 40, 4, 24, 14, "SkyView (NASA) y CDS: imágenes del cielo (con caché)", "externo", tam=5.8)
    flecha(ax, u, s, "revisa candidatos y plan", ancho=14); flecha(ax, e, s, "sube una foto del cielo", ancho=14)
    flecha(ax, a, s, "alertas, curvas y recortes (HTTPS)", ancho=14)
    flecha(ax, s, z, "calcula visibilidad", ancho=14)
    flecha(ax, sv, s, "imágenes DSS2", ancho=14)
    ax.text(50, 92, "Nada se envía a catálogos oficiales (TNS, MPC). Sin internet, SothiX sigue con lo guardado en Oracle.",
            ha="center", fontsize=6, style="italic")
    guardar(fig, "c4_contexto")


def c4_contenedores():
    fig, ax = lienzo(6, 4.2, "C4 nivel 2 · Contenedores")
    u = caja(ax, 14, 76, 20, 9, "Persona", "persona")
    nav = caja(ax, 1, 42, 18, 14, "Interfaz web", "contenedor", sub="React + TypeScript (→ JS) + CSS", tam=6.2)
    api = caja(ax, 31, 42, 23, 14, "Capa web Django (sothix_web)", "contenedor", sub="Django 5.2 + Ninja, uvicorn (ASGI)", tam=6.2)
    ml = caja(ax, 31, 4, 23, 14, "Motor de IA (sothix)", "contenedor", sub="Python puro: PyTorch, scikit-learn, astropy", tam=6.2)
    ing = caja(ax, 60, 4, 18, 14, "Ingesta (CLI)", "contenedor", sub="services/ingest.py, rubin.py")
    db = caja(ax, 60, 42, 22, 14, "Base de datos Oracle", "datos", sub="contenedor Docker")
    al = caja(ax, 82, 4, 16, 14, "ALeRCE (opcional)", "externo", tam=6)
    flecha(ax, u, nav, "navegador"); flecha(ax, u, api, "admin (/api/admin/)")
    flecha(ax, nav, api, "JSON /api/v1", ancho=7); flecha(ax, api, db, "SQL")
    flecha(ax, api, ml, "importa como librería", ancho=10); flecha(ax, ml, db, "lee y escribe", ancho=8)
    flecha(ax, ing, db, "inserta")
    flecha(ax, ing, al, "consulta")
    guardar(fig, "c4_contenedores")


def _franja(ax, y, h, texto):
    """Fondo de una capa del backend con su nombre a la izquierda."""
    ax.add_patch(__import__("matplotlib").patches.Rectangle((0, y), 100, h, fc="#f9fafb", ec="#d1d5db", lw=0.6))
    ax.text(1, y + h - 1.6, texto, fontsize=5.4, fontweight="bold", color="#374151", va="top")


def c4_componentes():
    """Componentes del backend por capas: solo api.py, routers/, schemas/ y utils/ hablan HTTP; services/ es el motor."""
    fig, ax = lienzo(6, 5.0, "C4 nivel 3 · Componentes del backend (carpetas de backend/)")
    _franja(ax, 80, 20, "Capa web: Django y Django Ninja (hablan HTTP)")
    _franja(ax, 54, 25, "Motor: sothix/services/ (sin Django ni Ninja)")
    _franja(ax, 27, 26, "Inteligencia: sothix/services/ia/ (la usan routers/ y services/)")
    _franja(ax, 0, 26, "Base común: core/, models/ y setup/ (las usan services/ y services/ia/; core/db.py habla con Oracle)")
    dj = caja(ax, 2, 82, 22, 11, "sothix_web/: settings, urls, asgi, middleware, admin, lab_observacion", "contenedor", tam=5.0)
    api = caja(ax, 28, 82, 18, 11, "api.py: SothixAPI monta 12 routers", "contenedor", tam=5.4)
    rt = caja(ax, 50, 82, 24, 11, "routers/: un archivo por tema (cuentas, candidatos, vivo, tu_cielo…)", "componente", tam=5.0)
    ut = caja(ax, 78, 82, 20, 11, "schemas/ (entradas) y utils/ (auth, hilos, json)", "componente", tam=5.0)
    ing = caja(ax, 2, 57, 22, 13, "ingest.py, rubin.py: alertas de ALeRCE", "componente", tam=5.4)
    viv = caja(ax, 27, 57, 22, 13, "vivo.py: ingesta en vivo y SSE", "acento", tam=5.4)
    pip = caja(ax, 52, 57, 20, 13, "pipeline.py: candidatos y plan de la noche", "componente", tam=5.4)
    cie = caja(ax, 75, 57, 23, 13, "cielo.py, salud.py, vocabulario.py", "componente", tam=5.4)
    vis = caja(ax, 2, 30, 22, 13, "vision.py, vision_rubin.py: CNN y Grad-CAM", "componente", tam=5.2)
    cur = caja(ax, 27, 30, 22, 13, "curvas.py, datos.py: curvas, rarezas y particiones", "componente", tam=5.0)
    age = caja(ax, 52, 30, 20, 13, "agente/: motor, planificador, conversacion, respuestas", "acento", tam=5.0)
    caja(ax, 75, 30, 23, 13, "tu_cielo.py y es_cielo.py: «Mira tu cielo»", "acento", tam=5.2)
    caja(ax, 2, 4, 26, 14, "core/: config, db, seguridad, fuentes, eventos", "datos", tam=5.2)
    caja(ax, 31, 4, 20, 14, "models/: tablas de SQLAlchemy y esquema", "datos", tam=5.2)
    caja(ax, 54, 4, 20, 14, "setup/: seed y catálogos YAML", "datos", tam=5.2)
    caja(ax, 78, 4, 20, 14, "Oracle (esquema SOTHIX)", "externo", tam=5.6)
    for a_, b_ in ((dj, api), (api, rt), (rt, ut), (rt, pip), (rt, viv), (rt, cie), (viv, ing), (viv, pip), (pip, age),
                   (pip, cur), (viv, vis)):
        flecha(ax, a_, b_)
    guardar(fig, "c4_componentes")


def despliegue():
    fig, ax = lienzo(6, 3.8, "Diagrama de despliegue")
    ax.add_patch(__import__("matplotlib").patches.Rectangle((2, 8), 70, 70, fc="#f9fafb", ec="#6b7280", lw=1))
    ax.text(4, 75, "«device» Computadora del alumno (Debian)", fontsize=6.4, fontweight="bold")
    n = caja(ax, 6, 52, 18, 14, "Navegador", "externo")
    w = caja(ax, 30, 52, 18, 14, "Vite / sitio estático :5173", "contenedor", tam=6)
    a = caja(ax, 30, 26, 18, 14, "Uvicorn + Django (ASGI) :8000", "contenedor", tam=6)
    dk = caja(ax, 6, 26, 18, 14, "«container» oracle23c :1521", "datos", tam=6)
    ax.text(6, 12, "Sin internet todo sigue: datos, modelos e imágenes en caché son locales.", fontsize=5.6, style="italic")
    ax.add_patch(__import__("matplotlib").patches.Rectangle((76, 22), 22, 46, fc="#f9fafb", ec="#6b7280", lw=1))
    ax.text(78, 65, "«node» Internet (opcional)", fontsize=6.0, fontweight="bold")
    al = caja(ax, 79, 44, 16, 14, "ALeRCE (ZTF y Rubin)", "externo", tam=6)
    sv = caja(ax, 79, 26, 16, 12, "SkyView y CDS", "externo", tam=6)
    flecha(ax, n, w, "HTTP"); flecha(ax, w, a, "proxy /api"); flecha(ax, a, dk, "SQL"); flecha(ax, a, al, "HTTPS", curva=-0.2)
    flecha(ax, a, sv, "imágenes", curva=0.1)
    guardar(fig, "despliegue")


def casos_uso():
    fig, ax = lienzo(6, 5.8, "Casos de uso")
    ax.add_patch(__import__("matplotlib").patches.Rectangle((30, 1), 66, 95, fc="white", ec="#374151", lw=1))
    ax.text(63, 93.5, "Sistema SothiX", ha="center", fontsize=7, fontweight="bold")
    rev = caja(ax, 2, 62, 22, 9, "Revisor humano", "persona")
    ses = caja(ax, 2, 36, 22, 8, "Revisor con sesión", "persona")
    vis = caja(ax, 2, 20, 22, 9, "Visitante, estudiante o club de astronomía", "persona", tam=6)
    ope = caja(ax, 2, 4, 22, 9, "Operador o profesor", "persona")
    casos = [("CU-01 Ver el panel de la noche", rev), ("CU-02 Revisar un candidato", rev), ("CU-03 Consultar el plan de esta noche", rev),
             ("CU-04 Consultar los modelos y sus métricas", rev), ("CU-07 Recorrer «Cómo funciona»", rev),
             ("CU-10 Centro de control en vivo", rev), ("CU-11 Explorador y cielo de esta noche", rev), ("CU-05 Marcar revisado o descartado", ses),
             ("CU-13 Pregúntale a SothiX", vis), ("CU-14 Mira tu cielo (foto del celular)", vis), ("CU-06 Ingerir muestra de ALeRCE", ope),
             ("CU-15 Consultar la base en el admin", ope)]
    for k, (t, actor) in enumerate(casos):
        c = caja(ax, 40, 88 - k * 7.4, 48, 5.0, t, "acento" if actor is rev else "contenedor", tam=6.0)
        ax.plot([actor[0] + actor[2], c[0]], [actor[1] + actor[3] / 2, c[1] + c[3] / 2], color="#374151", lw=0.8)
    guardar(fig, "casos_uso")


# Diagramas de secuencia: (archivo, título, participantes, mensajes). Cada «GET /…» o «POST /…» de una etiqueta es una
# ruta real bajo /api/v1 (routers/*.py): docgen/coherencia.py lo comprueba contra el OpenAPI de sothix.api.
SECUENCIAS = {
    "secuencia_flujo": ("Secuencia: de la alerta al plan de la noche",
        ["Operador", "services/ingest.py", "ALeRCE", "Oracle", "services/ia/ (visión y curvas)", "services/pipeline.py"],
        [(0, 1, "make ingest (python -m sothix.cli ingest)"), (1, 2, "objetos, detecciones y recortes"), (2, 1, "datos públicos"),
         (1, 3, "guardar(): astro_object, detection, stamp"), (0, 4, "make entrenar"), (4, 3, "lee datos; guarda ml_model y prediction"),
         (0, 5, "make candidatos (python -m sothix.cli candidatos)"), (5, 3, "lee predicciones y curvas"),
         (5, 5, "generar_candidatos(): agente (reglas, Bayes, difusa)"), (5, 3, "guarda candidate"),
         (5, 5, "crear_plan(): planificador (voraz y ramificación)"), (5, 3, "guarda observation_plan y plan_item")]),
    "secuencia_revision": ("Secuencia: revisión de un candidato",
        ["Revisor", "Interfaz", "routers/cuentas.py", "routers/candidatos.py", "Oracle"],
        [(0, 1, "abre Supernovas"), (1, 3, "GET /candidatos"), (3, 4, "candidate + astro_object por prioridad"), (3, 1, "JSON"),
         (0, 1, "elige un candidato"), (1, 3, "GET /candidatos/{id}"), (3, 4, "curva, predicciones, broker y human_review"),
         (3, 1, "ficha (las imágenes: GET /objetos/{oid}/recorte/{tipo}.png)"), (0, 1, "inicia sesión"),
         (1, 2, "POST /auth/entrar (X-SothiX)"), (2, 4, "app_user: verifica scrypt; guarda user_session (hash del token)"),
         (2, 1, "cookie httpOnly SameSite=Strict"), (0, 1, "«Marcar como revisado» o «Descartar»"),
         (1, 3, "POST /candidatos/{id}/revision (X-SothiX + cookie)"), (3, 4, "valida user_session; INSERT human_review"),
         (3, 4, "UPDATE candidate.status"), (3, 1, "estado y quién lo marcó")]),
    "secuencia_vivo": ("Secuencia: ingesta en vivo y actualización de la interfaz",
        ["Persona", "Interfaz", "routers/vivo.py", "services/vivo.py", "ALeRCE", "Oracle"],
        [(0, 1, "«Ingerir de ZTF» o «de Rubin»"), (1, 2, "POST /vivo/ingerir (X-SothiX)"), (2, 3, "lanzar(n, survey)"),
         (3, 3, "candado + una ingesta por minuto (si no: 429)"), (3, 4, "¿responde? objetos recientes y paquete"),
         (4, 3, "detecciones, recortes y clases"), (3, 5, "guardar() + evento objeto_nuevo (system_event)"),
         (3, 5, "predicciones de los modelos + evento inferencia"), (3, 5, "agente: candidate + evento candidato_nuevo"),
         (1, 2, "GET /vivo/eventos (SSE)"), (2, 3, "flujo_async()"), (3, 5, "lee system_event cada 1 s"),
         (3, 1, "eventos en vivo"), (1, 0, "bitácora; panel y explorador se actualizan")]),
    "secuencia_pregunta": ("Secuencia: «Pregúntale a SothiX»",
        ["Persona", "Interfaz", "routers/preguntale.py", "agente/respuestas.py", "agente/conversacion.py", "Oracle"],
        [(0, 1, "escribe la pregunta"), (1, 2, "POST /preguntar (X-SothiX)"), (2, 3, "responder(s, pregunta, conversacion)"),
         (3, 5, "último objeto mencionado (chat_turn)"), (3, 4, "interpretar(pregunta, previo)"),
         (4, 4, "normaliza + Bayes ingenuo + reglas"), (4, 3, "intención, confianza y entidades"),
         (3, 5, "consulta candidatos, plan o modelos"), (3, 5, "guarda chat_turn: respuesta, fuentes y traza"),
         (3, 1, "respuesta + fuentes + traza"), (1, 0, "«De dónde sale» y «por qué»")]),
    "secuencia_tu_cielo": ("Secuencia: «Mira tu cielo»",
        ["Persona", "Interfaz", "routers/tu_cielo.py", "services/ia/tu_cielo.py", "services/ia/es_cielo.py", "Oracle"],
        [(0, 1, "toma o sube la foto; consentimiento sí o no"),
         (1, 1, "con la cámara: rumbo (matriz de rotación), GPS y hora"), (1, 2, "POST /tu-cielo (multipart, X-SothiX)"),
         (2, 2, "valida tamaño (5 MB), tipo, lugar y rumbo"), (2, 3, "analizar(foto, fecha, lugar, rumbo)"),
         (3, 3, "preparar(): endereza y reduce a 1024 px"), (3, 4, "¿es cielo? revisar(rgb)"),
         (4, 3, "Veredicto: cielo_arriba y rectas"), (3, 2, "si no: NoEsCielo → 422 no_es_cielo (no pide fecha ni guarda)"),
         (3, 3, "1. EXIF o celular: fecha, lugar, rumbo"), (3, 2, "si faltan: 422 con «faltan»"),
         (3, 3, "2. astropy: Sol, Luna, constelaciones"), (3, 3, "3. estrellas, fondo e índice difuso"),
         (3, 2, "resultado"), (2, 5, "solo con consentimiento: lab_observacion (sin foto)"),
         (2, 1, "JSON + imagen marcada (no se guarda)"), (1, 0, "solo el resultado: 3 bloques")]),
}


def secuencias():
    for nombre, (titulo, participantes, mensajes) in SECUENCIAS.items():
        secuencia(nombre, titulo, participantes, mensajes, w=6.6)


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
    """Portada con una sola acción; la barra tiene 3 entradas y el menú «Más» lleva Cómo funciona, Explorador y En vivo."""
    fig, ax = lienzo(6, 3.0, "Mapa de navegación")
    p = caja(ax, 38, 80, 24, 13, "Portada (/)", "acento")
    caja(ax, 2, 80, 28, 13, "Bienvenida y sesión (ventanas)", "neutro", tam=5.4)
    caja(ax, 70, 80, 28, 13, "Barra: 3 entradas y el menú «Más»", "neutro", tam=5.4)
    flecha(ax, p, caja(ax, 2, 52, 28, 14, "Mira tu cielo (/tu-cielo)", "acento", tam=5.6))
    sup = caja(ax, 36, 52, 28, 14, "Supernovas (/panel)", "componente", tam=5.6, sub="incluye «Plan de esta noche»")
    flecha(ax, p, sup)
    flecha(ax, p, caja(ax, 70, 52, 28, 14, "Pregúntale (/preguntale)", "componente", tam=5.6))
    flecha(ax, sup, caja(ax, 36, 30, 28, 11, "Ficha (/candidato/:id)", "componente", tam=5.4))
    caja(ax, 2, 19, 96, 6, "Menú «Más»", "neutro", tam=5.6)
    for titulo, ruta, x, sub in (("Cómo funciona", "/como-funciona", 2, "incluye «Los modelos»"), ("Explorador", "/explorador", 35, None),
                                 ("En vivo", "/vivo", 68, None)):
        caja(ax, x, 2, 30, 13, f"{titulo} ({ruta})", "componente", tam=5.6, sub=sub)
    guardar(fig, "mapa_navegacion")


def wireframes():
    for nombre, titulo, bloques in [
        ("wireframe_panel", "Wireframe · Supernovas (panel)",
         [(2, 86, 96, 8, "Barra: logo · 3 entradas · «Más» · modo claro/oscuro"), (2, 66, 96, 16, "Encabezado y cómo leer la lista"),
          (2, 52, 22, 10, "KPI"), (27, 52, 22, 10, "KPI"), (52, 52, 22, 10, "KPI"), (77, 52, 21, 10, "KPI"),
          (2, 40, 96, 8, "01 Candidato · chips · prioridad"), (2, 30, 96, 8, "02 Candidato"),
          (2, 4, 96, 22, "Plan de esta noche: observatorio · hora · altura · Luna")]),
        ("wireframe_detalle", "Wireframe · Detalle del candidato",
         [(2, 84, 96, 8, "Barra de navegación"), (2, 56, 46, 24, "Recortes: ciencia · plantilla · diferencia"),
          (52, 56, 46, 24, "Curva de luz"), (2, 24, 46, 28, "Por qué este orden (traza)"),
          (52, 24, 46, 28, "Modelos y broker"), (2, 8, 96, 10, "Aviso: candidato para revisión humana")])]:
        fig, ax = lienzo(3.0, 3.4, titulo)
        for x, y, w, h, t in bloques:
            ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y * 0.95), w, h * 0.95, fc="#f3f4f6", ec="#6b7280", lw=0.8))
            ax.text(x + w / 2, y * 0.95 + h * 0.475, t, ha="center", va="center", fontsize=4.6, wrap=True)
        guardar(fig, nombre)


def todos():
    for f in (c4_contexto, c4_contenedores, c4_componentes, despliegue, casos_uso, secuencias, actividad,
              estados, clases, dominio, er, navegacion, wireframes):
        f()
    return sorted(p.stem for p in (GEN / "diagramas").glob("*.png"))


if __name__ == "__main__":
    print(todos())
