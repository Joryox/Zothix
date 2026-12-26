# Diseño

Este capítulo muestra cómo está organizado el código por dentro: qué clases hay, en qué orden pasan las cosas y por qué estados pasa un análisis. Todos los diagramas están en notación UML y se dibujan con PlantUML desde `backend/docgen/diagramas.py`.

## Clases principales

{{ figura("clases", "Clases principales: los modelos de Django (tablas) y las clases de los 5 pasos") }}

Hay dos familias de clases:

- **Los modelos de Django** (`backend/sothix_web/models.py`), una clase por tabla de Oracle: `Constelacion`, `Estrella`, `LineaConstelacion`, `Analisis`, `EstrellaReconocida`, `ConstelacionReconocida`, `FotoEntrenamiento`, `BloqueEtiquetado` y `Modelo`.
- **Las clases de los 5 pasos** (`backend/sothix/services/ia/`), que no dependen de Django: `Foto` y `Metadatos` (paso 1), `Modelo` y `Separacion` (paso 2), `Deteccion` (paso 3), `Catalogo`, `Indice`, `Camara` y `Solucion` (paso 4) y `Resultado` (lo que une todo).

Separarlas permite probar los 5 pasos sin base de datos (las pruebas leen el catálogo de los CSV) y cambiar la base sin tocar la inteligencia artificial.

## Actividad: los 5 pasos

{{ figura("actividad", "Actividad: qué hace el servidor con una fotografía, con sus decisiones") }}

El diagrama de actividad sigue la función `analizar` de `backend/sothix/services/ia/analisis.py`. Las decisiones son las del código: si la foto parece una captura, si casi no hay cielo o si el cielo es demasiado claro, se detiene después del paso 2 con un mensaje; si la búsqueda con la brújula falla, se intenta a ciegas; si no se reconoce, se dibuja la posición estimada con la brújula solo cuando hay sensores.

## Estados de un análisis

{{ figura("estados", "Estados por los que pasa un análisis") }}

## Secuencia: reconocer las estrellas

{{ figura("secuencia_reconocer", "Secuencia del paso 4: de los puntos de luz a la orientación de la cámara") }}

## Secuencia: entrenar los modelos

{{ figura("secuencia_entrenar", "Secuencia: entrenar, comparar y activar los modelos que separan el cielo") }}

El comando `python manage.py entrenar_segmentacion` (o `make entrenar`) lee las fotos marcadas de Oracle, separa las de entrenamiento de las de prueba **por foto** (nunca se mezclan cuadritos de una misma foto), entrena los tres modelos, los mide con las fotos de prueba, guarda los cuatro en la tabla `modelo` y activa el de mayor exactitud.
