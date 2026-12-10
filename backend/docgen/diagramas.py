"""Genera todos los diagramas. El ER sale de Oracle; el resto, de definiciones en este archivo."""
from __future__ import annotations

import json
from pathlib import Path

from docgen.dibujo import caja, flecha, guardar, lienzo, secuencia
from sothix.models.esquema import esquema_db

GEN = Path(__file__).resolve().parents[2] / "docs" / "generado"


def c4_contexto():
    fig, ax = lienzo(6, 3.8, "C4 nivel 1 · Contexto del sistema")
    u = caja(ax, 1, 64, 22, 14, "Revisor (estudiante o astrónomo)", "persona", tam=6.2)
    e = caja(ax, 1, 38, 22, 14, "Estudiante o club de astronomía", "persona", tam=6.2)
    o = caja(ax, 1, 12, 22, 14, "Profesor u operador técnico", "persona", tam=6.2)
    s = caja(ax, 38, 32, 26, 30, "SothiX: sistema cliente-servidor (navegador, servidor Django y Oracle)", "sistema", tam=6.4)
    a = caja(ax, 78, 64, 21, 14, "ALeRCE: alertas de ZTF y Rubin", "externo", tam=6)
    sv = caja(ax, 78, 38, 21, 14, "SkyView (NASA): imágenes del cielo", "externo", tam=6)
    cf = caja(ax, 78, 12, 21, 14, "Cloudflare: túnel temporal para el celular", "externo", tam=6)
    flecha(ax, u, s, "revisa candidatos y el plan", ancho=14)
    flecha(ax, e, s, "sube una foto del cielo", ancho=14)
    flecha(ax, o, s, "enciende, carga datos y revisa la base", ancho=14)
    flecha(ax, s, a, "pide alertas, curvas e imágenes (HTTPS)", ancho=14)
    flecha(ax, s, sv, "pide imágenes (guarda copia)", ancho=14)
    flecha(ax, cf, s, "make celular (opcional)", ancho=14)
    ax.text(50, 92, "Nada se envía a catálogos oficiales. Sin internet, el sistema sigue con lo guardado en Oracle.",
            ha="center", fontsize=6, style="italic")
    guardar(fig, "c4_contexto")


def _banda(ax, x, y, w, h, texto):
    """Recuadro que agrupa contenedores (cliente, servidor, base de datos) con su nombre arriba a la izquierda."""
    ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y), w, h, fc="#f9fafb", ec="#9ca3af", lw=0.8, ls="--"))
    ax.text(x + 1, y + h - 1.5, texto, fontsize=5.8, fontweight="bold", color="#374151", va="top")


def c4_contenedores():
    """Cliente (navegador) ↔ servidor (Django) ↔ base de datos (Oracle en Docker), más los comandos de terminal."""
    fig, ax = lienzo(6.2, 4.4, "C4 nivel 2 · Contenedores: cliente, servidor y base de datos")
    u = caja(ax, 4, 88, 22, 9, "Persona", "persona")
    _banda(ax, 1, 39, 29, 33, "CLIENTE · navegador")
    _banda(ax, 34, 39, 32, 33, "SERVIDOR · Python")
    _banda(ax, 70, 39, 29, 33, "BASE DE DATOS · Docker")
    nav = caja(ax, 4, 42, 23, 20, "Interfaz de 8 pantallas (frontend/src)", "contenedor", sub="React 18 + TypeScript, Vite · :5173", tam=6)
    api = caja(ax, 37, 42, 26, 20, "Servidor Django (sothix_web y sothix)", "contenedor",
               sub="Django 5.2 + Django Ninja, uvicorn (ASGI) · :8000", tam=6)
    db = caja(ax, 73, 42, 23, 20, "Oracle AI Database 26ai", "datos", sub="contenedor oracle23c, esquema SOTHIX · :1521", tam=6)
    cli = caja(ax, 37, 3, 26, 14, "Comandos de terminal (sothix/cli.py)", "contenedor", sub="make ingest, rubin, entrenar, candidatos", tam=5.8)
    ext = caja(ax, 4, 3, 23, 14, "ALeRCE y SkyView (internet, opcional)", "externo", tam=6)
    flecha(ax, u, nav, "usa")
    flecha(ax, u, api, "administrador (/api/admin/)", ancho=14)
    flecha(ax, nav, api, "HTTP · JSON /api/v1", ancho=9)
    flecha(ax, api, db, "SQL", ancho=8)
    flecha(ax, api, ext, "ingesta en vivo e imágenes", ancho=17)
    flecha(ax, cli, ext, "HTTPS", ancho=8)
    flecha(ax, cli, db, "lee y escribe", ancho=8)
    guardar(fig, "c4_contenedores")


def _franja(ax, y, h, texto):
    """Fondo de una capa del backend con su nombre a la izquierda."""
    ax.add_patch(__import__("matplotlib").patches.Rectangle((0, y), 100, h, fc="#f9fafb", ec="#d1d5db", lw=0.6))
    ax.text(1, y + h - 1.6, texto, fontsize=5.4, fontweight="bold", color="#374151", va="top")


