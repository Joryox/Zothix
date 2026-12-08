# Estado del proyecto SothiX (antes «Centinela»)

Entrega: 18-nov-2026 por la mañana. Materias: Inteligencia artificial (IA) y Visión por computadora y machine learning (VC/ML).
Versión 4: entrega **jueves 10-dic-2026 15:00**. Repositorio en GitHub (público) compartido con el compañero de equipo; `.env` y la guía personal nunca se suben.

## Decisiones
- Fuente: ALeRCE (API pública) sobre ZTF; Rubin distribuye por los mismos brokers. El filtro `class_name` de la API no funciona: se clasifica cada objeto con `/probabilities`.
- BD: **Oracle 23c/26ai en Docker** (`oracle23c`), esquema `SOTHIX` en `FREEPDB1`, usuario de lectura `SOTHIX_LECTOR`. No se tocan los esquemas VC_*/IA_*/BASE.
- API: Django 5.2 + Django Ninja sobre ASGI (hasta la v3 fue FastAPI). Interfaz: React + Vite + TypeScript, estilo vidrio sobrio, WCAG AA (probado), respeta «reducir movimiento».
- Sin marcas de SpaceX/Apple. Logos de SothiX en `docs/insumos/logos/`.

## Versión 4.0 · Django, «Mira tu cielo» y autosuficiencia (rama `v4`; respaldo previo: etiqueta `v3.1-entrega`)
Pedido del profesor: Django + Oracle + Docker + Python + JS + CSS, que el sistema se valga por sí mismo, objetivo social y que el usuario ingrese algo a la IA y a la visión. Metodología: una especificación por frente en `specs/` y agentes en paralelo en ramas separadas.
- **Frente 1 · Django — TERMINADO.** `backend/sothix_web/` (settings, urls, asgi, middleware `SesionBaseDatos`, `ninja_base.RouterEnHilos`, admin de solo lectura con 11 tablas). `api.py` reescrito con Django Ninja: mismas rutas y mismo JSON (comparado byte a byte en 16 rutas), SSE con generador asíncrono, `Decimal` de Oracle a número, auth 403 → 401 → 422. Alembic sigue dueño de las 20 tablas del motor; Django, de `auth_*`, `django_*` y `lab_observacion`. Sin WhiteNoise (no es asíncrono).
- **Frente 2 · «Mira tu cielo» — TERMINADO.** `tu_cielo.py` en 3 pasos (EXIF → astropy sin red → visión propia + índice difuso), `POST /api/v1/tu-cielo` (5 MB, 413/415/422), lugares y observaciones; página `TuCielo.tsx` con 2 fotos de ejemplo. Nunca guarda la foto; el lugar se redondea a ~1 km y solo con consentimiento.
- **Frente 3 · Autosuficiencia — TERMINADO.** `fuentes.py` (¿responde?, con memoria), `SOTHIX_SIN_RED`, imagen del cielo con respaldo al recorte local (`X-Fuente`), réplica de alertas guardadas en «En vivo» sin tocar métricas, `/api/v1/salud/detalle` y aviso «Funcionando con datos locales», `make precargar-cielo` y `make respaldo`.
- **Frente 4 · Documentación — TERMINADO en fuentes.** RF-30 a RF-35, casos de uso 14 y 15, diccionario de `lab_observacion`, C4 con Django, PDF 4.0, guía personal con la Parte C (secciones 21 a 24).
- **Arreglos de paso:** la Luna salía ~180° corrida (se usaba ICRS baricéntrico; ahora GCRS). astropy sin descargar IERS (`auto_max_age=None`).
- **Pruebas:** 74 backend + 17 interfaz en verde.
- **Pendiente:** precargar la caché del cielo con internet, regenerar PDF y capturas, `make coherencia`, prueba sin wifi completa, instalación en la Ubuntu del compañero, etiquetas `v4.0-rc1` y `v4.0-entrega`.

