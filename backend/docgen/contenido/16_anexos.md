# Anexo Glosario

Términos técnicos del documento, explicados con palabras sencillas.

{{ lista_def(filas_glosario()) }}

# Anexo Matriz de trazabilidad

La matriz responde a la pregunta «¿dónde está?»: para cada requisito dice su objetivo, su paso, su caso de uso, el archivo que lo cumple y la prueba automática que lo comprueba. Los archivos son relativos a `backend/sothix/` (o a `backend/` y a la carpeta del proyecto cuando empiezan con otra carpeta); las pruebas, a `tests/` o a `frontend/src/__tests__/`. La última columna la calcula el generador al revisar que el archivo y la prueba existan.

{{ tabla("Requisito → objetivo → paso → caso de uso → archivo → prueba", ["Requisito", "Objetivo", "Paso", "Caso", "Archivo", "Prueba", "Existen"], traz, clase="dic traz compacta") }}
