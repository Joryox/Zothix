# Comandos de SothiX

*Hoja de comandos para el equipo. Generada el {{ hoy.strftime('%d/%m/%Y') }}. No trae contraseñas: cada una está en su archivo `.env` y aquí solo se dice en qué variable.*

**Cómo leer esta hoja.** Cada comando va en un recuadro gris; a la derecha o abajo, en una línea, qué hace. Todos se escriben en una **terminal** (Ctrl+Alt+T en Linux), **dentro de la carpeta del proyecto**. Lo primero, siempre:

```
cd ~/Escritorio/Proyecto_Zothix/sothix     # entra a la carpeta del proyecto
```

Palabras que vas a ver: **Docker** es el programa que corre «contenedores»; un **contenedor** es como una computadora pequeña y aislada dentro de la tuya. Oracle vive en un contenedor llamado **`oracle23c`**. Un **puerto** es la «puerta» numerada por la que un programa recibe conexiones: Oracle usa la {{ e.ORACLE_PORT }}, la API la 8000 y la interfaz la 5173. `make algo` es un atajo: ejecuta lo que dice el archivo `Makefile` (`make help` los lista todos).

**Orden de cada día:** (1) Oracle encendido → (2) la API → (3) la interfaz. Si Oracle no está listo, la API no puede leer nada.

## 1. Encender Oracle en Docker (paso a paso)

### 1.1 ¿Está corriendo Docker?

```
systemctl is-active docker      # debe decir «active»: Docker está encendido
docker ps                       # lista los contenedores ENCENDIDOS; si responde (aunque sea vacío), Docker funciona
```

- Si `systemctl` dice `inactive`: `sudo systemctl start docker` (enciende Docker; pide tu contraseña de Linux).
- Si `docker ps` dice `permission denied`: tu usuario no está en el grupo de Docker. `sudo usermod -aG docker $USER` y cierra y abre tu sesión.

### 1.2 ¿Existe el contenedor `oracle23c`?

```
docker ps -a                    # lista TODOS los contenedores, encendidos y apagados
```

Busca la fila `oracle23c` y lee la columna **STATUS**:

| STATUS dice | Significa | Qué hacer |
|---|---|---|
| `Up … (healthy)` | Encendido y listo | Nada: ya puedes usarlo |
| `Up … (health: starting)` | Encendido, pero Oracle todavía se está preparando | Espera (1.4) |
| `Up … (unhealthy)` | Encendido pero con problemas | Mira el registro (1.4) |
| `Exited (…) hace …` | Existe, pero está apagado | Enciéndelo (1.3) |
| no aparece | No existe en esta computadora | Créalo (1.5) |

### 1.3 Encender el contenedor que ya existe

```
docker start oracle23c          # enciende el contenedor que ya existe (los datos siguen ahí)
```

En tu laptop el contenedor ya existe, así que **este es el comando de todos los días**. Además tiene `restart: unless-stopped`: si la laptop se reinicia, Docker lo vuelve a encender solo (a menos que tú lo hayas apagado con `docker stop`).

### 1.4 Esperar a que esté listo («healthy»)

Oracle tarda **1 a 2 minutos** en estar listo después de encender. Para saber cuándo:

```
docker ps                                              # mira STATUS: espera a que diga (healthy)
docker inspect -f '{{ '{{' }}.State.Health.Status{{ '}}' }}' oracle23c    # responde solo una palabra: starting, healthy o unhealthy
docker logs -f oracle23c                               # muestra lo que va diciendo Oracle, en vivo
```

Con `docker logs -f` espera a ver **`DATABASE IS READY TO USE!`**; luego sal con **Ctrl+C** (eso solo deja de mirar el registro: Oracle sigue encendido). Para ver solo lo último: `docker logs --tail 50 oracle23c`.

### 1.5 Si el contenedor no existe (otra computadora o un compañero)

```
make env                        # crea el .env con contraseñas aleatorias (solo si todavía no tienes .env)
make oracle-up                  # crea y enciende Oracle con Docker Compose y espera a que esté «healthy»
```

