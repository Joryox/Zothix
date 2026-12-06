# Gestión del proyecto

Proceso **iterativo e incremental** ordenado por valor: base de datos e ingesta, modelos, agente, interfaz y documentación (versión 1); después, comprensión de la interfaz, documentación profesional, «Cómo piensa SothiX», mapa y reto (versión 2). Después vinieron las correcciones, el centro en vivo, el explorador, la galería y la conversación (versión 3) y la conexión con Rubin (versión 3.1, autorizada por el alumno con su costo). Cada versión quedó etiquetada (`v1.0-entrega`, `v2.0-entrega`, `v3.0-entrega`) antes de empezar la siguiente, y cada paso se guardó en un commit pequeño.

El historial completo quedó en el repositorio de git: {{ commits | length }} cambios registrados entre el {{ commits[0][0][:10] }} y el {{ commits[-1][0][:10] }}, cada uno con su fecha y una descripción breve.
