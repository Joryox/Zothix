# API

La API REST está hecha con **Django Ninja** {{ cita('django_ninja') }} dentro del proyecto Django `sothix_web`: cada ruta es una función de Python con tipos, Ninja valida las entradas con esos tipos (Pydantic) y publica el contrato OpenAPI. La versión 4 conservó las rutas y el JSON de la versión 3, así que la interfaz no cambió. Con el sistema encendido, la documentación interactiva está en `http://127.0.0.1:8000/api/docs`. La lista siguiente se genera leyendo ese contrato.

Los servicios se agrupan por área. Cada ruta lleva el prefijo del servidor (`http://127.0.0.1:8000`) y su detalle, con parámetros y ejemplos, está en la documentación interactiva.

{{ api_grupos() }}

**Nuevas en la versión 4.** `POST /api/v1/tu-cielo` recibe la foto como formulario *multipart* (campo `foto` y, si faltan en la foto, `fecha`, `lat`, `lon` o `lugar`, más `guardar` para el consentimiento) y devuelve las tres partes del análisis; si faltan la fecha o el lugar responde 422 con la lista `faltan`. `GET /api/v1/tu-cielo/lugares` da la lista local de lugares y `GET /api/v1/tu-cielo/observaciones`, el resumen de las observaciones ciudadanas guardadas. `GET /api/v1/salud/detalle` informa el estado de Oracle, los modelos, la caché de imágenes, las fuentes externas y la última ingesta, y si el sistema trabaja «en línea» o con «datos locales» (`/api/v1/salud` no cambió).

**Administrador.** `http://127.0.0.1:8000/api/admin/` es el admin de Django: pide usuario y contraseña de una cuenta de administrador y muestra las tablas de SothiX en modo de solo lectura. Vive bajo `/api` para pasar por el mismo proxy que la interfaz.

Mirar es libre. Las escrituras (`POST`) exigen la cabecera `X-SothiX: 1` y, para marcar candidatos, una sesión iniciada. Los errores de validación devuelven 422; los recursos inexistentes, 404; sin sesión, 401; demasiados intentos, 429. Ninguna operación reporta a servicios externos.