def c4_componentes():
    """Componentes del backend por capas: solo api.py, routers/, schemas/ y utils/ hablan HTTP; services/ es el motor."""
    fig, ax = lienzo(6, 5.0, "C4 nivel 3 · Componentes del servidor (carpetas de backend/)")
    _franja(ax, 80, 20, "Capa HTTP: Django y Django Ninja")
    _franja(ax, 54, 25, "Motor: services/ (sin Django)")
    _franja(ax, 27, 26, "Inteligencia: services/ia/")
    _franja(ax, 0, 26, "Base común: core/, models/ y setup/ (core/db.py habla con Oracle)")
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
    fig, ax = lienzo(6.4, 4.2, "Diagrama de despliegue")
    R = __import__("matplotlib").patches.Rectangle
    ax.add_patch(R((1, 6), 66, 76, fc="#f9fafb", ec="#6b7280", lw=1))
    ax.text(3, 79, "«device» Computadora con Linux", fontsize=6.4, fontweight="bold")
    n = caja(ax, 3, 56, 17, 13, "Navegador (cliente)", "externo", tam=6)
    w = caja(ax, 24, 56, 17, 13, "Vite :5173 (make web)", "contenedor", tam=6)
    a = caja(ax, 24, 24, 17, 13, "uvicorn + Django :8000 (make api)", "contenedor", tam=5.8)
    dk = caja(ax, 3, 24, 17, 13, "«container» oracle23c :1521", "datos", tam=5.8)
    pv = caja(ax, 50, 24, 15, 13, "vite preview :4173 (make celular)", "contenedor", tam=5.8)
    ax.text(4, 11, "Sin internet todo sigue: datos, modelos y copia de imágenes son locales.", fontsize=5.6, style="italic")
    ax.add_patch(R((71, 2), 28, 80, fc="#f9fafb", ec="#6b7280", lw=1))
    ax.text(73, 79, "«node» Internet y celular (opcional)", fontsize=5.6, fontweight="bold")
    ex = caja(ax, 74, 52, 22, 14, "ALeRCE y SkyView", "externo", tam=6)
    cf = caja(ax, 74, 25, 22, 11, "Cloudflare (túnel temporal)", "externo", tam=5.8)
    ce = caja(ax, 74, 4, 22, 9, "«device» Celular", "persona", tam=6)
    flecha(ax, n, w, "HTTP"); flecha(ax, w, a, "reenvía /api"); flecha(ax, a, dk, "SQL")
    flecha(ax, pv, a, "/api/v1", ancho=9)
    flecha(ax, a, ex, "HTTPS: alertas e imágenes", ancho=13)
    flecha(ax, cf, pv, "túnel", ancho=8); flecha(ax, ce, cf, "")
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
        c = caja(ax, 40, 85.5 - k * 7.3, 48, 5.0, t, "acento" if actor is rev else "contenedor", tam=6.0)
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
    fig, ax = lienzo(6, 3.0, "Flujo de trabajo: de la alerta a la revisión humana")
    pasos = ["Descargar alertas\n(make ingest,\nmake rubin)", "Etiquetar y partir\n70/15/15\n(datos.py)",
             "Entrenar modelos\n(make entrenar)", "Elegir con\nvalidación y\nmedir en prueba",
             "Agente prioriza\n(make candidatos)", "Plan de la noche\n(crear_plan)", "Revisión humana\n(ficha del\ncandidato)"]
    xs = [2 + k * 13.6 for k in range(len(pasos))]
    cajas = [caja(ax, x, 50 if k % 2 == 0 else 14, 12.4, 26, t, "acento" if k in (4, 5) else "componente", tam=5.4)
             for k, (x, t) in enumerate(zip(xs, pasos, strict=True))]
    for a_, b_ in zip(cajas, cajas[1:], strict=False):
        flecha(ax, a_, b_)
    ax.text(50, 88, "● inicio  →  siete pasos en orden  →  ◉ fin (la persona decide)", ha="center", fontsize=6)
    guardar(fig, "actividad")


def estados():
    fig, ax = lienzo(6, 3.0, "Estados de un candidato")
    ini = caja(ax, 2, 40, 18, 18, "evaluado por el agente", "neutro", tam=6.2)
    pen = caja(ax, 38, 40, 18, 18, "pendiente", "acento")
    rev = caja(ax, 76, 66, 20, 16, "revisado", "contenedor")
    des = caja(ax, 76, 12, 20, 16, "descartado", "externo")
    flecha(ax, ini, pen, "ninguna regla lo descarta", ancho=14); flecha(ax, ini, des, "", curva=0.3)
    ax.text(42, 33, "una regla lo descarta", ha="center", fontsize=5.6, color="#1f2937")
    flecha(ax, pen, rev, "una persona lo valida"); flecha(ax, pen, des, "una persona lo descarta")
    ax.text(50, 2, "Una persona con sesión también puede volver a «pendiente» un candidato revisado o descartado.",
            ha="center", fontsize=5.6, style="italic")
    guardar(fig, "estados_candidato")


