# 17. Conclusiones, trabajo futuro, glosario y referencias

## 17.1 Conclusiones

SothiX integra en una sola cadena las dos materias: con datos públicos reales ({{ d.objetos }} objetos, {{ d.detecciones }} detecciones) entrena modelos de visión y de aprendizaje automático, los compara con líneas base y reporta sus errores, y encima de ellos construye un agente que razona con reglas, probabilidad y lógica difusa y que planifica con búsqueda. {% set v = m.vision %}{% set c = m.curvas %}En visión, la red alcanzó un AUC de {{ '%.3f' % v.cnn.auc_roc }} en prueba frente a {{ '%.3f' % v.base_logistica.auc_roc }} de la línea logística; en curvas de luz, el bosque aleatorio logró un F1 macro de {{ '%.3f' % c.random_forest.f1_macro }} frente a {{ '%.3f' % c.base_logistica.f1_macro }}. Estas cifras describen la muestra y las etiquetas descritas, y las diferencias pequeñas no son concluyentes. La base Oracle está normalizada hasta tercera forma normal y su diagrama coincide con ella por construcción y por prueba. El sistema cumple el objetivo de ordenar candidatos para revisión humana y de proponer un plan de observación respetando altura, Luna y noche astronómica.

## 17.2 Trabajo futuro

- Conectar el sistema a alertas de Rubin por los mismos brokers.
- Conseguir etiquetas de verdad de campo (por ejemplo, objetos clasificados espectroscópicamente) para medir precisión científica real.
- Calibrar con astrónomos los supuestos expertos del agente.
- Incorporar el flujo de alertas en tiempo real y el reentrenamiento programado.
- Desplegar en un servidor con HTTPS y dominio.
- Ampliar el planificador con tiempos de exposición por magnitud y tiempo de apuntado.

## 17.3 Glosario

{{ tabla('Glosario', ['Término', 'Definición'], [[g.t, g.d] for g in glosario], 'Elaboración propia.', clase='dic') }}

## 17.4 Referencias

Todas las fuentes se abrieron y comprobaron con un guion automático (docgen/referencias.py) el día de generación del documento: responden y contienen el título y el primer autor esperados.{% if refs_no %} No pudieron abrirse en esta ejecución y por eso no se citan: {{ refs_no | join(', ') }}.{% endif %}

{% for k, r in refs | dictsort %}
<p class="ref" style="text-indent:-1.27cm; margin-left:1.27cm; text-align:left">{{ e(r.apa) }}</p>
{% endfor %}

# Anexo A. Matriz de trazabilidad

{{ tabla('Matriz de trazabilidad: requisito → historia → caso de uso → componente → prueba', ['Requisito', 'Historia', 'Caso de uso', 'Componente', 'Prueba', 'Existen'], traz, 'docs/fuentes/requisitos.yaml.', 'La columna «Existen» la calcula el generador: si falta un componente o una prueba, el documento no se genera.', clase='dic') }}

# Anexo B. Comandos de consulta a la base

Con el contenedor encendido, desde la terminal (los valores de usuario y contraseña están en `.env`):

```
docker exec -it oracle23c sqlplus SOTHIX_LECTOR/<contraseña>@//localhost:1521/FREEPDB1
SQL> SELECT table_name FROM user_tables;
SQL> DESC detection;
SQL> SELECT class_label.name, COUNT(*) FROM broker_classification
       JOIN class_label ON class_label.id = broker_classification.class_id
      WHERE ranking = 1 GROUP BY class_label.name ORDER BY 2 DESC;
SQL> SELECT oid, priority FROM candidate JOIN astro_object ON astro_object.id = candidate.object_id
      WHERE status = 'pendiente' ORDER BY priority DESC FETCH FIRST 10 ROWS ONLY;
```
