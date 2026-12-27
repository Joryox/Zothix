# Objetivos

## Propósito

**{{ obj.proposito }}**

{{ obj.para_quien }}

## Objetivo general

{{ obj.general }}

## Objetivos específicos

Son cuatro. Los tres primeros son los tres verbos del sistema: **Ve**, **Reconoce** y **Explica**. El cuarto es el servidor. Cada uno tiene una meta que se puede medir y dice dónde se comprueba.

{% for o in obj.especificos %}
**{{ o.id }}. {{ o.titulo }}** (paso{{ "s" if o.pasos|length > 1 }} {{ o.pasos|join(", ") }}). {{ o.texto }}

- *Meta:* {{ o.meta }}.
- *Dónde se comprueba:* {{ o.donde }}.

{% endfor %}

## Lo que se logró

La tabla compara cada meta con lo medido. La columna «Medido» se llena sola al generar el documento con las métricas de `docs/generado/` (comandos `make entrenar`, `make evaluar` y `python -m docgen.servidor`); si una meta no se alcanza, la tabla lo dice.

{{ tabla("Metas de los objetivos específicos y lo medido", ["Id", "Objetivo", "Meta", "Medido", "Resultado"], filas_obj(), clase="obj compacta") }}

{% if rec.get("simulados") and rec.simulados.tasa < 0.95 %}
{{ nota("La meta de E2 se refiere a cielos con 10 o más estrellas visibles. Con menos estrellas el reconocimiento es más difícil: de 5 a 9 estrellas apenas hay triángulos para comparar, y el sistema prefiere decir «no pude reconocer» antes que arriesgar una respuesta equivocada. Contando también esos cielos, la tasa es " ~ pct(rec.simulados.tasa) ~ ". Lo importante es que ninguno de los " ~ rec.simulados.casos ~ " cielos se reconoció con la orientación equivocada.", "Sobre la meta de E2") }}
{% endif %}

Cada requisito del capítulo 4 dice a qué objetivo pertenece, y la matriz de trazabilidad (anexo B) une cada objetivo con su requisito, su archivo y su prueba automática.
