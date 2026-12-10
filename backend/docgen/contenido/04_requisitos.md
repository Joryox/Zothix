# Requisitos, historias de usuario y casos de uso

Cada requisito tiene identificador, prioridad y criterio de verificación, y se enlaza con una historia de usuario, un caso de uso, un componente del código y una prueba automática (anexo C). Antes de generar este documento, un guion comprueba que cada componente y cada prueba existan; si falta uno, el documento no se genera.

## Requisitos funcionales

{{ tabla('Requisitos funcionales', ['ID', 'Requisito', 'Prioridad', 'Cómo se verifica'], filas_req('funcional'), clase='ids req') }}

Retirados en 5.0 para enfocar el sistema: RF-16, RF-17 y RF-24.

## Requisitos no funcionales

{{ tabla('Requisitos no funcionales', ['ID', 'Requisito', 'Prioridad', 'Cómo se verifica'], filas_req('no funcional'), clase='ids req') }}

## Historias de usuario

{{ tabla('Historias de usuario y criterios de aceptación', ['ID', 'Historia', 'Criterios de aceptación'], filas_hu(), clase='ids') }}

## Casos de uso

{{ figura('casos_uso', 'Diagrama de casos de uso', ancho='88%') }}

{{ tabla('Fichas de los casos de uso', ['Caso', 'Actor y precondición', 'Flujo principal', 'Resultado'], filas_cu(), clase='dic') }}
