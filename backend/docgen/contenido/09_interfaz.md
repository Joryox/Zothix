# Interfaz

La interfaz es lo que el usuario ve en el navegador. Está hecha con React y TypeScript (`frontend/src/`), se descarga del servidor y corre en el cliente. Tiene **6 pantallas** más el admin de Django, y cada una se ve en modo oscuro, en modo claro y en el celular («Apuntar» siempre es oscura, para no deslumbrar de noche). Las capturas se toman solas del sistema en funcionamiento con un navegador sin ventana (`backend/docgen/capturas.py`).

## Las 6 pantallas

| Pantalla | Dirección | Para qué | Quién |
|---|---|---|---|
| Inicio | `/` | Una acción principal: en el celular, «Apuntar al cielo»; en la computadora, «Subir una foto». Abajo, los 6 pasos en resumen | Usuario |
| Apuntar | `/apuntar` | La cámara a pantalla completa, con el nombre de lo que hay en el cielo encima | Usuario, en el celular |
| Analizar | `/analizar` | Subir la foto y ver el resultado con sus capas | Usuario |
| Planetario | `/planetario` | El cielo de cualquier momento, desde una ciudad de México o desde la ubicación del usuario | Usuario |
| Cómo funciona | `/como-funciona` | Los 6 pasos con un ejemplo, el reparto cliente-servidor y las métricas medidas | Usuario |
| Fotos de entrenamiento | `/entrenamiento` | Subir fotos y marcar qué cuadritos son cielo | Equipo (con sesión). Se llega por «Zona del equipo», al pie de cada pantalla |

{{ captura("inicio", "Inicio: modo oscuro, modo claro y celular") }}

{{ captura("analizar", "Analizar: el resultado de la fotografía de ejemplo con sus capas") }}

El sistema se usa **sin registro**: no pide cuenta, correo ni edad. Solo el equipo tiene cuenta, para marcar las fotos con las que aprende la red. Una dirección que no existe lo dice y ofrece volver al inicio.

La pantalla **Analizar** es la principal. Arriba se elige la foto, se usa un ejemplo o se pasa a «Apuntar»; abajo aparece el resultado:

- **La foto con capas** que se prenden y apagan: constelaciones, nombres, estrellas reconocidas, estrellas del catálogo, Sol, Luna y planetas, horizonte y puntos cardinales, lo que no es cielo, puntos de luz detectados, y «Ocultar detrás de techos y árboles» (las líneas no se dibujan sobre lo que no es cielo, como en un planetario).
- **Lo que vio y lo que calculó.** Un círculo lleno marca la Luna, el Sol o el planeta que se ve en la foto; uno punteado, el que «debería estar aquí, pero no se ve».
- **«Cómo lo supe».** Si hay una luz grande, dice si es la Luna o, de día, el Sol, y cómo lo supo. Si le falta la fecha o el lugar para estar seguro, los pregunta.
- **La explicación:** qué se ve, con palabras sencillas, y qué hacer para la próxima foto.
- **«La IA te recomienda»:** hasta tres cosas que buscar esta noche, hacia dónde están y por qué. Las elige el servidor.
- **El resumen:** constelaciones, estrellas más brillantes, planetas, Luna y calidad del cielo.
- **«¿Cómo lo hizo?»:** lo que hizo cada uno de los 6 pasos *con esa foto*: sus imágenes, su tiempo, sus archivos y, al final, las reglas que decidieron la recomendación.

## Apuntar al cielo

El usuario levanta el celular y ve, sobre la imagen de la cámara, cómo se llama lo que hay ahí. **La brújula dice hacia dónde apunta, el servidor calcula qué hay en esa dirección y la foto lo confirma.** Cada nombre llega a su lugar así:

1. **Hacia dónde mira la cámara.** El celular mide su giro, su inclinación y su ladeo. Con esos tres ángulos se arma una rotación (`frontend/src/sensores.ts`). Las lecturas se suavizan para que nada tiemble.
2. **El norte verdadero.** Se suman los grados que se aparta la brújula en ese lugar (capítulo 8, paso 1).
3. **Qué hay ahí.** El servidor responde dónde están la Luna, el Sol y los planetas a esa hora. El navegador los pone sobre la imagen con la misma cuenta de cámara del paso 5, junto con las 15 estrellas más brillantes (`frontend/src/mira.ts`). Como no puede saber qué lente tiene el celular, supone uno común, de 65° en el lado largo.
4. **«Ajustar».** Si un nombre no cae sobre su luz, el usuario pone en el centro algo que reconozca, como la Luna, y toca su nombre. La corrección dura mientras la pantalla siga abierta.

Lo que se ve en «Apuntar» está calculado, y por eso sus círculos son punteados. Al tocar «Tomar foto», la imagen se analiza como cualquier otra, y ahí el sistema dice qué vio de verdad.

{{ captura("planetario", "Planetario: el cielo del 28 de diciembre de 2026 a las 21:00, desde el TESH") }}

{{ captura("como-funciona", "Cómo funciona: los 6 pasos, el reparto cliente-servidor y las métricas") }}

{{ captura("entrenamiento", "Fotos de entrenamiento: el conjunto de datos y la herramienta para marcar cuadritos") }}

## Diseño visual

El estilo es de «vidrio»: tarjetas semitransparentes sobre un fondo oscuro de cielo, con un modo claro para leer de día. Los colores están en variables CSS (`frontend/src/styles/tokens.css`), y la misma variable cambia de valor según el modo.

{{ tabla("Colores principales de la interfaz", ["Variable", "Modo oscuro", "Modo claro"], filas_tokens(), clase="compacta") }}

## Accesibilidad

- **Contraste.** Todo texto debe tener un contraste de al menos 4.5 a 1 con su fondo (nivel AA de las pautas WCAG). La tabla se calcula al generar el documento con los colores reales y la prueba `tests/test_contraste.py` falla si alguno no cumple.
- **Teclado y lectores de pantalla.** Las capas se prenden y apagan con casillas de verificación con su etiqueta, los botones de alternar del planetario usan `aria-pressed`, las imágenes llevan texto alternativo y los avisos que cambian (por ejemplo, «El servidor está analizando la foto…») usan `aria-live`.
- **Celular.** Las reglas de estilo se escriben primero para el celular (390 píxeles de ancho) y luego se agregan las de la computadora; los botones miden al menos 40 píxeles de alto para tocarlos con el dedo, y el botón «Apuntar al cielo» aparece solo en los celulares, porque una computadora no tiene brújula.

La tabla muestra, para cada color de texto, el fondo con el que tiene **menos** contraste (el fondo liso o el vidrio de las tarjetas): si ese cumple, el otro también.

{{ tabla("Contraste mínimo de cada color de texto (WCAG 2.1, nivel AA = 4.5 a 1)", ["Modo", "Texto", "Peor fondo", "Contraste", "Resultado"], filas_contraste(), clase="compacta") }}
