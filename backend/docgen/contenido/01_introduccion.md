# Introducción

SothiX es un sistema que **reconoce las estrellas, las constelaciones, los planetas y la Luna que aparecen en una fotografía del cielo nocturno**; si la foto es de día, reconoce el Sol. El usuario toma o sube una foto desde el navegador de su celular o de su computadora; el servidor la analiza y le devuelve la misma foto con las líneas y los nombres de las constelaciones, los nombres de las estrellas, los planetas y la Luna dibujados encima, como lo hace un planetario de computadora.

## El problema

Una fotografía del cielo tomada con un celular muestra puntos de luz, pero no dice cuáles son. Para saberlo hay que comparar la foto con un mapa del cielo, y eso tiene tres dificultades:

1. **No todo es cielo.** En una foto de noche también salen techos, árboles, edificios, postes y focos. Un foco o una ventana encendida parecen estrellas.
2. **La foto no dice hacia dónde apuntaba la cámara.** Aunque el celular tenga brújula, se equivoca de 10 a 20 grados; y una foto que se envía por mensajería pierde la fecha, el lugar y los sensores.
3. **Las estrellas no traen nombre.** Hay que decidir qué estrella del catálogo es cada punto, sin equivocarse: es mejor decir «no pude reconocer» que dar una respuesta falsa.

## La solución en 30 segundos

El servidor resuelve el problema en **6 pasos**, los mismos en el código, en la pantalla «Cómo funciona», en los diagramas y en este documento:

1. **Leer la foto:** la fecha, la hora, el lugar y hacia dónde apuntaba, si la foto o el celular los traen.
2. **Separar el cielo** de lo que no es cielo (techos, árboles, edificios), con un modelo de aprendizaje automático entrenado con fotos en las que ya está marcado qué es cielo y qué no.
3. **Encontrar las estrellas:** los puntos de luz que hay dentro del cielo, con su posición y su brillo. De día no se ven, y entonces busca el Sol.
4. **Reconocer las estrellas:** comparar los triángulos que forman las estrellas de la foto con los triángulos de un catálogo de {{ num(catalogo.estrellas) }} estrellas, y aceptar la respuesta solo si el teorema de Bayes dice que es muchísimo más probable que una coincidencia. La Luna, el Sol y los planetas se reconocen aparte, con reglas.
5. **Dibujar y evaluar:** poner cada constelación, estrella, planeta y la Luna en su píxel, y estimar qué tan oscuro es el cielo de la foto con lógica difusa.
6. **Explicar y recomendar:** decir con palabras sencillas qué se ve y qué más buscar esta noche, y por qué. Lo decide un **sistema experto**: un programa que usa las reglas que usaría una persona que sabe del tema.

{{ clave("El sistema siempre separa lo que <strong>vio</strong> de lo que solo <strong>calculó</strong>. Un planetario calcula qué hay arriba a cierta hora; SothiX, además, mira la foto. En la pantalla, un círculo lleno marca lo que vio y uno punteado, lo que solo calculó. Por eso funciona con una foto subida sin ningún dato, y por eso las líneas caen sobre las estrellas reales de la foto.") }}

## Cliente-servidor

SothiX es un sistema **cliente-servidor**: el cálculo lo hace un servidor en internet y el usuario solo necesita un navegador.

- **El servidor** es una computadora de Amazon Web Services (AWS) que corre Django (el programa que recibe las peticiones), la base de datos Oracle y el servidor de páginas Caddy, cada uno en su contenedor de Docker. Ahí viven el catálogo de estrellas, los modelos entrenados y los 6 pasos.
- **El cliente** es el navegador de cualquier celular o computadora. Descarga la interfaz (React) desde el servidor, envía la fotografía y dibuja lo que el servidor le responde.

El capítulo 5 explica dónde corre cada parte y cómo viaja una fotografía del celular al servidor y de regreso.

## Alcance

