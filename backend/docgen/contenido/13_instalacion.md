# Instalación y operación

## Requisitos del equipo

Linux, Docker, Python 3.13 con el gestor de paquetes uv, Node 20 o superior y el contenedor Oracle `oracle23c` (imagen `container-registry.oracle.com/database/free`). No hace falta tarjeta gráfica. Todos los comandos se ejecutan desde la carpeta raíz del proyecto y están definidos en el archivo `Makefile`; `make help` los lista.

## Instalación, paso a paso

1. **Crear el archivo de secretos.** `make env` crea `.env` con contraseñas y una clave de Django generadas al azar (`scripts/gen_env.sh`). Este archivo nunca se sube al repositorio.
2. **Instalar dependencias.** `make install` instala las bibliotecas de Python (`backend/`) y de Node (`frontend/`).
3. **Encender Oracle en Docker.** `make oracle-up` crea o enciende el contenedor `oracle23c` y espera a que la base esté lista (`scripts/oracle_up.sh`). La primera vez descarga varios GB.
4. **Crear los usuarios de la base.** `make db-init` crea los usuarios `SOTHIX` y `SOTHIX_LECTOR` (`scripts/db_init.sh`).
5. **Crear las tablas.** `make migrate` corre dos pasos sobre la misma base: `alembic upgrade head` crea las tablas del motor y `python manage.py migrate` crea las de Django (administrador y `lab_observacion`).
6. **Dar permisos de lectura.** `make db-lector` permite al usuario `SOTHIX_LECTOR` leer las tablas, menos las de cuentas.
7. **Cargar datos.** `make ingest` descarga una muestra real de ALeRCE (tarda) y `make rubin` descarga alertas de Rubin y entrena su red.
8. **Entrenar y priorizar.** `make entrenar` entrena los modelos y `make candidatos` ejecuta el agente y arma el plan de la noche.
9. **Crear cuentas.** `make usuario-demo` crea la cuenta para marcar candidatos y `make admin` crea la cuenta del administrador de Django; la contraseña la elige quien la crea y no se guarda en el repositorio.

## Encender el sistema

El servidor y la interfaz se encienden en dos terminales:

```
make api     # servidor Django (uvicorn sothix_web.asgi:application) en http://127.0.0.1:8000
make web     # interfaz (Vite) en http://127.0.0.1:5173
```

Con las dos encendidas, el sistema se abre en `http://127.0.0.1:5173`. La documentación de la API está en `http://127.0.0.1:8000/api/docs` y el administrador de Django en `http://127.0.0.1:8000/api/admin/`. `make demo` hace lo mismo en una sola terminal (el servidor queda en segundo plano) y `scripts/apagar.sh` apaga todo.

## Abrir el sistema en el celular

```
make celular       # enlace https temporal (túnel de Cloudflare) con código QR; Ctrl+C lo apaga
make web-celular   # alternativa en la misma red wifi: HTTPS con certificado propio y código QR
```

`make celular` necesita que `make api` esté encendido. Imprime en la terminal una dirección `https://….trycloudflare.com` y su código QR: se escanea con la cámara del celular y el sistema se abre por HTTPS, que es lo que el navegador del celular exige para dar la brújula, el giroscopio y el GPS a «Mira tu cielo». El enlace funciona mientras el comando siga encendido (capítulo 12).

## Operación diaria

- `make test` ejecuta las pruebas del servidor y de la interfaz; `make lint` revisa el estilo.
- `make ingest` descarga una muestra nueva; se puede repetir sin duplicar datos.
- `make entrenar candidatos` reentrena los modelos y vuelve a priorizar.
- `make precargar-cielo` baja una vez la imagen del cielo de cada candidato para que funcione sin internet.
- `make respaldo` respalda el esquema `SOTHIX` con Data Pump, la herramienta de copias de Oracle.
- `make sql` abre una consola SQL de solo lectura.
- `make docs` regenera los diagramas y este documento; `make coherencia` comprueba que base, código, diagramas y documento coincidan; `make entrega` arma la carpeta de entrega.

## Estructura del proyecto

- `backend/sothix/`: el servidor por capas (capítulo 5): `api.py`, `routers/`, `schemas/`, `utils/`, `services/`, `services/ia/`, `core/`, `models/` y `setup/`.
- `backend/sothix_web/` y `backend/manage.py`: el proyecto Django (configuración, rutas, ASGI, middleware, modelos y administrador).
- `backend/alembic/`: migraciones de las tablas del motor.
- `backend/docgen/`: generador de los diagramas, de este documento y de la carpeta de entrega.
- `frontend/src/`: la interfaz en React.
- `modelos/`: modelos entrenados (`artefactos/`, fuera de git) y sus métricas y figuras (`resultados/`).
- `tests/`: pruebas del servidor.
- `docs/`: fuentes de la documentación (`docs/fuentes/`) y archivos generados (`docs/generado/`).
- `infra/`: archivos de Docker.
- `scripts/`: operación de Oracle, demostración, apagado y el túnel de `make celular`.

## Publicación en un servidor

El sistema no está publicado en internet. `infra/docker-compose.prod.yml` define Oracle, el servidor Django y la interfaz compilada en contenedores. Para publicarlo faltaría: dominio, un servidor con Docker, certificado HTTPS con un proxy inverso, un `.env` con contraseñas y clave de Django nuevas, la cookie con la marca Secure, Oracle sin puerto expuesto y tareas programadas de ingesta y reentrenamiento.

Versiones principales instaladas: {% for k, v in versiones.items() %}{{ k }} {{ v }}{{ ', ' if not loop.last else '.' }}{% endfor %}
