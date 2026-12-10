# Diseño detallado

## Clases principales

{{ figura('clases', 'Clases principales de servicio', ancho='92%') }}

## Flujos principales

Los participantes de cada secuencia son las carpetas y archivos reales del backend. `make coherencia` lee las etiquetas de estos diagramas y comprueba que cada `GET` o `POST` exista en la API.

{{ figura('secuencia_flujo', 'Secuencia: de la alerta al plan de la noche', ancho='80%', alto='9.6cm') }}

{{ figura('secuencia_revision', 'Secuencia: revisión de un candidato, con el inicio de sesión', ancho='80%', alto='11cm') }}

{{ figura('secuencia_vivo', 'Secuencia: ingesta en vivo y actualización de la interfaz', ancho='80%', alto='10cm') }}

{{ figura('secuencia_pregunta', 'Secuencia: «Pregúntale a SothiX»', ancho='80%', alto='9.4cm') }}

{{ figura('secuencia_tu_cielo', 'Secuencia: «Mira tu cielo» (la foto solo vive en memoria durante la petición)', ancho='82%', alto='11cm') }}

## Actividad y estados

{{ figura('actividad', 'Actividad: canalización de datos', ancho='80%') }}

{{ figura('estados_candidato', 'Estados de un candidato', ancho='76%') }}

Un candidato nace «pendiente» o «descartado» según el agente. Solo una persona con sesión lo pasa a «revisado» o lo descarta; esa decisión se guarda por objeto en la tabla `human_review` y manda sobre la del agente aunque este vuelva a calcular.
