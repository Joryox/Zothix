# Objetivos

## Propósito

**{{ obj.proposito }}**

{{ obj.para_quien }}

## Objetivo general

{{ obj.general }}

## Objetivos específicos

Son cuatro. Los tres primeros son los tres verbos del sistema: **Ve**, **Reconoce** y **Explica**. El cuarto es el servidor. Cada uno tiene una o más metas que se pueden medir y dice dónde se comprueban.

{% for o in obj.especificos %}
**{{ o.id }}. {{ o.titulo }}** (paso{{ "s" if o.pasos|length > 1 }} {{ o.pasos|join(", ") }}). {{ o.texto }}

{% for m in o.metas %}
- *Meta{{ " " ~ loop.index if o.metas|length > 1 }}:* {{ m }}.
{% endfor %}
- *Dónde se comprueba:* {{ o.donde }}.

{% endfor %}

## Lo que se logró

La tabla compara cada meta con lo medido. La columna «Medido» se llena sola al generar el documento con las métricas de `docs/generado/` (comandos `make entrenar`, `make evaluar` y `python -m docgen.servidor`); si una meta no se alcanza, la tabla lo dice.

{{ tabla("Metas de los objetivos específicos y lo medido", ["Id", "Objetivo", "Meta", "Medido", "Resultado"], filas_obj(), clase="obj compacta") }}

{% if rec.get("simulados") and rec.simulados.tasa < 0.95 %}
{{ nota("La primera meta de E2 se refiere a cielos con 10 o más estrellas visibles. Con menos estrellas el reconocimiento es más difícil: de 5 a 9 estrellas apenas hay triángulos para comparar, y el sistema prefiere decir «no pude reconocer» antes que arriesgar una respuesta equivocada. Contando también esos cielos, la tasa es " ~ pct(rec.simulados.tasa) ~ ". Lo importante es que ninguno de los " ~ rec.simulados.casos ~ " cielos se reconoció con la orientación equivocada.", "Sobre la primera meta de E2") }}
{% endif %}

{% if rec.get("luna") %}{% set x = rec.luna.examen %}{% if not logros.E2[1][1] %}
{{ nota("La meta se fijó antes de medir: encontrarla en 18 de 20 fotos. La encontró en " ~ x.solo_foto.reconocidas ~ ", así que <strong>no se alcanzó</strong>. Falló con neblina, muy cerca del horizonte, cuando era un hilo muy delgado y entre las hojas de un árbol. El programa no se corrigió con esas fotos, porque entonces dejarían de servir como examen. La otra parte sí se cumplió: a ningún foco le aseguró que fuera la Luna. El detalle está en el capítulo 8, paso 4.", "Sobre la meta de la Luna") }}
{% endif %}{% endif %}

{% if rec.get("sol") %}{% set x = rec.sol %}{% set uno = sol.primero %}
{{ nota("Hubo dos exámenes, cada uno con 40 fotos que el programa nunca había visto y con la misma meta: encontrarlo en 18 de 20. En el primero el sistema usaba reglas escritas a mano y encontró el Sol en " ~ uno.solo_foto.reconocidos ~ ". Se cambió la forma de hacerlo: ahora deciden tres redes neuronales que aprendieron con " ~ num(sol.fotos) ~ " fotos. En el segundo lo encontró en " ~ x.solo_foto.reconocidos ~ ", así que " ~ ("<strong>se alcanzó</strong>" if logros.E2[3][1] else "<strong>no se alcanzó</strong>") ~ ". Con más fotos, en la validación cruzada, encuentra el " ~ pct(sol.cruzada.encontrados / sol.soles_de_dia, 0) ~ ". El detalle está en el capítulo 8, paso 4.", "Sobre la meta del Sol") }}
{% endif %}

Cada requisito del capítulo 4 dice a qué objetivo pertenece, y la matriz de trazabilidad (anexo B) une cada objetivo con su requisito, su archivo y su prueba automática.
