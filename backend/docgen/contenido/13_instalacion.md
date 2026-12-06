# Instalación, despliegue y operación

## Requisitos

Linux, Docker, Python 3.13 con uv, Node 20 o superior y el contenedor Oracle `oracle23c` (imagen `container-registry.oracle.com/database/free`).

## Instalación

```
make env            # crea .env con contraseñas aleatorias
make install        # dependencias de Python y Node
docker start oracle23c
make db-init        # usuarios SOTHIX y SOTHIX_LECTOR
make migrate        # tablas
make db-lector      # permisos de lectura
make ingest         # muestra real de ALeRCE (tarda)
make entrenar       # modelos
make rubin          # alertas públicas de Rubin y su red reentrenada (usa la red de ZTF ya entrenada)
make candidatos     # agente y plan de la noche
make usuario-demo   # cuenta para marcar candidatos
make demo           # API en :8000 e interfaz en :5173
```

## Operación

Los comandos del día a día son:

- `make demo` enciende la API y la interfaz; `scripts/apagar.sh` las apaga.
- `make test` y `make lint` ejecutan las pruebas y revisan el estilo.
- `make ingest` descarga una muestra nueva; se puede repetir sin duplicar datos.
- `make entrenar candidatos` reentrena los modelos y vuelve a priorizar.
- `make docs`, `make entrega` y `make guia` regeneran el documento, la carpeta de entrega y la guía personal.
- `make sql` abre una consola SQL de solo lectura.

## Estructura del repositorio

El repositorio se organiza así:

- `backend/sothix`: ingesta, datos, visión, curvas de luz, agente, sesión, vocabulario y API.
- `backend/alembic`: migraciones de la base de datos.
- `backend/docgen`: generador de diagramas, de este documento, de la guía y de la entrega.
- `frontend/src`: interfaz en React.
- `modelos`: métricas y figuras del entrenamiento.
- `tests`: pruebas del backend.
- `docs`: fuentes de la documentación.
- `infra`: configuración de Docker para desarrollo y producción.
- `scripts`: operación de Oracle, demostración y apagado.

## Despliegue

`infra/docker-compose.prod.yml` define Oracle, la API y el sitio estático. Para publicarlo faltaría: dominio, servidor con Docker, certificado HTTPS con un proxy inverso, `.env` de producción con contraseñas nuevas, cookie con la marca Secure, Oracle sin puerto expuesto y tareas programadas de ingesta y reentrenamiento.

Las versiones principales de las herramientas son: {% for k, v in versiones.items() %}{{ k }} {{ v }}{{ ', ' if not loop.last else '.' }}{% endfor %}