## Versión 3.1 · Rubin (rama `rubin`; respaldo previo: etiqueta `v3.0-entrega`, que sigue siendo entregable)
Autorizada por el alumno («dale») después de conocer el costo estimado (≈1 día de ingesta + 1–2 de reentrenamiento).
- **Datos — TERMINADO.** API pública de ALeRCE para Rubin (`api-lsst.alerce.online`, sin cuenta ni llave): objetos, curvas, probabilidades y recortes. Licencia: las alertas de Rubin son públicas para todo el mundo y sin embargo (prompt-products.lsst.io/access). 602 objetos de Rubin en Oracle (220 que persisten, 77 asteroides, AGN/SN/VS con curva, 220 detecciones únicas que ALeRCE llama artefacto, 3 de una ingesta en vivo de prueba y 6 de una ingesta en vivo lanzada desde la interfaz a las 15:26). Costo real: ~20 min de ingesta, no un día.
- **Esquema — TERMINADO.** Migración 0006: `band.survey_id` (la g de ZTF y la de Rubin son filtros distintos; códigos 11–16 para Rubin con longitudes de onda de LSSTCam). Migración 0007: tarea `vision_rubin` en `dataset_split`. Flujos nJy → magnitud AB (31.4 − 2.5·log10|f|); `reliability` de Rubin va donde ZTF guarda rb.
- **Hallazgo:** ninguna alerta publicada de Rubin se dispara con reliability < 0.5 (objetos de una sola detección: mínimo 0.502; última detección de los 602 objetos: ninguna < 0.5). Las detecciones anteriores del historial sí pueden ser más bajas (1638 de 12 599); no se sabe si el filtro es de Rubin o de ALeRCE. La etiqueta «falso» de ZTF no existe en Rubin: aquí «falso» = detección única que el clasificador de ALeRCE para Rubin llama bogus (p ≥ 0.9). Por eso el modelo reproduce a ALeRCE en ese lado (AUC muy alto) y la reliability de Rubin es una línea base justa.
- **Visión — TERMINADO.** `sothix/vision_rubin.py` (558 objetos etiquetados: 341 reales, 217 falsos; 389/84/85). Prueba (AUC): red de ZTF sin reentrenar 0.793 (en ZTF: 0.985) → cambio de dominio; reliability de Rubin 0.800; logística 0.677; red desde cero 0.997 (elegida por validación, 0.989); red de ZTF ajustada 0.991. Entrenar los cinco: 40 s en CPU.
- **Agente, en vivo, API e interfaz — TERMINADO.** Cada survey con su modelo de visión y su prevalencia en Bayes; el clasificador de curvas y el detector de rarezas (entrenados con ZTF) NO se aplican a Rubin hasta validarlos. «Ingerir de Rubin» en el centro en vivo (probado con datos reales), etiqueta ZTF/Rubin en panel, ficha y vista rápida, rombos verdes para Rubin en el explorador, curva con los 6 filtros, sección de Rubin en «Modelos». Candidatos regenerados: Rubin 246 pendientes / 338 descartados; el plan de esta noche incluye 8 de Rubin.
- **Pruebas:** 62 backend + 13 interfaz en verde (nuevas: `tests/test_rubin.py` y 2 en `v3.test.tsx`). Arreglo de paso: `scripts/demo.sh` escribía el pid de la API en una ruta equivocada y `scripts/apagar.sh` no la detenía.
- **Objetivos ajustados (avisar al alumno):** objetivo general y específicos 1 y 2 ahora mencionan Rubin (el 2: «medir y corregir su desempeño en otro telescopio»).
- **Documentación:** versión 3.1 (portada, encabezado, historial), sección «Rubin: ¿sirve la red de ZTF en otro telescopio?», RF-28 y RF-29, referencias verificadas nuevas (política de datos de Rubin, LSSTCam, cliente multisurvey de ALeRCE).
- **Navegación y guía (18-nov tarde) — TERMINADO.** Guía personal de 23 páginas: mapa del código, atajos de VS Code, «¿dónde está el modelo de lenguaje? En ningún lado» (comprobado con grep: 0 coincidencias), DBeaver y consola como pro, la app con sus atajos y 12 ejercicios por historia de usuario con soluciones calculadas de la base. `.vscode/` (tareas, depurador de la API, búsqueda sin carpetas generadas), `scripts/sql.sh` y `make sql` (SQL*Plus de solo lectura, UTF-8, mensajes en español), `scripts/sql/navegacion.sql` (15 consultas comprobadas con el usuario de lectura; el DELETE falla con ORA-41900).
- **Arreglo:** el resumen del agente decía «curva sin curva suficiente para medirlo»; ahora dice «rareza sin medir en Rubin» o «sin mediciones suficientes para medir su rareza». Capturas retomadas.
- **Limpieza (decisión del alumno, 18-nov 16:2x):** se borraron solo los PDF y guías viejas (documento v1 del Escritorio; documentos v2–v3 y guías v1–v3 de Respaldo_SothiX). Se conservan las carpetas y zips de entrega v1–v3, los zips de código v1–v3 (traen la guía con contraseñas) y `~/Escritorio/Proyecto/SothiX_v1_entrega`. La guía personal ya no se rastrea en git; el historial anterior (10 commits con la guía) se dejó así por decisión del alumno: repositorio solo local, sin push. Si algún día se sube, antes hay que limpiarlo o cambiar las contraseñas.
- **Límite conocido (no se cambió):** «¿Qué es una supernova?» responde «no lo sé» (0.29 < 0.45) y «Explícame qué es una supernova» sí (0.51): «que» aparece en casi todas las intenciones. Mejorarlo exige más frases de entrenamiento y volver a medir; queda como ejercicio 7 de la guía.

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

## Pendiente (decisiones del alumno)
- JPL (aproximaciones cercanas): su política exige un contacto en el User-Agent. El «dale» no dijo cuál; no se usó el correo del alumno. Falta que diga qué contacto poner.
- El visor Aladin solo funciona cuando los servidores de teselas del CDS respondan (hoy no responden).

## Pendiente (fuera de nuestro alcance)
- Clasificar curvas de luz de Rubin: ALeRCE aún no publica etiquetas de curvas para Rubin.
- Fuente de San Pedro Mártir (astrossp.unam.mx) no respondió al verificar; no se cita en el PDF.

## Cómo continuar
`make oracle-up && make demo`; para regenerar todo: `make entrenar candidatos docs entrega guia`.
Rubin: `cd backend && uv run --no-sync python -m sothix.cli rubin` (ingesta) y `uv run --no-sync python -m sothix.vision_rubin` (entrenar).
