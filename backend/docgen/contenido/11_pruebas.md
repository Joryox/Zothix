# Pruebas y resultados

Este capítulo responde «¿cómo se sabe que funciona?». Hay dos tipos de comprobación: las **pruebas automáticas**, que revisan que cada parte haga lo que dice, y las **mediciones**, que dicen qué tan bien lo hace.

## Pruebas automáticas

Se ejecutan con `make test`: pytest para el servidor (con la base Oracle real) y Vitest para la interfaz. Cada requisito tiene al menos una prueba (anexo B).

{% if pruebas.resumen %}
{{ tabla("Resultado de las pruebas automáticas al generar este documento", ["Parte", "Pruebas", "Pasan", "Fallan", "Omitidas"], pruebas.resumen, clase="compacta") }}

{{ resumen_pruebas() }}
{% endif %}

Algunas pruebas importantes:

- **El análisis completo** (`tests/test_analisis.py` y `tests/test_api.py`): una foto simulada pasa por los 5 pasos y se reconoce; una foto de día y un documento se rechazan con su motivo; si la brújula se equivoca mucho, se busca a ciegas; el resultado se guarda en Oracle sin la foto y el lugar solo con permiso, redondeado.
- **El reconocimiento** (`tests/test_reconocimiento.py`): cielos simulados se reconocen a ciegas y con brújula; puntos puestos al azar **no** se reconocen y con pocas estrellas dice que no (el sistema no inventa).
- **Los modelos** (`tests/test_segmentacion.py`): aprenden con fotos de ejemplo, se guardan en Oracle como bytes y se recuperan iguales.
- **El servidor de AWS** (`tests/test_despliegue.py`): solo Caddy publica puertos, la API no corre como administrador, los secretos solo viven en `.env` y el orden de arranque es el correcto.
- **Los modelos viajan al servidor tal cual** (`tests/test_api.py`): exportar e importar un modelo conserva sus bytes y sus métricas.

## Mediciones

Las cifras del capítulo 8 salen de dos comandos que cualquiera puede repetir:

- `make entrenar` (`python manage.py entrenar_segmentacion`): entrena los modelos del paso 2 y los mide con las fotografías de prueba. Escribe `docs/generado/segmentacion.json`.
- `make evaluar` (`python manage.py evaluar`, semilla {{ rec.semilla|default(7) }}): mide el reconocimiento con {{ rec.simulados.casos if rec.get("simulados") else 300 }} cielos simulados y con las fotografías reales. Escribe `docs/generado/reconocimiento.json`.
- `python -m docgen.servidor https://<dominio>`: mide el servidor en línea desde fuera. Escribe `docs/generado/servidor.json`.

## Los objetivos, medidos

{{ tabla("Objetivos específicos: meta y resultado medido", ["Id", "Objetivo", "Meta", "Medido", "Resultado"], filas_obj(), clase="obj compacta") }}

{% if servidor.get("fotos") %}
{% for f in servidor.fotos %}- `{{ f.foto }}`: respuesta {{ f.estado }} en {{ "%.1f"|format(f.segundos_total) }} s ({{ f.segundos_servidor }} s dentro del servidor), {{ "reconocida" if f.reconocida else "no reconocida" }}.
{% endfor %}
{% endif %}

## Coherencia del documento con el sistema

`make coherencia` (`backend/docgen/coherencia.py`) revisa que este documento diga la verdad sobre el sistema:

- Las tablas de Oracle coinciden con los modelos de Django, y el diagrama entidad-relación tiene las mismas tablas y relaciones que Oracle.
- Cada columna de Oracle tiene su descripción en el diccionario de datos.
- Cada ruta de la API aparece en el documento, y cada ruta que nombran los diagramas de secuencia existe.
- Cada archivo que cita el documento existe, y cada requisito tiene su archivo y su prueba.
- Hay exactamente un objetivo general y cuatro específicos, y cada requisito apunta a uno de ellos.
- Hay captura de las 5 pantallas.
- No aparecen las frases confusas de la lista `PROHIBIDAS` (por ejemplo, decir que cada persona tiene «un cielo» propio, o usar «web» como sustantivo).
