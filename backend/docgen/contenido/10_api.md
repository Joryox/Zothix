# API

La API REST está hecha con FastAPI, valida sus entradas con Pydantic y publica su contrato OpenAPI. Con el sistema encendido, la documentación interactiva está en `http://127.0.0.1:8000/api/docs`. Esta lista se genera leyendo ese contrato.

{{ tabla('Servicios de la API', ['Método', 'Ruta', 'Resumen', 'Parámetros', 'Grupo'], api, clase='dic') }}

Mirar es libre. Las escrituras (`POST`) exigen la cabecera `X-SothiX: 1` y, para marcar candidatos, una sesión iniciada. Los errores de validación devuelven 422; los recursos inexistentes, 404; sin sesión, 401; demasiados intentos, 429. Ninguna operación reporta a servicios externos.
