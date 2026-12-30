# Descripción del sistema

Este capítulo dice quién usa el sistema, qué puede hacer cada quien y cómo se comporta el sistema en cada situación.

## Los 6 pasos

| Paso | Qué hace | Técnica | Materia | Archivo (`backend/sothix/services/ia/`) |
|---|---|---|---|---|
| 1. Leer la foto | Fecha, hora, lugar y hacia dónde apuntaba; la imagen reducida a 1 024 px | Metadatos EXIF; brújula, inclinación y giro del celular | — | `metadatos.py` |
| 2. Separar el cielo | Marca cada cuadrito de {{ ia.bloque }} × {{ ia.bloque }} px como cielo o no cielo | Regresión logística, bosque aleatorio y red convolucional, comparados contra una regla | Visión y aprendizaje automático | `segmentacion.py` |
| 3. Encontrar las estrellas | Los puntos de luz dentro del cielo, con su posición y su brillo; aparte, las luces grandes. De día, la luz que más se parece al Sol | Diferencia de gaussianas, umbral de 5σ, manchas y centroides; tres redes convolucionales pequeñas para el Sol | Visión por computadora y aprendizaje automático | `deteccion.py`, `sol.py` |
| 4. Reconocer las estrellas | Qué estrella es cada punto y hacia dónde apuntaba la cámara; cuál luz es la Luna, el Sol o un planeta | Triángulos con árbol KD, rotación de Kabsch, teorema de Bayes y mínimos cuadrados; reglas para la Luna y el Sol | Inteligencia artificial | `reconocimiento.py`, `camara.py`, `cuerpos.py`, `astronomia.py` |
| 5. Dibujar y evaluar | Constelaciones, estrellas, planetas, Luna y horizonte en su píxel; calidad del cielo | Proyección de cámara; lógica difusa | Visión por computadora e inteligencia artificial | `superposicion.py`, `calidad.py` |
| 6. Explicar y recomendar | Qué se ve, con palabras sencillas, y hasta tres cosas que buscar esta noche, con su porqué | Sistema experto: hechos, reglas y lógica difusa | Inteligencia artificial | `explicacion.py`, `recomendacion.py` |

El archivo `analisis.py` une los 6 pasos; `catalogo.py` carga las estrellas desde Oracle y `simulador.py` dibuja cielos de prueba con respuesta conocida. El capítulo 8 explica cada paso con las imágenes reales de una fotografía de ejemplo.

## Quién usa el sistema

- **Usuario:** cualquier persona con un navegador. No necesita cuenta. Analiza fotografías, consulta el planetario y lee «Cómo funciona».
- **Equipo:** las personas del proyecto, con cuenta. Además suben y marcan las fotos de entrenamiento.
- **Operador:** quien administra el servidor. Entrena los modelos, despliega en AWS, respalda la base y revisa las tablas en el admin de Django.

## Casos de uso

{{ figura("casos_uso", "Casos de uso: el usuario, el equipo y el operador") }}

{{ fichas_cu() }}

## Cómo se comporta en cada situación

- **Foto subida sin datos** (por ejemplo, llegó por mensajería): reconoce las estrellas «a ciegas», solo con los triángulos. Dibuja constelaciones y estrellas, y pide la fecha y el lugar para poner planetas y horizonte.
- **Foto de la Luna:** la encierra en un círculo y dice cómo lo supo, aunque no se vea ninguna estrella. Sin estrellas ni brújula lo más que dice es «Parece la Luna», porque un foco se puede ver igual, y pregunta lo que falta: cuándo y dónde se tomó, o hacia dónde apuntaba el celular. Con todo eso y la luz en su lugar, dice «Es la Luna». Si a esa hora la Luna no había salido, dice «No es la Luna. Puede ser un foco».
- **Foto de día con el Sol:** lo encierra en un círculo, dice cómo lo supo y avisa que no se debe mirar directo. Con solo la foto dice «Parece el Sol». Con la fecha y el lugar puede decir «Casi seguro» y, si sabe hacia dónde apuntaba la cámara, «Es el Sol». No dibuja constelaciones, porque de día no se ven.
- **Fecha o lugar equivocados:** si las estrellas dicen que la luz grande de la foto no está donde la Luna debía estar ese día, avisa que la fecha o el lugar no cuadran y no dibuja ni la Luna ni los planetas.
- **Foto tomada con «Apuntar al cielo»:** el navegador envía la foto con la dirección, la hora y el lugar de ese mismo instante. La brújula sirve como primera suposición y la búsqueda corrige su error. Si la brújula está muy equivocada (cerca de metales o sin calibrar), se busca también a ciegas.
- **Al celular le falta algo para apuntar:** sin cámara, el fondo es el mapa del cielo; sin brújula, ofrece subir una foto; sin ubicación, pide elegir una ciudad. De día solo guía hacia la Luna, porque lo demás no se ve, y avisa si se apunta cerca del Sol.
- **Pocas estrellas** (menos de {{ ia.min_estrellas }} o sin coincidencias suficientes): dice «no pude reconocer», nunca inventa. Si hay sensores, dibuja la posición *estimada con la brújula* y lo marca así. Tampoco califica qué tan oscuro es el cielo.
- **Foto que no sirve:** si es una captura de pantalla o un documento, o si casi no tiene cielo (menos del {{ pct(ia.min_cielo, 0) }}), lo dice y explica por qué. Si el cielo se ve muy claro y no encuentra el Sol, busca estrellas de todos modos, porque una foto nocturna de larga exposición también sale clara; si no reconoce nada, explica que el cielo es muy claro. Si sabe la fecha y el lugar, dice también hacia dónde estaba la Luna, si ya había salido.
- **Archivo que no es imagen** (o en formato HEIC sin convertir): responde con error 415 y no guarda nada.
