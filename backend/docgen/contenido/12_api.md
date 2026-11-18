# 12. API

La API REST está hecha con FastAPI. Valida sus entradas con Pydantic y publica su descripción OpenAPI. Con el sistema encendido, la **documentación interactiva** está en `http://127.0.0.1:8000/api/docs` (Swagger) y en `http://127.0.0.1:8000/api/redoc`; el contrato en `http://127.0.0.1:8000/api/openapi.json`. Esta lista se genera leyendo ese contrato, no se escribió a mano.

{{ tabla('Servicios de la API', ['Método', 'Ruta', 'Resumen', 'Parámetros', 'Etiqueta'], api, 'Contrato OpenAPI generado por FastAPI.') }}

Los errores de validación devuelven código 422 con el detalle del campo; los recursos inexistentes, 404. La API solo acepta peticiones de la interfaz local (CORS restringido) y no ofrece ninguna operación que reporte a servicios externos.
