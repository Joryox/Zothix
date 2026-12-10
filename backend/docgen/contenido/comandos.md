# Comandos de SothiX

*Hoja de comandos para usted. Generada el {{ hoy.strftime('%d/%m/%Y') }}. No trae contraseñas: cada una está en su archivo `.env` y aquí solo se dice en qué variable.*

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

Oracle tarda **1 a 2 minutos** en estar listo después de encender (la primera vez que se crea, de 3 a 10). Para saber cuándo:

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

`make oracle-up` corre `scripts/oracle_up.sh`: usa `infra/docker-compose.yml`, baja la imagen de Oracle (varios GB, solo la primera vez) y revisa cada 10 segundos, hasta 20 minutos, hasta que diga «Oracle listo.». Después siguen `make db-init`, `make migrate`, `make db-lector` y los demás pasos de `INSTALACION.md`, sección 2.

- Si dice `pull access denied`: entra a container-registry.oracle.com con una cuenta gratis, acepta los términos de la imagen y luego `docker login container-registry.oracle.com`.
- **En tu laptop no uses `make oracle-up`**: tu `oracle23c` se creó a mano, fuera de Docker Compose, así que Compose intentaría crear otro con el mismo nombre (y con otro volumen, vacío). Usa `docker start oracle23c`.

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
scripts/sql.sh scripts/sql/navegacion.sql       # corre las 15 consultas guiadas y muestra los resultados
docker exec -it oracle23c sqlplus {{ e.ORACLE_READONLY_USER }}@//localhost:1521/{{ e.ORACLE_SERVICE }}   # lo mismo, a mano: pide la contraseña
```

La contraseña que pide el último es la de la variable `ORACLE_READONLY_PASSWORD` de tu `.env` (`grep ORACLE_READONLY_PASSWORD .env`). Dentro: termina cada consulta con `;`, por ejemplo `SELECT COUNT(*) FROM sothix.astro_object;`, y sal con `EXIT`.

### 2.2 Con DBeaver

**Nueva conexión → Oracle →** *Connection type* Basic · **Host** `{{ e.ORACLE_HOST }}` (variable `ORACLE_HOST`) · **Port** `{{ e.ORACLE_PORT }}` (`ORACLE_PORT`) · *Database*: elige **Service Name** (no SID) y escribe `{{ e.ORACLE_SERVICE }}` (`ORACLE_SERVICE`) · **Username** `{{ e.ORACLE_READONLY_USER }}` (`ORACLE_READONLY_USER`) · **Password**: la de `ORACLE_READONLY_PASSWORD` → **Probar conexión** → **Finalizar**. Las tablas están en **Esquemas → SOTHIX → Tablas**. Paso a paso y consultas útiles: guía personal, sección 5.

### 2.3 En el navegador

**Admin de Django:** http://127.0.0.1:8000/api/admin/ (con la API encendida; el usuario lo creas una vez con `make admin`). Todo es de solo lectura.

## 3. Encender el sistema

| Comando | Qué hace |
|---|---|
| `make api` | Enciende el **backend** (la API de Django) en http://127.0.0.1:8000; la documentación está en `/api/docs`. Deja esa terminal abierta |
| `make web` | Enciende el **frontend** (la interfaz) en http://127.0.0.1:5173. En **otra** terminal |
| `make demo` | **Todo junto** y en segundo plano: intenta encender Oracle (`docker start oracle23c`), la API y la interfaz; los registros quedan en `.run/api.log` y `.run/web.log` |
| `scripts/apagar.sh` | Apaga la API y la interfaz que encendió `make demo` (Oracle sigue encendido) |
| `make web-celular` | En lugar de `make web`: la interfaz por **HTTPS** en tu red de casa o escuela, para que el celular dé brújula, giroscopio y GPS. Abre en el celular la dirección *Network* que imprime y acepta el aviso del certificado |
| `make celular` | Abre el sistema en **cualquier** celular, aunque no esté en tu red: compila la interfaz, la sirve en el puerto 4173 y crea un enlace temporal `https://….trycloudflare.com` con un **QR**. Necesita `make api` encendida en otra terminal. Ctrl+C lo apaga |
| `make docker-app` | Opcional: la API y la interfaz en contenedores, en http://127.0.0.1:8080 (la primera vez tarda) |
| `make docker-app-down` | Apaga esos dos contenedores (Oracle sigue encendido) |

**Para presentar, lo más seguro:** terminal 1 `docker start oracle23c` (esperar «healthy»), terminal 2 `make api`, terminal 3 `make web`. Así ves los errores de cada parte en su ventana.