**Lo que hace el sistema:**

- Reconoce estrellas y constelaciones en fotografías del cielo nocturno, con o sin fecha, lugar y sensores. Si en la foto se distinguen 10 estrellas o más, casi siempre lo logra{% if rec.get("examen") %} (en el examen con fotografías nuevas, {{ rec.examen.aptas.reconocidas }} de {{ rec.examen.aptas.fotos }}){% endif %}; con menos, solo a veces.
- Separa el cielo de techos, árboles, edificios, nubes y focos con el modelo de aprendizaje automático que mejor resultó de tres comparados.
- Reconoce la Luna aunque no se vean estrellas. Dice qué tan seguro está («Es», «Casi seguro es» o «Parece»), cómo lo supo y, si no es ella, por qué.
- Reconoce el Sol en una foto de día y avisa que no se debe mirar directo.
- Dibuja planetas, horizonte y puntos cardinales cuando sabe la fecha y el lugar. Si con esos datos la Luna debía estar en otra parte, avisa que la fecha o el lugar no cuadran con la foto.
- Muestra en vivo, sobre la imagen de la cámara del celular, cómo se llama lo que hay en el cielo hacia donde apunta.
- Estima la calidad del cielo (urbano, suburbano, rural o muy oscuro).
- Explica con palabras sencillas qué se ve y recomienda hasta tres cosas que buscar esta noche, con su porqué.
- Muestra un planetario con el cielo de cualquier momento, visto desde una ciudad de México o desde la ubicación del usuario.
- Permite al equipo subir y marcar fotos de entrenamiento, entrenar los modelos y comparar sus resultados.
- Corre en un servidor de AWS con HTTPS.

**Lo que no hace:**

- No guarda las fotografías de los usuarios: guarda solo el resultado del análisis (tabla `analisis`). El lugar se guarda redondeado y solo con permiso.
- No reconoce objetos que no están en el catálogo (satélites, aviones, cometas, galaxias débiles).
- En una foto de día solo reconoce el Sol, porque las estrellas no se ven. Tampoco sirven las capturas de pantalla, las fotos sin estrellas ni Luna o las del cielo totalmente nublado: en esos casos dice por qué.
- No es un instrumento de medición astronómica: la calidad del cielo es una estimación.

## Organización del documento

| Capítulo | Responde |
|---|---|
| 2. Objetivos | ¿Qué se quería lograr y qué se logró, medido? |
| 3. Descripción del sistema | ¿Quién lo usa y qué hace en cada caso? |
| 4. Requisitos | ¿Qué debe hacer, con qué calidad, y dónde se comprueba? |
| 5. Arquitectura cliente-servidor y despliegue en AWS | ¿Dónde corre cada parte? |
| 6. Diseño | ¿Cómo está organizado el código? |
| 7. Base de datos | ¿Qué se guarda en Oracle? |
| 8. Visión, aprendizaje automático e inteligencia artificial | ¿Cómo funciona cada uno de los 6 pasos y cuánto acierta? |
| 9. Interfaz | ¿Qué ve el usuario? |
| 10. API | ¿Qué rutas ofrece el servidor? |
| 11. Pruebas y resultados | ¿Cómo se sabe que funciona? |
| 12. Seguridad y privacidad | ¿Qué se protege y cómo? |
| 13. Instalación y despliegue | ¿Cómo se instala en una computadora y en AWS? |
| 14. Manual de usuario | ¿Cómo se usa, pantalla por pantalla? |
| 15. Conclusiones | ¿Qué se aprendió y qué falta? |

Los anexos traen el glosario y la matriz de trazabilidad. Las rutas de archivo (por ejemplo `backend/sothix/services/ia/reconocimiento.py`) son relativas a la carpeta del proyecto. **Los resultados que da este documento se leen al generarlo** de la base de datos Oracle, de las métricas medidas y de las pruebas automáticas; no se copian a mano.
