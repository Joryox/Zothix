# API

La API es la lista de direcciones (rutas) con las que el cliente le pide cosas al servidor. Está hecha con Django Ninja (`backend/sothix/api.py` y `backend/sothix/routers/`), responde en JSON y se documenta sola: en el servidor, `/api/docs` muestra cada ruta con sus parámetros y permite probarla.

## Rutas

Todas empiezan con `/api/v1/`. Esta lista se lee de la propia API al generar el documento ({{ api|length }} rutas).

{{ api_grupos() }}

## La ruta principal: analizar una fotografía

`POST /api/v1/analisis` recibe un formulario (`multipart/form-data`) con:

- `foto` (obligatoria): la fotografía, JPEG, PNG o WebP.
- `fecha`, `lat`, `lon` o `lugar` (opcionales): cuándo y dónde se tomó, si la foto no lo trae.
- `rumbo`, `altura`, `giro`, `campo` (opcionales): lo que midieron los sensores del celular y el campo del lente.
- `compartir_lugar` (opcional, falso si no se envía): si se guarda el lugar redondeado.

Responde con un JSON que trae:

- `imagen`: la foto reducida, en JPEG.
- `reconocida` y `modo`: si se reconoció, y cómo («a ciegas», «con brújula», «estimada con la brújula» o «sin reconocer»).
- `pasos`: el resumen y los datos de cada uno de los 5 pasos.
- `capas`: todo lo que se dibuja, en píxeles (líneas, nombres, estrellas, planetas, Luna, horizonte, puntos cardinales).
- `constelaciones`, `estrellas`, `centro`, `calidad` (vacía si no se reconocieron las estrellas), `cuerpos` y `segundos`.
- `id`: el número del registro guardado en la tabla `analisis`.

Si el archivo no es una imagen o está en un formato no soportado, responde con el código 415 y un mensaje; si pesa más de 15 MB, con el 413; si la foto no sirve (de día, captura de pantalla, casi sin cielo), responde 200 con `reconocida: false` y el motivo en `mensaje`.

## Sesión

Las rutas de «Fotos de entrenamiento» y la de activar un modelo piden sesión. `POST /api/v1/auth/entrar` recibe usuario y contraseña, y Django guarda la sesión en una cookie `HttpOnly` (el JavaScript de la página no la puede leer). Toda petición que cambia datos (incluido analizar una foto) lleva además la cabecera propia `X-SothiX: 1`; sin ella el servidor responde 403. Otra página no puede añadir esa cabecera sin permiso del navegador, y así se evita que una página ajena haga peticiones en nombre del usuario (el ataque llamado CSRF). Está en `backend/sothix/utils/auth.py`.