**¿Ya está encendido?** `ss -ltn | grep -E ':(8000|5173)'` muestra si algo escucha en esos puertos, y `curl -s http://127.0.0.1:8000/api/v1/salud` debe responder un JSON.

## 4. Pruebas y documentos

| Comando | Qué hace |
|---|---|
| `make test` | Corre las pruebas del backend (pytest) y luego las de la interfaz (npm test). Necesita Oracle encendido |
| `make lint` | Revisa el estilo del código (ruff en Python y ESLint en la interfaz) |
| `make coherencia` | Comprueba que la base, el código, los diagramas y el documento digan lo mismo |
| `make docs` | Regenera los diagramas y el documento en `Entrega_SothiX/Documentacion_SothiX.pdf` (consulta referencias en internet) |
| `make guia` | Regenera tus dos PDF privados: `guia_personal/Guia_Personal_SothiX.pdf` y esta hoja, `guia_personal/Comandos_SothiX.pdf` |
| `make entrega` | Arma la carpeta `Entrega_SothiX/` (diagramas, base, modelos, código en zip) alrededor del PDF; si no existe el PDF, pide correr antes `make docs` |
| `make regenerar` | Todo en orden: diagramas, referencias, pruebas, PDF, guía, entrega y coherencia |
| `make help` | Lista todos los comandos `make` con una línea de explicación |

## 5. Respaldos

| Comando | Qué hace |
|---|---|
| `make respaldo` | Copia completa del esquema `SOTHIX` con Oracle Data Pump; deja un archivo `sothix_<fecha>.dmp` y su bitácora `.log` en `../Respaldos_Oracle` (fuera del proyecto y de git). Oracle debe estar encendido |
| `ls -lh ../Respaldos_Oracle` | Muestra los respaldos que tienes y cuánto pesan |

Hazlo antes de presentar y cópialo a una memoria USB junto con tu `.env`. **Restaurar** es delicado (reemplaza datos): las instrucciones están al inicio de `scripts/respaldo.sh`; hazlo solo con calma y con alguien al lado.

## 6. Problemas y soluciones

| Síntoma | Solución |
|---|---|
| La API se quedó colgada al recargar (la página se queda «cargando» o no responde) | En la terminal de la API: **Ctrl+C** y otra vez `make api`. Si Ctrl+C no la cierra: `fuser -k 8000/tcp` y `make api`. Si la encendiste con `make demo`: `scripts/apagar.sh` y `make demo` |
| «Address already in use» o el puerto 8000 ocupado | `ss -ltnp \| grep 8000` dice qué programa lo usa y su número de proceso (*pid*; solo lo muestra si el programa es tuyo). Si es una API vieja: `scripts/apagar.sh` o `fuser -k 8000/tcp` |
| El puerto 5173 ocupado | `ss -ltnp \| grep 5173`; ciérralo con `scripts/apagar.sh` o con Ctrl+C en la terminal de `make web` |
| La interfaz abre pero dice que no hay datos o «error» | La API está apagada o Oracle no está listo: revisa `docker ps` (healthy) y `make api` |
| `make sql` dice «El contenedor oracle23c no está encendido» | `docker start oracle23c` y espera a «healthy» |
| DBeaver: *IO Error* o *Connection refused* | Oracle apagado o todavía arrancando: `docker ps` |
| DBeaver: *ORA-12514* (no conoce el servicio) | Elegiste SID en vez de **Service Name**, o el nombre no es `{{ e.ORACLE_SERVICE }}` |
| DBeaver o SQL\*Plus: *ORA-01017* | Usuario o contraseña equivocados: revisa `ORACLE_READONLY_USER` y `ORACLE_READONLY_PASSWORD` en `.env` |
| *ORA-00942* (la tabla no existe) | El nombre está mal escrito (escríbelo como `sothix.candidate`) o es una tabla que el lector no puede ver a propósito (`app_user`, `user_session`) |
| Oracle queda en `unhealthy` o no arranca | `docker logs --tail 50 oracle23c` para ver el error; revisa que haya espacio en disco (`df -h`) y unos 4 GB de RAM libres |
| `uv: command not found` | Cierra y abre la terminal, o `export PATH=$HOME/.local/bin:$PATH` |
| Aviso «Funcionando con datos locales» | No hay internet o ALeRCE no responde. Todo sigue funcionando con lo guardado |
| `make celular` dice que la API no responde | Enciende `make api` en otra terminal y vuelve a intentarlo |

## 7. Git básico para el equipo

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
