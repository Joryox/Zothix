# API

La API REST está hecha con **Django Ninja** {{ cita('django_ninja') }} dentro del proyecto Django `sothix_web`: cada ruta es una función de Python con tipos, Ninja valida las entradas con esos tipos (Pydantic) y publica el contrato OpenAPI. La versión 4 conservó las rutas y el JSON de la versión 3; la 5.0 las reparte en un archivo por tema (`backend/sothix/routers/`) y retira las de las páginas quitadas. Con el sistema encendido, la documentación interactiva está en `http://127.0.0.1:8000/api/docs`. La lista siguiente se genera leyendo ese contrato.

Los servicios se agrupan por área. Cada ruta lleva el prefijo del servidor (`http://127.0.0.1:8000`) y su detalle, con parámetros y ejemplos, está en la documentación interactiva.

{{ api_grupos() }}

**Nuevas en la versión 4.** `POST /api/v1/tu-cielo` recibe la foto (*multipart*: `foto` y, si la foto no los trae, `fecha`, `lat`, `lon` o `lugar`; `rumbo`, de 0 a 360°, es hacia dónde apuntaba la cámara según la brújula del celular; `guardar` es el consentimiento); si la imagen no parece el cielo responde 422 con `{"no_es_cielo": true, "detail": …, "razones": […], "medidas": {…}}`, sin pedir fecha ni guardar nada; si faltan la fecha o el lugar responde 422 con la lista `faltan`. `GET /api/v1/salud/detalle` dice si el sistema trabaja «en línea» o con «datos locales». El admin de Django, de solo lectura, está en `/api/admin/`.

Mirar es libre. Las escrituras (`POST`) exigen la cabecera `X-SothiX: 1` y, para marcar candidatos, una sesión. Errores: 422 validación, 404 inexistente, 401 sin sesión, 429 demasiados intentos. Nada se reporta a servicios externos.
