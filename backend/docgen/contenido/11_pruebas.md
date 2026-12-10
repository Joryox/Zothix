# Pruebas

## Plan de pruebas

Una **prueba automática** es un pequeño programa que usa una parte del sistema y comprueba que el resultado sea el esperado. Se prueba en tres niveles:

- **Unitarias:** una función sola, por ejemplo las reglas del agente, el teorema de Bayes, el planificador, las contraseñas o el filtro «¿es cielo?».
- **De integración:** varias partes juntas, con la base Oracle real, la API, la sesión y la descarga de alertas con un servicio simulado.
- **De interfaz:** los componentes de React y los requisitos de accesibilidad.

El servidor se prueba con **pytest** (carpeta `tests/`) y la interfaz con **Vitest** (carpeta `frontend/src/__tests__/`). Las pruebas de «Mira tu cielo» generan fotos con estrellas y metadatos conocidos; las del filtro «¿es cielo?» usan las 36 fotos de `tests/fotos/`; las de funcionamiento sin conexión simulan que no hay red. Además, ruff y ESLint revisan el estilo del código y TypeScript revisa los tipos. Todo se ejecuta con `make test`.

## Resultado de la ejecución

{{ tabla('Resultado de la última ejecución de las pruebas', ['Conjunto', 'Pruebas', 'Pasaron', 'Fallaron', 'Fallas esperadas (xfail)'], pruebas.resumen) }}

Las dos **fallas esperadas** (*xfail*) son las dos fotos que el filtro «¿es cielo?» no logra rechazar (capítulo 8). Se dejan escritas como pruebas para que el límite quede a la vista: si algún día el filtro mejora, la prueba avisa.

## Qué cubren

Las pruebas automáticas se reparten así:

{{ resumen_pruebas() }}

## Las pruebas que más protegen

- `test_modelos_y_base_coinciden` (`tests/test_db_y_api.py`): las tablas escritas en el código son las mismas que hay en Oracle.
- `test_el_principal_se_elige_con_validacion` (`tests/test_vocabulario.py`): el modelo principal de cada tarea se eligió con validación y no con prueba.
- `test_toda_clase_de_la_base_tiene_nombre_en_espanol` (`tests/test_vocabulario.py`): ninguna clase llega a la pantalla sin traducir.
- `test_contraste_claro` (`tests/test_contraste.py`): todos los colores de texto cumplen el contraste mínimo.
- `test_guarda_observacion_sin_foto` (`tests/test_tu_cielo.py`): «Mira tu cielo» guarda la observación sin la foto y con el lugar redondeado.
- `test_lector_no_puede_escribir` (`tests/test_db_y_api.py`): el usuario de solo lectura de Oracle no puede modificar datos.

## Comprobación de este documento

Al generar este documento se leen de Oracle el esquema y las cifras, se toman las métricas de los resultados guardados y se comprueba que cada archivo y cada prueba de la matriz de trazabilidad existan. Después, `make coherencia` (`backend/docgen/coherencia.py`) revisa que:

- la base real coincida con las tablas del código y con el diagrama entidad-relación;
- cada columna tenga su descripción en el diccionario de datos;
- cada requisito apunte a un archivo y a una prueba que existen;
- cada ruta de la API y cada tabla de la base aparezcan en este documento;
- cada ruta escrita en los diagramas de secuencia exista en la API;
- cada archivo citado en el texto exista en el proyecto;
- estén las capturas de las siete pantallas y el documento tenga entre 50 y 80 páginas.
