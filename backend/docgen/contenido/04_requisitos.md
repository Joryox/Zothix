# Requisitos, historias de usuario y casos de uso

Cada requisito tiene un identificador, una prioridad y una forma de comprobarlo, y se enlaza con una historia de usuario, un caso de uso, un archivo del código y una prueba automática (anexo B). Todo sale del archivo `docs/fuentes/requisitos.yaml`. Antes de generar este documento, el generador comprueba que cada archivo y cada prueba existan; si falta uno, el documento no se genera.

Un **requisito funcional** dice qué debe hacer el sistema; un **requisito no funcional** dice cómo debe hacerlo (rapidez, seguridad, accesibilidad, orden del código).

## Requisitos funcionales

{{ tabla('Requisitos funcionales', ['ID', 'Requisito', 'Prioridad', 'Cómo se comprueba'], filas_req('funcional'), clase='ids req') }}

## Requisitos no funcionales

{{ tabla('Requisitos no funcionales', ['ID', 'Requisito', 'Prioridad', 'Cómo se comprueba'], filas_req('no funcional'), clase='ids req') }}

## Historias de usuario

Una **historia de usuario** describe en una frase lo que una persona quiere lograr con el sistema y para qué. Sus criterios de aceptación dicen cuándo se considera cumplida.

{{ tabla('Historias de usuario y criterios de aceptación', ['ID', 'Historia', 'Criterios de aceptación'], filas_hu(), clase='ids') }}

## Casos de uso

Un **caso de uso** describe, paso a paso, cómo una persona usa el sistema para lograr algo.

{{ figura('casos_uso', 'Diagrama de casos de uso', ancho='88%') }}

{{ tabla('Fichas de los casos de uso', ['Caso', 'Actor y condición previa', 'Flujo principal', 'Resultado'], filas_cu(), clase='dic') }}