def clases():
    fig, ax = lienzo(6, 4.4, "Clases y módulos principales del motor")
    def uml(x, y, w, nombre, attrs, ops):
        h = 5 + 3.6 * (len(attrs) + len(ops))
        ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y), w, h, fc="#eef4fb", ec="#2b6cb0"))
        ax.plot([x, x + w], [y + h - 4.2, y + h - 4.2], color="#2b6cb0", lw=0.8)
        if attrs and ops:
            ax.plot([x, x + w], [y + 3.6 * len(ops) + 0.6, y + 3.6 * len(ops) + 0.6], color="#2b6cb0", lw=0.8)
        ax.text(x + w / 2, y + h - 2.1, nombre, ha="center", va="center", fontsize=6.4 if len(nombre) < 22 else 5.8, fontweight="bold")
        for k, t in enumerate(attrs):
            ax.text(x + 1.2, y + h - 6.8 - 3.2 * k, t, fontsize=5.4, va="center")
        for k, t in enumerate(ops):
            ax.text(x + 1.2, y + 3.6 * (len(ops) - k) - 1.4, t, fontsize=5.4, va="center")
        return (x, y, w, h)
    uml(2, 52, 30, "Alerce (ingest.py)", ["http: httpx.Client", "base: str"],
        ["get(path, params)", "stamp(oid, candid, kind)", "listar(classifier, clase, n)", "paquete(o)"])
    uml(36, 56, 28, "Red (vision.py)", ["c1, c2, c3, c4: bloques conv.", "fc: Dropout + Linear"], ["forward(x)"])
    c = uml(68, 50, 30, "Evaluacion (motor.py)", ["posterior: float", "utilidad: float", "descartado: bool", "traza, frases: list[str]"], [])
    d = uml(1, 14, 28, "Cand (planificador.py)", ["candidate_id: int", "oid: str", "ra, dec: float", "utilidad: float"], [])
    e = uml(35, 10, 30, "«módulo» planificador.py", [], ["ranuras_noche()", "visibilidad()", "voraz()", "ramificar_acotar()", "planear()"])
    f = uml(71, 14, 28, "«módulo» pipeline.py", [], ["generar_candidatos(s)", "evaluar_objeto(s, o, cx)", "crear_plan(s, obs, fecha)"])
    flecha(ax, f, c, "evaluar() la crea", estilo="-|>"); flecha(ax, f, e, ""); flecha(ax, e, d, "", estilo="-|>")
    ax.text(50, 2, "pipeline.py llama a planear() de planificador.py, que recibe una lista de Cand.", ha="center", fontsize=5.6, style="italic")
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
        ("wireframe_panel", "Wireframe · Supernovas",
         [(2, 86, 96, 8, "Barra: logo · 3 entradas · en vivo · «Más»"), (2, 72, 96, 10, "Título: Supernovas por revisar"),
          (2, 58, 22, 10, "objetos"), (27, 58, 22, 10, "mediciones"), (52, 58, 22, 10, "por revisar"), (77, 58, 21, 10, "descartados"),
          (2, 44, 96, 10, "01 Candidato · tipo · frases · prioridad"), (2, 31, 96, 10, "02 Candidato"),
          (2, 4, 96, 23, "Plan de esta noche: observatorio · línea de la noche · horarios")]),
        ("wireframe_detalle", "Wireframe · Ficha del candidato",
         [(2, 86, 96, 8, "Barra"), (2, 74, 96, 9, "← Supernovas · nombre y tipo"),
          (2, 58, 96, 13, "En pocas palabras + «Ver detalle técnico»"), (2, 32, 46, 23, "Las fotos de la alerta + Dónde miró la red"),
          (52, 32, 46, 23, "Curva de luz + sonido"), (2, 5, 46, 24, "Qué dice cada modelo + ALeRCE"),
          (52, 5, 46, 24, "Revisión humana: botones y aviso")])]:
        fig, ax = lienzo(3.0, 3.4, titulo)
        for x, y, w, h, t in bloques:
            ax.add_patch(__import__("matplotlib").patches.Rectangle((x, y * 0.95), w, h * 0.95, fc="#f3f4f6", ec="#6b7280", lw=0.8))
            ax.text(x + w / 2, y * 0.95 + h * 0.475, "\n".join(__import__("textwrap").wrap(t, max(10, int(w * 0.62)))),
                    ha="center", va="center", fontsize=4.6)
        guardar(fig, nombre)


def todos():
    for f in (c4_contexto, c4_contenedores, c4_componentes, despliegue, casos_uso, secuencias, actividad,
              estados, clases, dominio, er, navegacion, wireframes):
        f()
    return sorted(p.stem for p in (GEN / "diagramas").glob("*.png"))


if __name__ == "__main__":
    print(todos())
