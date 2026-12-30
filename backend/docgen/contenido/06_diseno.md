# Diseño

Este capítulo muestra cómo está organizado el código por dentro: qué clases hay, en qué orden pasan las cosas y por qué estados pasa un análisis. Todos los diagramas están en notación UML y se dibujan con PlantUML desde `backend/docgen/diagramas.py`.

## Clases principales

{{ figura("clases", "Clases principales de los 6 pasos (backend/sothix/services/ia/)", alto="11.5cm") }}

Hay dos familias de clases:

- **Las clases de los 6 pasos** (`backend/sothix/services/ia/`), las de la figura. No dependen de Django ni de Oracle: `Foto` y `Metadatos` (paso 1), `Modelo` y `Separacion` (paso 2), `Deteccion` y `LuzGrande` (paso 3), `Catalogo`, `Indice`, `Camara`, `Solucion` y `Respuesta`, la de la Luna o la del Sol (paso 4), `Hechos`, `Candidato` y `Flecha` (paso 6) y `Resultado`, que junta lo que se envía al navegador y lo que se guarda.
- **Los modelos de Django** (`backend/sothix_web/models.py`), una clase por tabla de Oracle: `Constelacion`, `Estrella`, `LineaConstelacion`, `Ficha`, `Analisis`, `EstrellaReconocida`, `ConstelacionReconocida`, `CuerpoReconocido`, `Recomendacion`, `FotoEntrenamiento`, `BloqueEtiquetado` y `Modelo`. Se ven con todas sus columnas en los diagramas entidad-relación del capítulo 7.

Separarlas permite probar los 6 pasos sin base de datos (las pruebas leen el catálogo de los CSV) y cambiar la base sin tocar la inteligencia artificial.

## Actividad: los 6 pasos

{{ figura("actividad", "Actividad: qué hace el servidor con una fotografía, con sus decisiones", alto="18.6cm") }}

El diagrama de actividad sigue la función `analizar` de `backend/sothix/services/ia/analisis.py`. Las decisiones son las del código: si la foto parece una captura o casi no tiene cielo, se detiene después del paso 2 con un mensaje; si es de día y se ve el Sol, lo encierra, dice cómo lo supo y termina ahí; si la búsqueda con la brújula falla, se intenta a ciegas; si no se reconoce, el mensaje dice por qué (por ejemplo, que el cielo se ve muy claro) y, solo cuando hay sensores, se dibuja la posición estimada con la brújula, corregida con la Luna si se reconoció. En todos los casos, el paso 6 explica qué pasó y recomienda qué buscar.

## Estados de un análisis

{{ figura("estados", "Estados por los que pasa un análisis", alto="16.5cm") }}

Cada fotografía empieza como «Recibida» y avanza un estado por paso. Hay tres finales posibles: **se dibuja** (porque se reconocieron las estrellas, la Luna o el Sol o, si no, porque la brújula dio una posición estimada), **no se reconoce** y entonces no se dibuja ni se califica nada, o **no es apta** y se explica por qué. Los tres se guardan en Oracle, también cuando no se reconoció, para saber cuántas veces falla; la columna `modo` de la tabla `analisis` dice en cuál terminó. Lo único que no se guarda es un archivo que no es una imagen válida.

## Secuencia: reconocer las estrellas

{{ figura("secuencia_reconocer", "Secuencia del paso 4: de los puntos de luz a la orientación de la cámara") }}

Los mensajes 2 a 8 son un intento completo: proponer orientaciones con los triángulos, quedarse con las mejores, afinarlas y calcular su probabilidad. Si ninguna es segura, se repite con otras estrellas. El capítulo 8 explica cada mensaje con su técnica.

## Secuencia: entrenar los modelos

{{ figura("secuencia_entrenar", "Secuencia: entrenar, comparar y activar los modelos que separan el cielo") }}

El comando `python manage.py entrenar_segmentacion` (o `make entrenar`) lee las fotos marcadas de Oracle y comprueba que las de un mismo grupo (mismo autor o misma noche) estén todas en entrenamiento o todas en prueba. Después compara los cuatro modelos con validación cruzada, entrena cada uno con todas las fotos de entrenamiento y lo mide con las de prueba. Guarda los cuatro en la tabla `modelo` y activa el que ganó la validación. El capítulo 8 explica por qué se hace en ese orden.
