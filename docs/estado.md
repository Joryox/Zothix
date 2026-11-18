# Estado del proyecto SothiX (antes «Centinela»)

Entrega: 18-nov-2026 por la mañana. Materias: Inteligencia artificial (IA) y Visión por computadora y machine learning (VC/ML).
Git solo local (sin push, sin tokens). Respaldo final: zip a la partición de Windows (`/media/jorge/FC729176729135FC/Respaldo_SothiX`).

## Decisiones
- Fuente: ALeRCE (API pública) sobre ZTF; Rubin distribuye por los mismos brokers. El filtro `class_name` de la API no funciona: se clasifica cada objeto con `/probabilities`.
- BD: **Oracle 23c/26ai en Docker** (`oracle23c`), esquema `SOTHIX` en `FREEPDB1`, usuario de lectura `SOTHIX_LECTOR`. No se tocan los esquemas VC_*/IA_*/BASE.
- API: FastAPI. Interfaz: React + Vite + TypeScript, estilo vidrio sobrio, WCAG AA (probado), respeta «reducir movimiento».
- Sin marcas de SpaceX/Apple. Logos de SothiX en `docs/insumos/logos/`.

## Versión 2 (18-nov-2026, madrugada)
- Etiqueta `v1.0-entrega` y copia en `~/Escritorio/Proyecto/SothiX_v1_entrega/` (respaldo por si se entrega la 1).
- Interfaz en lenguaje claro (vocabulario único `backend/sothix/vocabulario.yaml`), etiquetas por materia, bienvenida, glosario, «Cómo piensa SothiX», mapa del cielo (Aladin Lite LGPL-3.0, opcional), reto «¿Humano o IA?», sesión y revisión humana (tablas app_user, user_session, human_review; migraciones 0002 y 0003).
- Modelo principal elegido con validación (bosque aleatorio en curvas; red neuronal en visión). Corrección del agente: trapecios difusos de brillo y evidencia.
- Documento con formato profesional (Inter, encabezado y «página X de Y», secciones desde 1, portada TecNM/TESH, profesor sin grado).

## Hecho (versión 1)
- Ingesta, 15 tablas Oracle con migración, 3 modelos con líneas base y métricas medidas, agente (reglas + Bayes + difusa), planificador (voraz vs ramificación y acotamiento), API, interfaz, 27 pruebas (25 pytest + 2 Vitest), ruff y ESLint limpios.
- Documentación PDF (`make docs`), guía personal (`make guia`), carpeta de entrega (`make entrega`).

## Pendiente (solo el alumno puede dar)
- Grado académico del profesor (se dejó solo el nombre, como pidió el alumno).
- Sonificación de curvas de luz (no se hizo).
- Fuente de San Pedro Mártir (astrossp.unam.mx) no respondió al verificar; no se cita en el PDF.

## Cómo continuar
`docker start oracle23c && make demo`; para regenerar todo: `make entrenar candidatos docs entrega guia`.
