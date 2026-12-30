# Instalación y despliegue

Este capítulo dice cómo poner a funcionar SothiX en una computadora (para desarrollar) y en el servidor de AWS (para que lo use cualquiera). Los pasos detallados del servidor, con cada pantalla de AWS, están en `docs/despliegue.md`.

## Requisitos

- **En una computadora:** Linux (o Windows con WSL2), Docker, Python 3.13 con uv, Node.js 20 y unos 20 GB libres (la imagen de Oracle ocupa unos 14 GB).
- **En AWS:** una cuenta (el plan gratuito alcanza), un par de llaves SSH y un subdominio de DuckDNS.

{{ tabla("Versiones de los componentes principales al generar este documento", ["Componente", "Versión"], filas_versiones(), clase="compacta") }}

## En una computadora

Todos los comandos se ejecutan desde la carpeta del proyecto. `make help` muestra la lista completa.

| Paso | Comando | Qué hace |
|---|---|---|
| 1 | `make env` | Crea `.env` con contraseñas aleatorias (nunca se sube a git) |
| 2 | `make oracle-up` | Crea y enciende Oracle en Docker; la primera vez descarga la imagen |
| 3 | `make install` | Instala las dependencias de Python y de Node |
| 4 | `make db-init` | Crea los usuarios `SOTHIX` y `SOTHIX_LECTOR` en Oracle |
| 5 | `make migrate` | Crea las tablas con las migraciones de Django |
| 6 | `make catalogo` | Carga las {{ num(catalogo.estrellas) }} estrellas, {{ catalogo.constelaciones }} constelaciones y {{ catalogo.lineas }} líneas |
| 7 | `make fichas` | Carga las fichas que explican cada cosa del cielo |
| 8 | `make importar-fotos CARPETA=fotos_entrenamiento/wikimedia` | Carga las fotos de entrenamiento con sus marcas |
| 9 | `make entrenar` | Entrena y compara los modelos del paso 2 y activa el mejor |
| 10 | `make api` y `make web` | Enciende la API (puerto 8000) y la interfaz (http://127.0.0.1:5173) |

Para comprobar: `make test` corre las pruebas, `make evaluar` mide el reconocimiento y `make docs` vuelve a generar este documento.

## En el servidor de AWS

El servidor usa los mismos archivos del proyecto, en tres contenedores descritos en `deploy/docker-compose.yml`. El script `scripts/desplegar.sh` hace todo desde la computadora del equipo por SSH; lee la dirección del servidor y la llave de `deploy/servidor.env` (que tampoco se sube a git).

1. **Crear la máquina** (una vez): cuenta de AWS con alerta de gastos de 5 USD, instancia EC2 m7i-flex.large con Ubuntu 24.04 y 40 GB de disco, grupo de seguridad con los puertos 22 (solo la IP del equipo), 80 y 443, e IP elástica.
2. **Apuntar el dominio** (una vez): en DuckDNS, el subdominio a la IP elástica.
3. **Preparar el servidor** (una vez): `scripts/desplegar.sh preparar` instala Docker, crea 2 GB de memoria de intercambio, clona el proyecto, genera el `.env` del servidor y enciende los contenedores. La primera vez todo esto tarda de 10 a 30 minutos: hay que bajar la imagen de Oracle (3.7 GB), armar las otras dos, crear las tablas y cargar el catálogo y las fotos.
4. **Copiar los modelos:** `scripts/desplegar.sh modelos` exporta los modelos entrenados de la computadora y los importa en el servidor (no se entrena en el servidor).
5. **Crear la cuenta de administrador:** `scripts/desplegar.sh admin`.
6. **Comprobar:** abrir `https://<dominio>` desde un celular con datos móviles y ejecutar `python -m docgen.servidor https://<dominio>`.

**Día a día:**

- `make desplegar`: sube la última versión (el servidor baja los cambios de GitHub, reconstruye los contenedores y se comprueba por HTTPS).
- `scripts/desplegar.sh estado`: muestra los contenedores y lo último de la bitácora.
- `make respaldo-servidor`: respaldo de Oracle copiado a `../Respaldos_Oracle`. `scripts/restaurar.sh <archivo>` regresa la base a ese respaldo.
- `scripts/desplegar.sh tunel`: abre un túnel SSH para revisar la base con DBeaver en `127.0.0.1:15210`.

**Costo y apagado.** La máquina cuesta unos 0.10 USD por hora, que se pagan con los créditos de la cuenta nueva. Después de la calificación se detiene (*Stop*) o se elimina (*Terminate*) desde la consola de AWS, y se libera la IP elástica.
