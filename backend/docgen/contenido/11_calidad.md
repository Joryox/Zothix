# Calidad y pruebas

## Plan

Se prueba en tres niveles: **unitarias** (normalización, reglas, Bayes, planificador, contraseñas), de **integración** (Oracle real, API, sesión, ingesta con servicio simulado) y de **interfaz** (componentes de React y requisitos de accesibilidad). El backend usa pytest y el frontend, Vitest. Las pruebas de «Mira tu cielo» generan fotos sintéticas con estrellas y metadatos EXIF conocidos, y las de autosuficiencia simulan la falta de red. Además, ruff y ESLint revisan el estilo y TypeScript, los tipos.

{{ tabla('Resultado de la ejecución', ['Conjunto', 'Pruebas', 'Pasaron', 'Fallaron', 'Omitidas'], pruebas.resumen) }}

## Casos

Las pruebas automáticas cubren, entre otras cosas:

{{ resumen_pruebas() }}

La lista completa de casos está en el código, en las carpetas de pruebas del backend y del frontend, y se ejecuta con `make test`.

## Verificación de la documentación

Al generar este documento, un guion comprueba automáticamente que cada componente y cada prueba de la matriz de trazabilidad existen, lee de Oracle el esquema y las cifras, toma las métricas de los resultados guardados y abre cada fuente bibliográfica. Las pruebas que más protegen el proyecto: la que compara el diagrama entidad-relación con la base, la que calcula el contraste de todos los colores, la que comprueba que toda clase tenga nombre en español y la que verifica que el modelo principal se eligió con validación.
