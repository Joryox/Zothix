# Diseño detallado

## Clases principales

El motor está escrito sobre todo con funciones; las pocas clases que tiene son las de este diagrama. Los dos recuadros marcados «módulo» son archivos de funciones, no clases.

{{ figura('clases', 'Clases y módulos principales del motor', ancho='92%') }}

## Diagramas de secuencia

Un **diagrama de secuencia** muestra, de arriba abajo, qué mensajes se envían las partes del sistema para cumplir una tarea. Los participantes son las carpetas y archivos reales del servidor, y cada `GET` o `POST` escrito en una flecha es una ruta real de la API bajo `/api/v1`: `make coherencia` lee estas etiquetas y comprueba que cada ruta exista.

{{ figura('secuencia_flujo', 'Secuencia: de la alerta al plan de la noche (comandos de terminal)', ancho='80%', alto='9.6cm') }}

{{ figura('secuencia_revision', 'Secuencia: revisión de un candidato, con el inicio de sesión', ancho='80%', alto='11cm') }}

{{ figura('secuencia_vivo', 'Secuencia: ingesta en vivo y actualización de la interfaz', ancho='80%', alto='10cm') }}

{{ figura('secuencia_pregunta', 'Secuencia: «Pregúntale a SothiX»', ancho='80%', alto='9.4cm') }}

{{ figura('secuencia_tu_cielo', 'Secuencia: «Mira tu cielo» (la foto solo vive en memoria durante la petición)', ancho='82%', alto='11cm') }}

## Diagrama de flujo

El **diagrama de flujo** (diagrama de actividad en UML) muestra el orden de los pasos que convierten las alertas en un plan revisado por una persona. Cada paso es un comando o una pantalla.

{{ figura('actividad', 'Flujo de trabajo: de la descarga de alertas a la revisión humana', ancho='92%') }}

## Estados de un candidato

{{ figura('estados_candidato', 'Estados de un candidato', ancho='76%') }}

Un candidato nace «pendiente» o «descartado» según lo que decida el agente (`evaluar_objeto()` en `backend/sothix/services/pipeline.py`). Solo una persona con sesión lo pasa a «revisado», lo descarta o lo regresa a «pendiente»; esa decisión se guarda en la tabla `human_review` y manda sobre la del agente aunque este vuelva a calcular.
