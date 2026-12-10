# Datos y base de datos

La base es **Oracle AI Database 26ai Free** (23.26) en el contenedor Docker `oracle23c`. El sistema usa su propio esquema, `SOTHIX`, en la base conectable `FREEPDB1`, sin tocar los demás esquemas del contenedor. Hay {{ esquema | length }} tablas del sistema: {{ esquema | reject('in', ['lab_observacion']) | list | length }} del motor de IA, creadas con migraciones de Alembic, y `lab_observacion` (observaciones ciudadanas de «Mira tu cielo»), creada con las migraciones de Django. Las tablas internas de Django para el administrador (`auth_*`, `django_*`) no son parte del modelo de datos y no se muestran. El diagrama entidad-relación y el diccionario de datos se leen de la base real cada vez que se genera este documento (`backend/sothix/models/esquema.py`).

## Modelo conceptual

El modelo conceptual muestra las cosas que el sistema guarda y cómo se relacionan, sin detalles técnicos.

{{ figura('modelo_conceptual', 'Modelo conceptual', ancho='86%') }}

## Modelo entidad-relación

El **diagrama entidad-relación** muestra cada tabla con sus columnas. Una **llave primaria** (PK) identifica cada fila; una **llave foránea** (FK) apunta a la fila de otra tabla.

{{ figura('er', 'Diagrama entidad-relación generado desde Oracle (PK: llave primaria; FK: llave foránea)', ancho='100%', alto='19.5cm') }}

{{ nota('<code>make coherencia</code> compara este diagrama con la base real y falla si difieren, y la prueba <code>test_modelos_y_base_coinciden</code> (tests/test_db_y_api.py) compara las tablas del código con las de Oracle.') }}

## Normalización

**Normalizar** es repartir los datos en tablas para que cada dato se guarde una sola vez.

- **Primera forma normal (cada celda, un solo valor).** `detection` guarda una medición por fila; los filtros no se repiten como columnas `mag_g`, `mag_r`, `mag_i`, sino que son filas con `band_id`.
- **Segunda forma normal (todo depende de la llave completa).** `dataset_split` tiene llave compuesta (`object_id`, `task`) y su columna `split` depende de ambas: un objeto puede estar en entrenamiento para una tarea y en prueba para otra. Las demás tablas usan llave simple.
- **Tercera forma normal (nada depende de algo que no sea la llave).** El nombre del filtro vive en `band`, el de la clase en `class_label` y las coordenadas del observatorio en `observatory`; las demás tablas solo guardan su identificador.

Se desnormalizó a propósito en cuatro casos, siempre con una razón:

- **Totales y fechas del objeto** (número de detecciones y primera y última fecha). Se pueden derivar de las mediciones, pero el panel los consulta siempre.
- **Probabilidad de ser real y puntaje de rareza del candidato.** Son una fotografía de lo que sabía el agente al decidir y sirven de auditoría.
- **Documentos JSON** (métricas, parámetros, razonamiento y constelaciones de una observación). Su estructura varía y no se filtran por columna.
- **Imagen comprimida** de cada recorte, guardada como objeto opaco (BLOB).

## Diccionario de datos

Cada tabla se describe con su propósito y sus columnas (tipo, llaves y si admite valores vacíos). El detalle se lee de la base real al generar este documento.

{% for tb, v in esquema.items() %}
{{ dic_lista(tb) }}

{% endfor %}

## Índices y restricciones

Las llaves foráneas y las columnas que más se consultan tienen índice ({{ esquema.values() | map(attribute='indices') | map('length') | sum }} en total), y los identificadores externos, como el del objeto en el telescopio, son únicos para que repetir una ingesta no duplique datos. Además, {{ esquema.values() | map(attribute='checks') | map('length') | sum }} restricciones de verificación (CHECK) protegen los valores permitidos: las coordenadas en sus rangos, el estado de un candidato (pendiente, revisado o descartado) y la partición de un objeto (entrenamiento, validación o prueba).

## Acceso

El usuario `SOTHIX_LECTOR` solo puede leer y no ve las tablas de cuentas y sesiones (permisos en `scripts/db_lector.sh`). Desde el navegador, el administrador de Django (`/api/admin/`) muestra las tablas en modo de solo lectura a quien tenga una cuenta de administrador (`backend/sothix_web/admin.py`). Conexión: host `127.0.0.1`, puerto `1521`, servicio `FREEPDB1`. Las contraseñas están en el archivo `.env`, que no se sube al repositorio. `make sql` abre una consola de solo lectura.
