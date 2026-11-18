# Estado del proyecto SothiX (antes «Centinela»)

Entrega: 18-nov-2026 por la mañana. Materias: Inteligencia artificial (IA) y Visión por computadora y machine learning (VC/ML). Git solo local; respaldo final en zip a la partición de Windows (`/media/jorge/FC729176729135FC`).

## Decisiones
- Fuente: ALeRCE (API pública, sin cuenta) sobre ZTF; Rubin distribuye por los mismos brokers (se explica en la documentación).
- Diseño: negro/gris frío, vidrio esmerilado, sin neón, WCAG AA en claro y oscuro, respeta «reducir movimiento»; sin marcas de SpaceX ni Apple.
- Todo en Debian (`~/Escritorio/Proyecto/sothix`), sin intervención del usuario.
- **Base de datos: Oracle AI Database Free (26ai) en Docker**, contenedor `oracle23c`, esquema propio `SOTHIX` en `FREEPDB1` (usuario de solo lectura `SOTHIX_LECTOR`); no se tocan los esquemas de las tareas. Cambio pedido por el usuario sobre el encargo original (PostgreSQL).
- API: FastAPI (no Django): asíncrono, valida con Pydantic, OpenAPI automático y encaja con servir modelos de IA; el administrador y el ORM de Django no aportan aquí. Pila: Python 3.13, SQLAlchemy 2, Alembic, PyTorch, scikit-learn, astropy, React + Vite + TypeScript.

## Datos de portada
- Alumno: Ramos Alvarado Jorge Raúl · 22090591 · Grupo 3951 · Profesor: Mauricio Alcántara Acosta.
- Materias: «Inteligencia artificial» y «Visión por computadora y machine learning».
- **Pendiente:** grado académico del profesor (el usuario escribió «9no semestre», que es el semestre, no el grado); logo TecNM/Gobierno del Estado de México (solo llegó el del TESH, `docs/insumos/logo_tesh.png`); semestre confirmado (9.º).

## Temario
- IA: plan nacional TecNM SCC-1012 (ISIC-2010-224), 4 unidades: 1 Introducción y agentes/heurística (A*), 2 Representación del conocimiento y razonamiento (Bayes), 3 Reglas y búsqueda, 4 Aplicaciones (visión, redes neuronales, lógica difusa, sistemas expertos). Texto en `docs/insumos/`. **No confirmado que sea el del TESH.**
- VC/ML: sin temario oficial hallado; se pide al usuario o se documenta como temario temático propio.

## Hecho
- Estructura creada, git local.

## Pendiente (orden): base de datos y ingesta (A) → visión (B) → ML (C) → agente IA (D) → interfaz (E) → documentación → guía personal.
