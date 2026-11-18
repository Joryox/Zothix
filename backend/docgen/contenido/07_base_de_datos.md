# 7. Base de datos

La base es **Oracle AI Database Free** (versión 23.26, familia 26ai) en el contenedor Docker `oracle23c`. SothiX usa un esquema propio llamado `SOTHIX` dentro de la base conectable `FREEPDB1`, sin tocar los demás esquemas del contenedor. El esquema contiene {{ esquema | length }} tablas y se crea con migraciones versionadas de Alembic; el diagrama entidad-relación, el diccionario de datos y las pruebas leen la base real, nunca un dibujo a mano.

## 7.1 Modelo conceptual

{{ figura('modelo_conceptual', 'Modelo conceptual de SothiX', 'Elaboración propia.', 'Un objeto astronómico agrupa detecciones; cada detección tiene tres recortes; los modelos producen predicciones; el agente convierte predicciones en candidatos y los candidatos en planes.') }}

## 7.2 Modelo entidad-relación

{{ figura('er', 'Diagrama entidad-relación generado desde Oracle', 'Elaboración propia, generado por docgen/diagramas.py a partir del esquema real de Oracle.', 'PK: llave primaria; FK: llave foránea. Una prueba automática (test_diagrama_er_es_identico_a_la_base) falla si el diagrama guardado y la base difieren.', '100%', '20cm') }}

## 7.3 Normalización

Una tabla está en **primera forma normal (1FN)** si cada celda guarda un solo valor y no hay grupos repetidos; en **segunda (2FN)** si, además, cada columna depende de toda la llave y no de una parte; y en **tercera (3FN)** si ninguna columna depende de otra columna que no sea la llave. Estos son ejemplos con las tablas reales:

- **1FN.** La tabla `detection` guarda una medición por fila (`mjd`, `mag`, `mag_err`), no una lista de magnitudes en una celda. Los filtros no se repiten como columnas `mag_g`, `mag_r`, `mag_i`: son filas con `band_id`.
- **2FN.** `dataset_split` tiene llave compuesta (`object_id`, `task`). Su columna `split` depende de ambas, porque un mismo objeto puede estar en entrenamiento para una tarea y en prueba para otra; si dependiera solo del objeto, sería una violación. Las demás tablas usan una llave sustituta simple (`id`), de modo que cumplen 2FN de forma directa.
- **3FN.** El nombre del filtro vive en `band`, no en cada detección; el nombre de la clase vive en `class_label` y se referencia desde `broker_classification`; las coordenadas del observatorio están en `observatory` y `observation_plan` solo guarda `observatory_id`. Así, cambiar el nombre de un observatorio es un solo `UPDATE`.

**Desnormalizaciones justificadas.**

{{ tabla('Desnormalizaciones deliberadas', ['Dato', 'Dónde', 'Justificación'], [['n_det, first_mjd, last_mjd', 'astro_object', 'Se pueden derivar de detection, pero el panel los consulta constantemente; guardarlos evita agrupar miles de filas en cada petición.'], ['p_real y anomaly_score', 'candidate', 'Es una fotografía de lo que sabía el agente al decidir; sirve de auditoría aunque después se reentrene un modelo.'], ['metrics, params, reasoning, explanation', 'ml_model, observation_plan, candidate, prediction', 'Documentos JSON de estructura variable que nunca se filtran por columna; guardarlos como tablas aparte no aportaría.'], ['fits_gz', 'stamp', 'La imagen es un objeto opaco (BLOB); su contenido no se descompone en columnas.']], 'Elaboración propia.') }}

## 7.4 Diccionario de datos

{% for tb, v in esquema.items() %}
{{ tabla('Tabla ' ~ tb ~ ': ' ~ desc[tb]['_'], ['Columna', 'Tipo', 'Nulo', 'Llave', 'Descripción'], filas_dic(tb), 'Esquema real de Oracle leído con SQLAlchemy y descripciones de docs/fuentes/descripciones_columnas.yaml.', clase='dic') }}

{% endfor %}

## 7.5 Índices y restricciones

{{ tabla('Índices (incluye los de llaves únicas)', ['Tabla', 'Índice', 'Columnas', 'Tipo'], filas_ind(), 'Esquema real de Oracle.', 'Los índices con nombre SYS_C… los crea Oracle para las llaves primarias y únicas.', clase='dic') }}

{{ tabla('Restricciones de verificación (CHECK)', ['Tabla', 'Nombre', 'Condición'], filas_chk(), 'Esquema real de Oracle.', clase='dic') }}

## 7.6 Cómo consultar la base

La base se puede explorar con **DBeaver** (conexión de tipo Oracle, host `127.0.0.1`, puerto `1521`, servicio `FREEPDB1`, usuario `SOTHIX_LECTOR`) o con **SQL\*Plus** desde el contenedor. El usuario `SOTHIX_LECTOR` solo puede leer: la prueba `test_lector_no_puede_escribir` comprueba que un `INSERT` es rechazado. Las contraseñas están en el archivo `.env` y en la guía personal, nunca en este documento.
