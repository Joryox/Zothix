# Manual de usuario

Este capítulo explica cómo se usa SothiX, pantalla por pantalla. Solo se necesita un navegador; en el celular conviene abrirlo por HTTPS (la dirección del servidor) para poder usar la cámara, la brújula y el GPS.

## Analizar una fotografía

1. En **Inicio**, pulsar «Subir una foto» (o abrir **Analizar** en el menú).
2. Elegir la foto de una de tres formas:
   - **«Elige o arrastra una foto»:** una foto guardada (JPEG, PNG o WebP, hasta 15 MB). En el iPhone, las fotos HEIC se deben cambiar antes a JPEG en *Ajustes → Cámara → Formatos → Más compatible*.
   - **«Apuntar al cielo»** (en el celular): se toma ahí mismo, y así el sistema sabe la hora, el lugar y hacia dónde miraba la cámara. Se explica en la sección siguiente.
   - **Un ejemplo:** «Orión y la Vía Láctea», «Cielo con árboles», «Un árbol y la Luna» o «Una foto de día».
3. Esperar unos segundos mientras aparece «El servidor está analizando la foto…».
4. Ver el resultado: la foto con las constelaciones y los nombres dibujados encima, y el resumen (constelaciones, estrellas más brillantes, planetas, Luna y calidad del cielo). Un círculo lleno marca lo que el sistema vio; uno punteado, lo que solo calculó.
5. Prender o apagar las capas con sus casillas: constelaciones, nombres, estrellas reconocidas, estrellas del catálogo, Sol, Luna y planetas, horizonte y puntos cardinales, lo que no es cielo, puntos de luz detectados.
6. Leer **«La IA te recomienda»**: hasta tres cosas que buscar esta noche, hacia dónde mirar y por qué.
7. Abrir **«¿Cómo lo hizo?»** para ver qué hizo cada uno de los 6 pasos con esa foto.

**Si la foto no tiene fecha ni lugar**, se abre la sección «Fecha y lugar (opcional…)»: escribir la fecha y la hora, elegir la ciudad (o usar el GPS) y pulsar «Volver a analizar con estos datos». Para que el lugar se guarde, marcar «Guardar el lugar aproximado (redondeado a unos 11 km) junto con el análisis».

**Si la foto es de la Luna**, el sistema la encierra y dice cómo lo supo. Si pregunta cuándo y dónde se tomó, escribirlo ahí mismo. Si pide la dirección, tomar otra foto con «Apuntar al cielo»: así puede decir «Es la Luna». Si dice que la brújula no coincide, tocar antes «Ajustar» con la Luna en el centro.

**Si la foto es de día y sale el Sol**, el sistema lo encierra y dice cómo lo supo. Las constelaciones no se dibujan, porque de día no se ven. El Sol nunca se debe mirar directo, ni a simple vista ni a través de la cámara.

**Si dice que la fecha o el lugar no cuadran con la foto:** corregirlos y volver a analizar. Mientras tanto dibuja las constelaciones, pero no la Luna ni los planetas.

**Si dice «No pude reconocer las estrellas»:** la foto tiene muy pocas estrellas o están movidas. Conviene usar el modo noche del celular, apoyarlo para que no se mueva y apuntar a una zona con al menos 10 estrellas visibles, lejos de focos.

**Si dice que se cortó la conexión o que el sistema se está actualizando:** el sistema ya lo intentó dos veces. La foto sigue ahí: tocar «Intentar otra vez».

**Para mejores fotos:** de noche, lejos del alumbrado, con el celular apoyado o en un tripié, el modo noche activado y apuntando hacia arriba (que el cielo ocupe la mayor parte de la foto).

## Apuntar al cielo (en el celular)

1. En **Inicio**, tocar «Apuntar al cielo» y después «Empezar». El navegador pide permiso para usar la brújula, la ubicación y la cámara.
2. Levantar el celular hacia el cielo. Sobre la imagen salen los nombres de la Luna, los planetas y las estrellas más brillantes. Abajo se lee qué es lo que quedó en el centro. Si no hay nada cerca, una flecha dice hacia dónde girar.
3. Si un nombre no cae sobre su luz, tocar «¿No coincide? Ajustar», poner en el círculo algo que se reconozca (la Luna es lo más fácil) y tocar su nombre.
4. Tocar «Tomar foto». El servidor la analiza y dice qué se ve.

**Para estrellas débiles:** usar el modo noche de la cámara del celular y subir esa foto. La cámara dentro del navegador no tiene modo noche.

**Si falta algo:** sin ubicación, se elige una ciudad; sin cámara, el fondo es el mapa del cielo; sin brújula (como en una computadora), se puede subir una foto.

**El Sol no se debe mirar directo**, ni a simple vista ni con la cámara. Si está cerca de donde se apunta, el sistema avisa.

## Ver el planetario

1. Abrir **Planetario**.
2. Elegir el lugar de la lista (o permitir la ubicación) y la fecha y hora; «Ahora» vuelve al momento actual y «−1 h» o «+1 h» mueven la hora.
3. Arrastrar para mirar a otro lado; «+» y «−» acercan y alejan; «Nombres» muestra u oculta los nombres.
4. En el celular, «Apuntar con el celular» hace que el cielo de la pantalla se mueva al mover el celular.

## Consultar cómo funciona

**Cómo funciona** explica los 6 pasos con la foto de ejemplo, muestra cómo se reparte el trabajo entre el cliente y el servidor, y presenta las métricas medidas: la tabla de los modelos del paso 2 con su matriz de confusión y la exactitud por tipo de foto, y la tasa de reconocimiento del paso 4.

## Subir y marcar fotos de entrenamiento (equipo)

1. Abrir **Zona del equipo**, al pie de cualquier pantalla, y pulsar «Entrar» para iniciar sesión.
2. En «Agregar una foto», subir o tomar una foto y elegir su tipo de escena. Se guarda reducida a 1 024 px y sin el GPS; el modelo activo propone qué cuadritos son cielo. El sistema decide solo si la foto es para entrenar o para probar: las de una misma noche van siempre juntas.
3. Corregir las marcas: arrastrar sobre la foto cambia los cuadritos (si se empieza sobre cielo se pinta «no es cielo», y al revés). El pincel puede ser de 1 cuadrito, 3 × 3 o 5 × 5. También hay «Deshacer», «Todo es cielo», «Nada es cielo» y «Que lo proponga el modelo».
4. Pulsar «Guardar» o «Guardar y seguir» (pasa a la siguiente foto por revisar). Queda anotado quién la revisó. El filtro «Por revisar» muestra las que ninguna persona del equipo ha visto, primero las de prueba.
5. Cuando haya fotos nuevas o marcas corregidas, el operador ejecuta `make guardar-marcas` (guarda las correcciones de las fotos de Wikimedia en la carpeta del proyecto) y `make entrenar` (vuelve a entrenar y a comparar los modelos).

Tras 5 intentos de contraseña fallidos, la cuenta espera 15 minutos.

## Revisar la base en el admin de Django (operador)

Abrir `/api/admin/` en el servidor e iniciar sesión con la cuenta de administrador. Ahí se pueden consultar las tablas: análisis (con sus estrellas, constelaciones, Luna y planetas), fotos de entrenamiento, cuadritos, modelos (y cuál está activo) y el catálogo, que es de solo lectura.