`make oracle-up` corre `scripts/oracle_up.sh`: si `oracle23c` ya existe, solo lo enciende; si no, lo crea con `deploy/docker-compose.yml`, baja la imagen de Oracle (3.7 GB, solo la primera vez) y revisa cada 10 segundos, hasta 20 minutos, hasta que diga «Oracle listo.». Después siguen `make db-init`, `make migrate`, `make db-lector` y los demás pasos de `INSTALACION.md`, sección 2.

- Si dice `pull access denied`: entra a container-registry.oracle.com con una cuenta gratis, acepta los términos de la imagen y luego `docker login container-registry.oracle.com`.

### 1.6 Si el puerto {{ e.ORACLE_PORT }} está ocupado

```
ss -ltnp | grep {{ e.ORACLE_PORT }}            # quién escucha en el puerto de Oracle
docker ps --format '{{ '{{' }}.Names{{ '}}' }} {{ '{{' }}.Ports{{ '}}' }}'      # qué contenedor tiene publicado cada puerto
```

Si es **otro contenedor** (por ejemplo, un Oracle viejo con otro nombre): `docker stop <nombre>` y vuelve a `docker start oracle23c`. Si es un Oracle instalado sin Docker, apágalo desde su servicio. Si `ss` muestra `docker-proxy`, normalmente es tu propio `oracle23c`: ya está encendido.

### 1.7 Apagar Oracle

```
docker stop oracle23c           # apaga Oracle con cuidado; los datos quedan guardados en su volumen
```

Apágalo solo cuando termines (antes apaga la API: `scripts/apagar.sh`). **Nunca** uses `docker rm oracle23c` ni `docker volume rm oracle23c_data`: eso **borra** el contenedor o los datos.

## 2. Conectarte a la base

### 2.1 Desde la terminal

```
make sql                                        # consola SQL*Plus de SOLO LECTURA; lee usuario y contraseña del .env
scripts/sql.sh scripts/sql/consultas.sql        # corre las 9 consultas guiadas y muestra los resultados
docker exec -it oracle23c sqlplus {{ e.ORACLE_READONLY_USER }}@//localhost:1521/{{ e.ORACLE_SERVICE }}   # lo mismo, a mano: pide la contraseña
```

La contraseña que pide el último es la de la variable `ORACLE_READONLY_PASSWORD` de tu `.env` (`grep ORACLE_READONLY_PASSWORD .env`). Dentro: termina cada consulta con `;`, por ejemplo `SELECT COUNT(*) FROM sothix.estrella;`, y sal con `EXIT`.

### 2.2 Con DBeaver

**Nueva conexión → Oracle →** *Connection type* Basic · **Host** `{{ e.ORACLE_HOST }}` (variable `ORACLE_HOST`) · **Port** `{{ e.ORACLE_PORT }}` (`ORACLE_PORT`) · *Database*: elige **Service Name** (no SID) y escribe `{{ e.ORACLE_SERVICE }}` (`ORACLE_SERVICE`) · **Username** `{{ e.ORACLE_READONLY_USER }}` (`ORACLE_READONLY_USER`) · **Password**: la de `ORACLE_READONLY_PASSWORD` → **Probar conexión** → **Finalizar**. Las tablas están en **Esquemas → SOTHIX → Tablas**. Consultas ya escritas: `scripts/sql/consultas.sql`.

### 2.3 En el navegador

**Admin de Django:** http://127.0.0.1:8000/api/admin/ (con la API encendida; el usuario lo creas una vez con `make admin`). El catálogo y los resultados son de solo lectura; las fotos de entrenamiento y sus cuadritos se pueden corregir, y los modelos solo se pueden activar o desactivar.

## 3. Encender el sistema en tu computadora

| Comando | Qué hace |
|---|---|
| `make api` | Enciende la **API** (Django) en http://127.0.0.1:8000; la documentación está en `/api/docs` y el admin en `/api/admin/`. Deja esa terminal abierta |
| `make web` | Enciende la **interfaz** en http://127.0.0.1:5173. En **otra** terminal |
| `make demo` | **Todo junto** y en segundo plano: Oracle, la API y la interfaz; los registros quedan en `.run/api.log` y `.run/web.log` |
| `scripts/apagar.sh` | Apaga la API y la interfaz que encendió `make demo` (Oracle sigue encendido) |
| `make web-celular` | La interfaz por **HTTPS** en tu red de casa, para probar la cámara, la brújula y el GPS del celular sin el servidor de AWS. Abre en el celular la dirección *Network* y acepta el aviso del certificado |

