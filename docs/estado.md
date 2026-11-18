# Estado del proyecto SothiX (antes «Centinela»)

Entrega: 18-nov-2026 por la mañana. Materias: Inteligencia artificial (IA) y Visión por computadora y machine learning (VC/ML).
Git solo local (sin push, sin tokens). Respaldo final: zip a la partición de Windows (`/media/jorge/FC729176729135FC/Respaldo_SothiX`).

## Decisiones
- Fuente: ALeRCE (API pública) sobre ZTF; Rubin distribuye por los mismos brokers. El filtro `class_name` de la API no funciona: se clasifica cada objeto con `/probabilities`.
- BD: **Oracle 23c/26ai en Docker** (`oracle23c`), esquema `SOTHIX` en `FREEPDB1`, usuario de lectura `SOTHIX_LECTOR`. No se tocan los esquemas VC_*/IA_*/BASE.
- API: FastAPI. Interfaz: React + Vite + TypeScript, estilo vidrio sobrio, WCAG AA (probado), respeta «reducir movimiento».
- Sin marcas de SpaceX/Apple. Logos de SothiX en `docs/insumos/logos/`.

## Versión 3 (rama `v3`; respaldo previo: etiqueta `v2.0-entrega`)
- **Bloque 1 · errores — TERMINADO.** «Cómo piensa» sin control del scroll (paso a paso con indicador, teclado, deslizar, «Saltar al resultado», vista de todos los pasos); sin inclinaciones 3D ni desenfoque; ventanas modales accesibles (Esc, foco atrapado, celular) para glosario, vista rápida, métricas, modelos y reto; mapa arreglado: la «bola rota» era que los servidores de teselas del CDS (alasky) no responden; ahora cada candidato muestra una imagen real de SkyView/DSS2 (sin WebGL, caché comprimida) y Aladin queda opcional con la causa explicada. Pruebas axe. `make regenerar` y `make coherencia`.
- **Bloque 2 · centro de control en vivo — TERMINADO.** Tabla `system_event` (migración 0004) con cada petición, espera, objeto nuevo, inferencia y decisión; `/vivo` (métricas reales), `/vivo/eventos` (SSE desde Oracle), `/vivo/recientes`, `/vivo/ingerir` (máx. 10 objetos, 1 por minuto); página «En vivo», indicador permanente y panel/mapa que se actualizan solos.
- **Bloque 3 · explorador del cielo — TERMINADO.** Esfera celeste en canvas (sin WebGL) con constelaciones y estrellas de d3-celestial (BSD-3, `frontend/public/datos/`), «volar hasta», ficha lateral con imagen real (SkyView), «el cielo de esta noche» (`/cielo/noche`, astropy) para observatorio o ubicación con permiso.
- **Bloque 4 · galería de agujeros negros — TERMINADO.** 4 imágenes reales verificadas (EHT/ESO, CC BY 4.0) en `frontend/public/galeria/` (comprimidas), datos en `backend/sothix/galeria.yaml` tomados de los boletines de ESO, `/galeria` con los AGN y cuásares reales de SothiX y enlace desde sus fichas.
- **Bloque 5 · «Pregúntale a SothiX» — TERMINADO.** Agente conversacional sin modelo de lenguaje: Bayes ingenuo (85.2 % en 27 frases de prueba frente a 63.0 % de palabras clave) + reglas + consultas con fuentes y «no lo sé»; tabla `chat_turn` (migración 0005) con traza; `/preguntar`, `/preguntar/evaluacion`, `/conversaciones/{id}`; página «Pregúntale»; menú reorganizado con «Más».
- **Bloque 6 · fuentes del mundo — INVESTIGADO, sin integrar (decisión del alumno).** JPL CAD/SBDB: público, sin llave, pero su política exige User-Agent con contacto (pedir permiso para usar un contacto del alumno). Archivo de Exoplanetas NASA: público, no aporta. **Rubin**: abierto en el TAP de ALeRCE (`alerce_tap.lsst_dia_object`, `lsst_detection`); costo de conectar ≈ 1 día de ingesta + 1–2 días de reentrenamiento. Documentado en la sección 3.
- **Bloque 7 · extras — TERMINADO.** Sonificación de la curva (apagada por defecto) y modo presentación de 5 minutos.
- **Bloque 8 · documentación y guía — TERMINADO.** PDF de 79 páginas (versión 3.0), guía de 13 páginas, entrega regenerada, capturas nuevas en claro/oscuro/celular, `make coherencia` OK (base = diagramas = diccionario = API = documento). Rama `v3` unida a `main`, etiqueta `v3.0-entrega`.

## Versión 2 (18-nov-2026, madrugada)
- Etiqueta `v1.0-entrega` y copia en `~/Escritorio/Proyecto/SothiX_v1_entrega/` (respaldo por si se entrega la 1).
- Interfaz en lenguaje claro (vocabulario único `backend/sothix/vocabulario.yaml`), etiquetas por materia, bienvenida, glosario, «Cómo piensa SothiX», mapa del cielo (Aladin Lite LGPL-3.0, opcional), reto «¿Humano o IA?», sesión y revisión humana (tablas app_user, user_session, human_review; migraciones 0002 y 0003).
- Modelo principal elegido con validación (bosque aleatorio en curvas; red neuronal en visión). Corrección del agente: trapecios difusos de brillo y evidencia.
- Documento con formato profesional (Inter, encabezado y «página X de Y», secciones desde 1, portada TecNM/TESH, profesor sin grado).

## Hecho (versión 1)
- Ingesta, 15 tablas Oracle con migración, 3 modelos con líneas base y métricas medidas, agente (reglas + Bayes + difusa), planificador (voraz vs ramificación y acotamiento), API, interfaz, 27 pruebas (25 pytest + 2 Vitest), ruff y ESLint limpios.
- Documentación PDF (`make docs`), guía personal (`make guia`), carpeta de entrega (`make entrega`).

## Pendiente v3 (en orden)
- Bloque 8 documentación final.

## Pendiente (decisiones del alumno)
- Autorizar un dato de contacto para el User-Agent si se quiere integrar la API de aproximaciones cercanas de JPL.
- Decidir si se conecta Rubin vía el TAP de ALeRCE (≈1 día de ingesta + 1–2 de reentrenamiento).
- El visor Aladin solo funciona cuando los servidores de teselas del CDS respondan (hoy no responden).

## Pendiente (solo el alumno puede dar)
- Sonificación de curvas de luz (no se hizo).
- Fuente de San Pedro Mártir (astrossp.unam.mx) no respondió al verificar; no se cita en el PDF.

## Cómo continuar
`docker start oracle23c && make demo`; para regenerar todo: `make entrenar candidatos docs entrega guia`.
