# 13. Pruebas

## 13.1 Plan

Se prueba en tres niveles: **unitarias** (funciones puras como la normalización, el motor de reglas y el planificador), de **integración** (Oracle real, la API, la ingesta con un servicio simulado) y de **interfaz** (componentes de React y requisitos de accesibilidad y adaptación). Las pruebas del backend usan pytest y las del frontend, Vitest. Los resultados de este capítulo salen de una ejecución real hecha al generar el documento.

{{ tabla('Resumen de ejecución', ['Conjunto', 'Pruebas', 'Pasaron', 'Fallaron', 'Omitidas'], pruebas.resumen, 'Ejecución de pytest y Vitest registrada en docs/generado/resultados_pruebas.json.') }}

## 13.2 Casos de prueba y resultados

{{ tabla('Casos de prueba ejecutados', ['Conjunto', 'Caso', 'Resultado'], pruebas.casos, 'Ejecución de pytest y Vitest.', 'Los nombres describen la conducta que se verifica.', clase='dic') }}

## 13.3 Análisis

Las pruebas que más protegen el proyecto son tres. La primera compara el esquema de Oracle con los modelos y con el diagrama guardado: si alguien cambia la base y no regenera el diagrama, falla. La segunda calcula la razón de contraste de todos los colores en modo claro y oscuro, incluida la transparencia del vidrio, y falla si alguno baja de 4.5:1. La tercera recorre el código buscando cualquier envío a catálogos oficiales y falla si lo encuentra. La cobertura medida no se reporta como porcentaje porque no se midió; el criterio fue cubrir los requisitos (anexo A) y no el número de líneas.