**¿Ya está encendido?** `ss -ltn | grep -E ':(8000|5173)'` muestra si algo escucha en esos puertos, y `curl -s http://127.0.0.1:8000/api/v1/salud` debe responder un JSON.

## 4. Modelos, métricas y documentos

| Comando | Qué hace |
|---|---|
| `make importar-fotos CARPETA=fotos_entrenamiento/wikimedia` | Carga las fotos de entrenamiento con sus marcas (si la base está vacía) |
| `make guardar-marcas` | Pasa a `fotos_entrenamiento/wikimedia/fotos.json` (que sí va a git) las marcas que corrigieron en la pantalla. No copia fotos propias |
| `make fichas` | Lleva a Oracle las fichas de `backend/sothix/setup/fichas.yaml`. Nunca borra ni marca una como revisada |
| `make guardar-fichas` | Pasa a ese archivo (que sí va a git) las fichas que aprobaron en el admin |
| `make entrenar` | Entrena y compara los 3 modelos del paso 2 contra la regla; activa el mejor en la validación cruzada (unos 25 minutos) |
| `make evaluar` | Mide el reconocimiento con 300 cielos simulados y las fotos reales, y revisa las explicaciones (unos 15 minutos) |
| `make test` | Pruebas del servidor (pytest) y de la interfaz (Vitest). Necesita Oracle encendido |
| `make lint` | Revisa el estilo del código (ruff y ESLint) |
| `make docs` | Regenera los diagramas y el PDF en `Entrega_SothiX/Documentacion_SothiX.pdf` |
| `python -m docgen --capturas` | Vuelve a tomar las capturas de las 5 pantallas (con `make api` y `make web` encendidos; dentro de `backend/`, con `.venv/bin/python`) |
| `python -m docgen.pasos` | Vuelve a dibujar las imágenes de los pasos con la foto de ejemplo |
| `python -m docgen.servidor https://<dominio>` | Mide el servidor de AWS desde fuera (HTTPS, tiempos, puertos) para el objetivo E4 |
| `make coherencia` | Comprueba que la base, el código, los diagramas y el documento digan lo mismo |
| `make guia` | Regenera esta hoja y las demás hojas de apoyo en `guia_personal/` |
| `make entrega` | Arma la carpeta `Entrega_SothiX/` alrededor del PDF |
| `make regenerar` | Todo en orden: pruebas, diagramas, PDF, guía, entrega y coherencia |

## 5. Respaldos

| Comando | Qué hace |
|---|---|
| `make respaldo` | Copia completa del esquema `SOTHIX` local con Data Pump en `../Respaldos_Oracle` (fuera de git) |
| `make respaldo-servidor` | Lo mismo, de la base del servidor de AWS, copiado a `../Respaldos_Oracle` |
| `ls -lh ../Respaldos_Oracle` | Muestra los respaldos que tienes |
| `scripts/restaurar.sh ../Respaldos_Oracle/<archivo>.dmp` | Regresa la base a como estaba en ese respaldo. **Reemplaza todas las tablas**: pide escribir `RESTAURAR` y antes guarda un respaldo de lo que hay |

Haz un respaldo antes de presentar y cópialo a una memoria USB junto con tu `.env`. Para restaurar, apaga la API (Ctrl+C), corre el comando y vuelve a encenderla.

## 6. Problemas y soluciones

