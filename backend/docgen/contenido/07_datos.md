# Base de datos

La base de datos Oracle guarda lo que el sistema sabe (el catálogo del cielo), lo que aprende (las fotos marcadas y los modelos entrenados) y lo que hace (los resultados de cada análisis). **Nunca guarda las fotografías de los usuarios.**

## Las 12 tablas, en 3 grupos

Las tablas se crean con las migraciones de Django desde `backend/sothix_web/models.py`; no hay otro ORM ni SQL escrito a mano. Además de estas 12, Django usa sus propias tablas (`auth_user` para las cuentas, `django_session` para las sesiones, `django_migrations`…).

{{ tabla("Tablas del sistema y número de filas en Oracle al generar este documento", ["Grupo", "Tabla", "Qué guarda", "Filas"], filas_tablas(), clase="compacta") }}

- **Catálogo:** {{ num(catalogo.estrellas) }} estrellas (todas las que se ven a simple vista en un cielo oscuro, hasta magnitud 6), las {{ catalogo.constelaciones }} constelaciones oficiales y las {{ catalogo.lineas }} líneas de sus figuras. Vienen del atlas abierto d3-celestial (licencia BSD-3) y se cargan con `python manage.py cargar_catalogo`. El admin no permite modificarlas. La tabla `ficha` es distinta. Sus textos están en `backend/sothix/setup/fichas.yaml` y `python manage.py cargar_fichas` los lleva a Oracle. El equipo los revisa en el admin, y el sistema solo muestra los que ya aprobó.
- **Análisis:** un registro por fotografía analizada, más las estrellas y constelaciones que se reconocieron en ella, y la Luna, el Sol y los planetas que se marcaron. La columna `visto` de `cuerpo_reconocido` separa lo que el sistema vio de lo que solo calculó. `recomendacion` guarda qué se recomendó buscar, con qué puntaje y por cuál regla. La columna `reconocida` de `analisis` habla solo de las estrellas.
- **Aprendizaje:** las fotos de entrenamiento (el nombre del archivo, su autor, su licencia, su grupo y si es de entrenamiento o de prueba; la imagen está en disco), sus cuadritos marcados como cielo o no cielo, y los modelos entrenados con sus métricas y sus parámetros en bytes. Cada vez que se entrena se agregan cuatro filas a `modelo`, una por modelo comparado; las anteriores se conservan como historial y solo una está activa.

## Diagrama entidad-relación

El diagrama se genera del **esquema real de Oracle** (no de un dibujo hecho a mano): `backend/docgen/esquema.py` lee el diccionario de datos de Oracle (`user_tab_columns`, `user_constraints`, `user_indexes`) y `backend/docgen/diagramas.py` lo dibuja con notación de pata de gallo, acomodando las tablas por niveles para que ninguna línea se cruce. Primero va el diagrama general (solo las llaves) y luego uno por grupo con todas las columnas.

Cómo se leen las puntas de cada línea: dos rayitas son «exactamente uno»; un círculo con una rayita, «cero o uno»; un círculo con la pata de gallo (tres dedos), «cero o muchos». Por ejemplo, cada estrella pertenece a exactamente una constelación, y una constelación tiene muchas estrellas. En las cajas, el punto negro marca las columnas que no pueden quedar vacías; PK es la llave primaria (identifica cada fila) y FK, una llave foránea (apunta a otra tabla).

{{ figura("er", "Diagrama entidad-relación general: las 12 tablas y auth_user, con sus llaves", alto="14.2cm") }}

{{ figura("er_catalogo", "Grupo Catálogo: constelaciones, estrellas, líneas de las figuras y fichas") }}

{{ figura("er_analisis", "Grupo Análisis: el resultado de cada fotografía, sin la foto") }}

{{ figura("er_aprendizaje", "Grupo Aprendizaje: fotos de entrenamiento, cuadritos marcados y modelos") }}

## Diccionario de datos

Para cada tabla: sus columnas con el tipo de Oracle, sus llaves y qué guarda cada una. Los tipos y las llaves se leen de Oracle al generar el documento; las descripciones están en `docs/fuentes/descripciones_columnas.yaml`.

{% for grupo, tablas in grupos.items() %}
## Grupo {{ grupo }}

{% for tb in tablas %}
{{ dic_lista(tb) }}
{% endfor %}
{% endfor %}

## Índices

Un índice es una lista ordenada que Oracle usa para encontrar filas rápido, como el índice de un libro. Oracle crea uno por cada llave primaria y cada restricción única; Django agrega uno por cada llave foránea y los que piden los modelos.

{{ tabla("Índices de las tablas del sistema", ["Tabla", "Índice", "Columnas", "Tipo"], filas_ind(), clase="compacta") }}

## Lo que no se guarda

- **La fotografía del usuario.** Se lee en memoria, se analiza y se descarta. La tabla `analisis` guarda solo números: dónde apuntaba la cámara, cuántas estrellas se encontraron y reconocieron, el error y la calidad del cielo.
- **El lugar exacto.** Se guarda solo si el usuario marca «Guardar el lugar aproximado», y redondeado a 0.1° (unos 11 km).
- **Las contraseñas.** Django guarda solo una huella (hash) con el algoritmo scrypt.

## Coincidencia entre el código y la base

`backend/docgen/esquema.py` compara cada modelo de Django con la tabla real de Oracle: que existan las mismas columnas y que coincida si aceptan nulos. Al generar este documento {% if diferencias %}encontró estas diferencias: {{ diferencias|join("; ") }}.{% else %}**no encontró ninguna diferencia**.{% endif %} El comando `make coherencia` repite esta comprobación.
