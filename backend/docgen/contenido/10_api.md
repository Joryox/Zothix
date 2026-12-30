# API

La API es la lista de direcciones (rutas) con las que el cliente le pide cosas al servidor. Está hecha con Django Ninja (`backend/sothix/api.py` y `backend/sothix/routers/`), responde en JSON y se documenta sola: en el servidor, `/api/docs` muestra cada ruta con sus parámetros y permite probarla.

## Rutas

Todas empiezan con `/api/v1/`. Esta lista se lee de la propia API al generar el documento ({{ api|length }} rutas).

{{ api_grupos() }}

## La ruta principal: analizar una fotografía

`POST /api/v1/analisis` recibe un formulario (`multipart/form-data`) con:

- `foto` (obligatoria): la fotografía, JPEG, PNG o WebP.
- `fecha`, `lat`, `lon` o `lugar` (opcionales): cuándo y dónde se tomó, si la foto no lo trae.
- `rumbo`, `altura`, `giro`, `campo` (opcionales): hacia dónde apuntaba la cámara (el rumbo, contra el norte verdadero) y el campo del lente.
- `compartir_lugar` (opcional, falso si no se envía): si se guarda el lugar redondeado.

Responde con un JSON que trae:

- `imagen`: la foto reducida, en JPEG.
- `reconocida` y `modo`: si se reconoció, y cómo («a ciegas», «con brújula», «corregida con la Luna», «estimada con la brújula» o «sin reconocer»). `reconocida` habla solo de las estrellas.
- `pasos`: el resumen y los datos de cada paso que se hizo.
- `capas`: todo lo que se dibuja, en píxeles (líneas, nombres, estrellas, horizonte, puntos cardinales).
- `astros`: la Luna, el Sol y los planetas que caen en la foto, con su lugar en píxeles. `visto` dice si se vieron o solo se calcularon; `certeza`, qué tan seguro está (`es`, `casi seguro` o `parece`); `separacion`, a cuántos grados quedó de lo calculado.
- `luna`: qué es la luz grande de la foto: la `respuesta`, la regla que se cumplió, el porqué y, si falta un dato, la pregunta. Vacía si no hay ninguna.
- `sol`: lo mismo para el Sol, en una foto de día. Nunca vienen las dos.
- `explicacion`: qué se ve, qué tan oscuro estaba el cielo, los avisos, la pregunta si falta un dato y los consejos. Son frases ya escritas; el navegador solo las muestra.
- `recomendacion`: para qué hora y desde dónde, y hasta tres cosas que buscar. Cada una trae su puntaje, las reglas que se cumplieron y el porqué.
- `constelaciones`, `estrellas`, `centro`, `calidad` (vacía si no se reconocieron las estrellas), `cuerpos` (dónde estaban el Sol, la Luna y los planetas, si se sabe la fecha) y `segundos`.
- `id`: el número del registro guardado en la tabla `analisis`. `guardado` dice cuántas filas se guardaron en cada tabla, y que la foto no se guardó.

Si el archivo no es una imagen o está en un formato no soportado, responde con el código 415 y un mensaje; si pesa más de 15 MB, con el 413; si la foto no sirve (captura de pantalla, casi sin cielo, de día y sin el Sol), responde 200 con `reconocida: false` y el motivo en `mensaje`.

## La ruta del cielo

`GET /api/v1/cielo` recibe `lat`, `lon` y, si no es para ahora, `fecha`. Responde dónde están el Sol, la Luna y los planetas; `local_a_cielo`, la rotación con la que el navegador coloca las estrellas del catálogo; y `declinacion`, los grados que hay que sumar a la brújula para tener el norte verdadero. La usan el planetario y «Apuntar».

## La ruta de «Esta noche»

`GET /api/v1/esta-noche` recibe `lugar` (o `lat` y `lon`) y, si no es para hoy, `fecha`. Responde lo mismo que `recomendacion`, pero sin foto. Si todavía es de día, recomienda para las 9 de la noche. Si no sabe el lugar, supone la Ciudad de México y lo dice.

## Sesión

Las rutas de «Fotos de entrenamiento» y la de activar un modelo piden sesión. `POST /api/v1/auth/entrar` recibe usuario y contraseña, y Django guarda la sesión en una cookie `HttpOnly` (el JavaScript de la página no la puede leer). Toda petición que cambia datos (incluido analizar una foto) lleva además la cabecera propia `X-SothiX: 1`; sin ella el servidor responde 403. Otra página no puede añadir esa cabecera sin permiso del navegador, y así se evita que una página ajena haga peticiones en nombre del usuario (el ataque llamado CSRF). Está en `backend/sothix/utils/auth.py`.
