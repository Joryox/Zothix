# Datos y base de datos

La base es **Oracle AI Database Free** (versión 23.26, familia 26ai) en el contenedor Docker `oracle23c`. SothiX usa su propio esquema, `SOTHIX`, en la base conectable `FREEPDB1`, sin tocar los demás esquemas del contenedor. Hay {{ esquema | length }} tablas creadas con migraciones de Alembic. El diagrama entidad-relación y el diccionario se leen de la base real.

## Modelo conceptual

{{ figura('modelo_conceptual', 'Modelo conceptual', ancho='86%') }}

## Modelo entidad-relación

{{ figura('er', 'Diagrama entidad-relación generado desde Oracle (PK: llave primaria; FK: llave foránea)', ancho='100%', alto='19.5cm') }}

{{ nota('Una prueba automática compara este diagrama con la base real y falla si difieren, así que no puede quedar desactualizado sin que se note.') }}

## Normalización

- **Primera forma normal (cada celda, un solo valor).** `detection` guarda una medición por fila; los filtros no se repiten como columnas `mag_g`, `mag_r`, `mag_i`, sino que son filas con `band_id`.
- **Segunda forma normal (todo depende de la llave completa).** `dataset_split` tiene llave compuesta (`object_id`, `task`) y su columna `split` depende de ambas: un objeto puede estar en entrenamiento para una tarea y en prueba para otra. Las demás tablas usan llave simple.
- **Tercera forma normal (nada depende de algo que no sea la llave).** El nombre del filtro vive en `band`, el de la clase en `class_label` y las coordenadas del observatorio en `observatory`; las demás tablas solo guardan su identificador.

{{ tabla('Desnormalizaciones deliberadas', ['Dato', 'Dónde', 'Motivo'], [
 ['n_det, first_mjd, last_mjd', 'astro_object', 'Derivables de detection, pero el panel los consulta siempre.'],
 ['p_real y anomaly_score', 'candidate', 'Fotografía de lo que sabía el agente al decidir; sirve de auditoría.'],
 ['metrics, params, reasoning', 'ml_model, observation_plan, candidate', 'Documentos JSON de estructura variable que no se filtran por columna.'],
 ['fits_gz', 'stamp', 'La imagen es un objeto opaco (BLOB).']]) }}

## Diccionario de datos

{% for tb, v in esquema.items() %}
{{ tabla('Tabla ' ~ tb ~ ': ' ~ desc[tb]['_'], ['Columna', 'Tipo', 'Nulo', 'Llave', 'Descripción'], filas_dic(tb), clase='dic') }}

{% endfor %}

## Índices y restricciones

{{ tabla('Índices', ['Tabla', 'Índice', 'Columnas', 'Tipo'], filas_ind(), clase='dic') }}

{{ tabla('Restricciones de verificación (CHECK)', ['Tabla', 'Nombre', 'Condición'], filas_chk(), clase='dic') }}

## Acceso

El usuario `SOTHIX_LECTOR` solo puede leer y no ve las tablas de cuentas y sesiones. Conexión: tipo Oracle, host `127.0.0.1`, puerto `1521`, servicio `FREEPDB1`. Los comandos de ejemplo están en el anexo E y las contraseñas, en el archivo `.env`.
