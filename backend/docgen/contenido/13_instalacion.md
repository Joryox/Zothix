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

{{ tabla('Comandos principales', ['Comando', 'Qué hace'], [['make demo / scripts/apagar.sh', 'Enciende y apaga la API y la interfaz'], ['make test / make lint', 'Pruebas y revisión de estilo'], ['make ingest', 'Descarga una muestra nueva (repetible, sin duplicados)'], ['make entrenar candidatos', 'Reentrena y vuelve a priorizar'], ['make docs / make entrega / make guia', 'Documento, carpeta de entrega y guía personal'], ['make sql', 'Consola SQL*Plus de solo lectura; consultas guiadas en scripts/sql/navegacion.sql']]) }}

## Estructura del repositorio

{{ tabla('Carpetas', ['Carpeta', 'Contenido'], [['backend/sothix', 'Ingesta, datos, visión, curvas, agente, sesión, vocabulario y API'], ['backend/alembic', 'Migraciones de Oracle'], ['backend/docgen', 'Generador de diagramas, documento, guía y entrega'], ['frontend/src', 'Interfaz React'], ['modelos', 'Métricas y figuras de entrenamiento'], ['tests', 'Pruebas del backend'], ['docs', 'Fuentes de la documentación'], ['infra', 'Docker Compose de desarrollo y producción'], ['scripts', 'Operación de Oracle, demostración y apagado']]) }}

## Despliegue

`infra/docker-compose.prod.yml` define Oracle, la API y el sitio estático. Para publicarlo faltaría: dominio, servidor con Docker, certificado HTTPS con un proxy inverso, `.env` de producción con contraseñas nuevas, cookie con la marca Secure, Oracle sin puerto expuesto y tareas programadas de ingesta y reentrenamiento.

{{ tabla('Versiones de las herramientas', ['Herramienta', 'Versión'], versiones.items() | list) }}
