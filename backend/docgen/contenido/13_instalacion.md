# Instalación, despliegue y operación

## Requisitos

Linux, Docker, Python 3.13 con uv, Node 20 o superior y el contenedor Oracle `oracle23c` (imagen `container-registry.oracle.com/database/free`).

## Instalación

```
make env            # crea .env con contraseñas y la clave de Django aleatorias
make install        # dependencias de Python y Node
make oracle-up
make db-init        # usuarios SOTHIX y SOTHIX_LECTOR
make migrate        # tablas: Alembic (motor de IA) y python manage.py migrate (Django)
make db-lector      # permisos de lectura
make ingest         # muestra real de ALeRCE (tarda)
make entrenar       # modelos
make rubin          # alertas públicas de Rubin y su red reentrenada (usa la red de ZTF ya entrenada)
make candidatos     # agente y plan de la noche
make usuario-demo   # cuenta para marcar candidatos
make demo           # API (Django) en :8000 e interfaz en :5173
make web-celular    # opcional: HTTPS en la red local con QR; el celular acepta el certificado
make celular        # opcional: enlace https temporal (túnel de Cloudflare) con QR; Ctrl+C lo apaga
```

`make migrate` corre dos pasos sobre la misma base: `alembic upgrade head` crea las tablas del motor de IA y `python manage.py migrate` (desde `backend/`) crea las tablas propias de Django: las del admin y `lab_observacion`. Para entrar al admin hay que crear una cuenta de administrador una sola vez; la contraseña la elige quien la crea y no se guarda en el repositorio:

```
cd backend && uv run --no-sync python manage.py createsuperuser
```

## Operación

Los comandos del día a día son:

- `make demo` enciende la API y la interfaz; `scripts/apagar.sh` las apaga. La API es la aplicación ASGI de Django servida con uvicorn (`sothix_web.asgi:application`).
- `make test` y `make lint` ejecutan las pruebas y revisan el estilo.
- `make ingest` descarga una muestra nueva; se puede repetir sin duplicar datos.
- `make entrenar candidatos` reentrena los modelos y vuelve a priorizar.
- `make docs`, `make entrega` y `make guia` regeneran el documento, la carpeta de entrega y la guía personal; `make coherencia` comprueba que base, código, diagramas y documento coinciden.
- `make sql` abre una consola SQL de solo lectura y `http://127.0.0.1:8000/api/admin/` muestra las tablas en el navegador.

## Estructura del repositorio

El repositorio se organiza así:

- `backend/sothix/api.py`, `routers/`, `schemas/` y `utils/`: la API de Django Ninja (lo único que habla HTTP).
- `backend/sothix/services/` y `services/ia/`: el motor sin Django (ingesta, pipeline, en vivo, cielo; visión, curvas, agente y «Mira tu cielo»).
- `backend/sothix/core/`, `models/` y `setup/`: configuración, base, seguridad y bitácora; tablas de SQLAlchemy; catálogos YAML y carga inicial.
- `backend/sothix_web` y `backend/manage.py`: el proyecto Django (configuración, rutas, ASGI, middleware, modelos y admin).
- `backend/alembic`: migraciones de las tablas del motor.
- `backend/docgen`: generador de diagramas, de este documento, de la guía y de la entrega.
- `frontend/src`: interfaz en React.
- `modelos`: modelos entrenados (`artefactos/`, fuera de git) y sus métricas y figuras (`resultados/`).
- `tests`: pruebas del backend.
- `docs`: fuentes de la documentación y archivos generados.
- `infra`: configuración de Docker para desarrollo y producción.
- `scripts`: operación de Oracle, demostración, apagado y el túnel de `make celular`.

## Despliegue

`infra/docker-compose.prod.yml` define Oracle, la API y el sitio estático. Para publicarlo faltaría: dominio, servidor con Docker, certificado HTTPS con un proxy inverso, `.env` de producción con contraseñas y clave de Django nuevas, cookie con la marca Secure, Oracle sin puerto expuesto y tareas programadas de ingesta y reentrenamiento.

Las versiones principales de las herramientas son: {% for k, v in versiones.items() %}{{ k }} {{ v }}{{ ', ' if not loop.last else '.' }}{% endfor %}
