# 4. Especificación de requisitos

Los requisitos se redactaron con identificador, prioridad y criterio de verificación, siguiendo la estructura que recomienda la norma ISO/IEC/IEEE 29148 como guía. Cada uno se enlaza con una historia de usuario, un caso de uso, un componente del código y una prueba automática; la matriz completa está en el anexo A. Antes de generar este documento, un guion comprueba que cada componente y cada prueba citados existen.

## 4.1 Requisitos funcionales

{{ tabla('Requisitos funcionales', ['ID', 'Requisito', 'Prioridad', 'Criterio de verificación'], filas_req('funcional'), 'Archivo docs/fuentes/requisitos.yaml del proyecto.', clase='ids') }}

## 4.2 Requisitos no funcionales

{{ tabla('Requisitos no funcionales', ['ID', 'Requisito', 'Prioridad', 'Criterio de verificación'], filas_req('no funcional'), 'Archivo docs/fuentes/requisitos.yaml del proyecto.', clase='ids') }}

## 4.3 Historias de usuario

{{ tabla('Historias de usuario con criterios de aceptación', ['ID', 'Historia', 'Criterios de aceptación'], filas_hu(), 'Archivo docs/fuentes/requisitos.yaml del proyecto.', clase='ids') }}

## 4.4 Casos de uso

{{ figura('casos_uso', 'Diagrama de casos de uso', 'Elaboración propia con notación UML.') }}

{% for c in cu %}
{{ tabla('Ficha del caso de uso ' ~ c.id ~ ': ' ~ c.nombre, ['Campo', 'Contenido'], [['Actor', c.actor], ['Precondición', c.pre], ['Flujo principal', c.flujo | join(' → ')], ['Flujo alterno', c.alterno], ['Postcondición', c.post]], 'Elaboración propia.') }}

{% endfor %}
