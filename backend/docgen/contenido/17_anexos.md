# Anexo Glosario

{{ tabla('Glosario', ['Término', 'Definición'], filas_glosario(), clase='dic compacta') }}

{{ tabla('Tipos de objetos', ['Código', 'Nombre', 'Qué es'], filas_clases(), clase='dic compacta') }}

# Anexo Referencias

{% for k, r in refs | dictsort %}
<p class="ref">{{ e(r.apa) }}</p>
{% endfor %}
{% if refs_no %}

{{ nota('Las referencias se comprobaron automáticamente al generar el documento. No se cita la que no respondió en esa comprobación: ' ~ (refs_no | join(', ')) ~ '.') }}
{% endif %}

# Anexo Matriz de trazabilidad

{{ tabla('Requisito → historia → caso de uso → componente → prueba', ['Requisito', 'Historia', 'Caso', 'Componente', 'Prueba', 'Existen'], traz, clase='dic traz') }}

# Anexo Temarios

{{ tabla('Inteligencia artificial: temas del programa SCC-1012 del TecNM y dónde se aplican', ['Tema', 'Contenido', 'Dónde se aplica', 'Archivo'], filas_ia(), clase='dic ids compacta') }}

{{ tabla('Temas de visión por computadora y machine learning aplicados en el sistema', ['Tema', 'Dónde se aplica', 'Archivo'], filas_vcml(), clase='dic compacta') }}

# Anexo Comandos de la base de datos

```
docker exec -it oracle23c sqlplus SOTHIX_LECTOR/<contraseña>@//localhost:1521/FREEPDB1
SQL> SELECT table_name FROM all_tables WHERE owner = 'SOTHIX' ORDER BY 1;
SQL> DESC sothix.detection;
SQL> SELECT c.name, COUNT(*) FROM sothix.broker_classification b
       JOIN sothix.class_label c ON c.id = b.class_id
      WHERE b.ranking = 1 GROUP BY c.name ORDER BY 2 DESC;
SQL> SELECT o.oid, ROUND(k.priority, 3) FROM sothix.candidate k
       JOIN sothix.astro_object o ON o.id = k.object_id
      WHERE k.status = 'pendiente' ORDER BY k.priority DESC FETCH FIRST 10 ROWS ONLY;
```
