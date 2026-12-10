# Anexo Glosario

Términos usados en el sistema y en este documento, explicados con palabras sencillas.

{{ lista_def(filas_glosario()) }}

## Tipos de objetos

{{ lista_def(pares_clases()) }}

# Anexo Matriz de trazabilidad

La matriz responde a la pregunta «¿dónde está?»: para cada requisito dice su historia de usuario, su caso de uso, el archivo que lo cumple y la prueba automática que lo comprueba. Las rutas de prueba son relativas a `tests/` o a `frontend/src/__tests__/`. La última columna la calcula el generador al revisar que el archivo y la prueba existan.

{{ tabla('Requisito → historia → caso de uso → archivo → prueba', ['Requisito', 'Historia', 'Caso', 'Archivo', 'Prueba', 'Existen'], traz, clase='dic traz') }}
