# Diseño detallado

## Clases principales

{{ figura('clases', 'Clases principales de servicio', ancho='92%') }}

## Flujos principales

{{ figura('secuencia_flujo', 'Secuencia: de la alerta al plan de la noche', ancho='96%') }}

{{ figura('secuencia_revision', 'Secuencia: revisión de un candidato', ancho='86%') }}

{{ figura('secuencia_vivo', 'Secuencia: ingesta en vivo y actualización de la interfaz', ancho='96%') }}

{{ figura('secuencia_pregunta', 'Secuencia: «Pregúntale a SothiX»', ancho='90%') }}

## Actividad y estados

{{ figura('actividad', 'Actividad: canalización de datos', ancho='96%') }}

{{ figura('estados_candidato', 'Estados de un candidato', ancho='86%') }}

Un candidato nace «pendiente» o «descartado» según el agente. Solo una persona con sesión lo pasa a «revisado» o lo descarta; esa decisión se guarda por objeto en la tabla `human_review` y manda sobre la del agente aunque este vuelva a calcular.
