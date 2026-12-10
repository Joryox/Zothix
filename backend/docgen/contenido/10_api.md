# API

La **API** es la lista de direcciones que el servidor atiende; la interfaz la usa para pedir y enviar datos, y responde en formato JSON. Está hecha con **Django Ninja** dentro del proyecto Django `sothix_web`: cada ruta es una función de Python con tipos, Ninja revisa que los datos recibidos tengan la forma correcta y publica la descripción completa de la API en formato OpenAPI. La API se crea en `backend/sothix/api.py` y sus rutas están en `backend/sothix/routers/`, un archivo por tema. Con el sistema encendido, la documentación interactiva está en `http://127.0.0.1:8000/api/docs`.

## Lista de rutas

La lista siguiente se genera leyendo la descripción OpenAPI de la propia API, así que no puede quedar desactualizada. Todas las rutas empiezan con `http://127.0.0.1:8000`; su detalle, con parámetros y ejemplos, está en la documentación interactiva.

{{ api_grupos() }}

## Rutas que reciben datos

- `POST /api/v1/tu-cielo` recibe la foto en un formulario (*multipart*): `foto` y, si la foto no los trae, `fecha`, `lat`, `lon` o `lugar`; `rumbo` (de 0 a 360°) y `altura` (de −90 a 90°) dicen hacia dónde y qué tan arriba apuntaba la cámara según la brújula y el giroscopio del celular, y `guardar` es el consentimiento. La respuesta trae, entre otros, `cielo.planetas` (los siete planetas, cada uno con brillo, distancia, tamaño, parte iluminada y horario de salida, culminación y puesta), `cielo.luna`, `cielo.constelaciones` (con la parte del cielo y de la foto que ocupa cada una) y `cielo.en_tu_foto` (lo que cae dentro de la foto: constelaciones, planetas, Luna, Sol y los cinco objetos de SothiX más importantes, con el total en `n_objetos`). Si la imagen no parece el cielo responde 422 con `no_es_cielo`, las razones y las medidas, sin pedir fecha ni guardar nada; si faltan la fecha o el lugar responde 422 con la lista `faltan`.
- `POST /api/v1/candidatos/{cid}/revision` recibe el nuevo estado de un candidato (pendiente, revisado o descartado) y un comentario opcional; exige sesión.
- `POST /api/v1/candidatos/regenerar` vuelve a ejecutar el agente sobre los objetos guardados; exige sesión.
- `POST /api/v1/vivo/ingerir` dispara una ingesta pequeña (hasta 10 objetos, una vez por minuto).
- `POST /api/v1/auth/entrar` y `POST /api/v1/auth/salir` abren y cierran la sesión.

## Reglas comunes

Mirar es libre. Las rutas que escriben (`POST`) exigen la cabecera propia `X-SothiX: 1` y, para marcar candidatos, una sesión (`backend/sothix/utils/auth.py`). Códigos de error: 422 datos inválidos, 404 no existe, 401 sin sesión, 429 demasiados intentos. `GET /api/v1/salud/detalle` dice si el sistema trabaja «en línea» o con «datos locales». El administrador de Django, de solo lectura, está en `/api/admin/` y no forma parte de la API. Nada se reporta a servicios externos.