| Síntoma | Solución |
|---|---|
| La API se quedó colgada | En su terminal: **Ctrl+C** y otra vez `make api`. Si no cierra: `fuser -k 8000/tcp` |
| «Address already in use» (8000 o 5173) | `ss -ltnp \| grep 8000` dice qué programa lo usa; ciérralo con `scripts/apagar.sh` o Ctrl+C |
| La interfaz dice «error» o no hay datos | La API está apagada o Oracle no está listo: `docker ps` (healthy) y `make api` |
| «Cómo funciona» dice que todavía no hay modelos | Falta `make entrenar` (local) o `scripts/desplegar.sh modelos` (servidor); mientras, el paso 2 usa la regla |
| `make sql` dice que `oracle23c` no está encendido | `docker start oracle23c` y espera a «healthy» |
| DBeaver: *ORA-12514* | Elegiste SID en vez de **Service Name**, o no es `{{ e.ORACLE_SERVICE }}` |
| DBeaver o SQL\*Plus: *ORA-01017* | Usuario o contraseña equivocados: revisa `ORACLE_READONLY_USER` y `ORACLE_READONLY_PASSWORD` |
| *ORA-00942* (la tabla no existe) | Escríbela como `sothix.estrella`; si es nueva, `make db-lector` le da permiso al lector. Las tablas de cuentas y sesiones no se ven a propósito |
| Oracle en `unhealthy` | `docker logs --tail 50 oracle23c`; revisa espacio (`df -h`) y unos 4 GB de RAM libres |
| `uv: command not found` | Cierra y abre la terminal, o `export PATH=$HOME/.local/bin:$PATH` |

## 7. El servidor de AWS

Todo se hace desde tu computadora; el script entra por SSH. Necesita `deploy/servidor.env` (cópialo de `deploy/servidor.env.example` y pon la dirección y tu llave `.pem`; ese archivo no se sube a git). Los pasos de la consola de AWS están en `docs/despliegue.md`.

| Comando | Qué hace |
|---|---|
| `scripts/desplegar.sh preparar` | **Una vez:** instala Docker en el servidor, clona el proyecto, crea su `.env` y lo enciende (de 10 a 30 minutos; casi todo es descarga) |
| `scripts/desplegar.sh modelos` | Copia los modelos entrenados de tu computadora al servidor |
| `scripts/desplegar.sh admin` | Crea la cuenta de administrador del servidor (te pide usuario y contraseña) |
| `make desplegar` | Sube la última versión: el servidor baja de GitHub, reconstruye y se comprueba por HTTPS. **Antes haz `git push`** |
| `scripts/desplegar.sh estado` | Contenedores, últimas líneas de la bitácora y qué hay en la base |
| `scripts/desplegar.sh tunel` | Túnel SSH para DBeaver: Host `127.0.0.1`, puerto `15210` (deja la terminal abierta) |
| `make respaldo-servidor` | Respaldo de Oracle del servidor copiado a `../Respaldos_Oracle` |
| `ssh -i ~/.ssh/<tu-llave>.pem ubuntu@<dominio>` | Entrar al servidor a mano (`exit` para salir) |

**Apagar al terminar:** en la consola de AWS, la instancia → *Instance state → Stop* (deja de cobrar la máquina; el disco cuesta centavos). Para borrarlo todo: *Terminate* y liberar la IP elástica.

## 8. Git básico para el equipo

| Comando | Qué hace |
|---|---|
| `git status` | Dice en qué rama estás y qué archivos cambiaste. Úsalo siempre antes de subir algo |
| `git pull` | Trae lo último del repositorio en GitHub. Hazlo **antes** de empezar a trabajar |
| `git switch -c mi-cambio` | Crea una rama nueva para tu cambio y te pasa a ella |
| `git switch main` | Cambia a la rama `main` (o a la que nombres) |
| `git diff --stat` | Resume qué archivos cambiaste y cuántas líneas |
| `git add archivo` | Prepara un archivo para guardarlo en el historial (mejor que `git add -A`, para no subir algo por error) |
| `git commit -m "qué hice"` | Guarda en el historial los archivos preparados, con un mensaje en español y en una línea |
| `git push -u origin mi-cambio` | Sube tu rama a GitHub (después basta `git push`) |
| `git log --oneline --graph` | Muestra el historial resumido, con las ramas dibujadas |

**El repositorio es público.** Nunca subas `.env`, contraseñas, tokens, `guia_personal/` ni respaldos (`.dmp`). Antes de cada `git push` mira `git status` y `git diff --stat`. Si subes un secreto por error, cámbialo de inmediato (borrar el commit no basta) y avisa al equipo. Si git avisa de un **conflicto** (los dos editaron lo mismo), abran el archivo, quiten las marcas `<<<<<<<`, `=======` y `>>>>>>>` y decidan juntos qué queda.
