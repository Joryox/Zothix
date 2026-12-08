# Spec 01 · Capa web con Django (RF-30)

## Spec
**Pregunta:** «¿Usaste Django? ¿Dónde está tu base de datos?»
**Requisito RF-30:** El sistema debe servir su API web con Django (Django Ninja) sobre la misma base Oracle,
conservando las rutas y respuestas de la versión 3, y ofrecer el admin de Django para consultar los datos.

**Criterios de aceptación**
- Las 33 rutas de `/api/v1/...` responden igual que con FastAPI (mismo JSON); la interfaz React no cambia.
- `/api/docs` muestra la documentación interactiva; `/api/admin/` muestra objetos, candidatos, predicciones,
  modelos, revisiones, eventos y observaciones ciudadanas (solo lectura).
- La transmisión `/api/v1/vivo/eventos` llega evento por evento (no al final).
- Las pruebas existentes pasan; prueba nueva `tests/test_db_y_api.py::test_admin_django_responde`.

## Plan
- Proyecto Django en `backend/sothix_web/` (settings, urls, asgi, middleware, models, admin) y `backend/manage.py`.
- `backend/sothix/api.py` se reescribe con Django Ninja (`NinjaAPI`), mismas rutas. Sesión SQLAlchemy por
  petición con `sothix_web.middleware.bd(request)`.
- Autenticación: cabecera `X-SothiX: 1` en todo POST y cookie `sothix_sesion` (sothix/seguridad.py).
- Servidor ASGI: `uvicorn sothix_web.asgi:application` (por SSE).
- Tablas: las 20 del motor siguen con Alembic; Django crea solo las suyas (`auth_*`, `django_*`, `lab_*`).

## Tareas
- [x] Esqueleto `sothix_web/`, settings de Oracle, migración `lab_observacion`, admin.
- [x] `esquema.py`, `alembic/env.py` y `db_lector.sh` conocen las tablas de Django.
- [ ] Portar `api.py` a Ninja (renderer para `Decimal`, SSE asíncrono, `openapi()` para docgen).
- [ ] Modelos de solo lectura para el admin.
- [ ] Makefile (`api`, `migrate` corre Alembic y Django), `scripts/demo.sh`, `infra/Dockerfile.api`.
- [ ] Tests: cambiar el import del cliente; `test_admin_django_responde`.

## Cómo se demuestra
`make demo` → abrir `http://127.0.0.1:5173` (todo igual) y `http://127.0.0.1:8000/api/admin/` (las tablas).
