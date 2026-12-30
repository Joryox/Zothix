# Arquitectura cliente-servidor y despliegue en AWS

Este capítulo responde «¿dónde corre cada parte?». SothiX reparte el trabajo entre un **servidor** en internet, que guarda los datos y hace todo el cálculo, y un **cliente**, el navegador, que solo pide y muestra.

## Qué hace el cliente y qué hace el servidor

| | Cliente (navegador del celular o la computadora) | Servidor (máquina de AWS) |
|---|---|---|
| Qué es | Chrome, Firefox, Safari… en cualquier dispositivo | Una computadora de Amazon EC2 con Ubuntu 24.04 |
| Qué programa corre | La interfaz en React (JavaScript), descargada del servidor | Caddy, Django con Django Ninja, y Oracle, en contenedores de Docker |
| Qué hace | Toma o elige la foto, lee los sensores del celular (con permiso), reduce la foto para que viaje rápido, la envía y dibuja lo que recibe | Los 6 pasos: lee la foto, separa el cielo, encuentra y reconoce las estrellas, calcula las capas y la calidad del cielo, explica y recomienda |
| Qué datos tiene | Solo la foto mientras se envía, el video de la cámara mientras se apunta (y si el usuario prefiere el modo claro u oscuro) | El catálogo de estrellas, los modelos entrenados, las fotos de entrenamiento y los resultados, en Oracle |

La regla es sencilla: **el servidor calcula y el navegador solo dibuja.** Por ejemplo, el navegador no sabe qué es Orión: recibe una lista de líneas en píxeles y las traza sobre la foto. Así cualquier celular, aunque sea sencillo, obtiene el mismo resultado. «Apuntar» sigue la misma regla: el servidor calcula dónde están la Luna y los planetas, y el navegador pone sus nombres sobre la imagen de la cámara.

## Componentes

{{ figura("componentes", "Componentes del sistema: la interfaz en el cliente y, en el servidor, Caddy, la API, los 6 pasos y Oracle") }}

- **Interfaz (React con Vite y TypeScript),** `frontend/src/`. Seis pantallas: Inicio, Apuntar, Analizar, Planetario, Cómo funciona y Fotos de entrenamiento. Se descarga del servidor y corre en el navegador.
- **Caddy,** `deploy/Caddyfile`. El servidor de páginas: entrega los archivos de la interfaz, reenvía todo lo que empieza con `/api/` a Django y obtiene solo el certificado HTTPS de Let's Encrypt.
- **API (Django y Django Ninja),** `backend/sothix/api.py` y `backend/sothix/routers/`. Recibe las peticiones, valida los datos, llama a los 6 pasos y guarda el resultado con el ORM de Django. También ofrece el admin de Django en `/api/admin/` y la documentación de la API en `/api/docs`.
- **Los 6 pasos,** `backend/sothix/services/ia/`. Python puro (NumPy, SciPy, scikit-learn, PyTorch y astropy): no sabe nada de Django ni de Oracle; recibe el catálogo y el modelo ya cargados y devuelve la respuesta.
- **Oracle Database 26ai Free (versión 23.26),** con las 12 tablas del sistema y las de Django. El catálogo se lee una sola vez y se queda en memoria; el modelo activo también, hasta que se activa otro.

## Despliegue en AWS

{{ figura("despliegue", "Despliegue: el navegador se conecta por HTTPS a la máquina de AWS, donde corren tres contenedores") }}

{% if not servidor.get("fotos") %}{{ nota("Esta versión del documento se generó antes de medir el sistema en AWS. El despliegue ya se ensayó completo, desde cero, en la computadora del equipo, con los mismos scripts y contenedores (capítulo 11). Falta la medición en línea del objetivo E4 (python -m docgen.servidor).", "Pendiente") }}

{% endif %}**La máquina.** Una instancia **EC2 m7i-flex.large** (2 procesadores virtuales y 8 GB de memoria), elegible en el plan gratuito de las cuentas nuevas de AWS, con Ubuntu 24.04, un disco gp3 de 40 GB (el sistema ocupa unos 25) y una IP elástica (fija). Oracle Free necesita al menos 2 GB de memoria para su contenedor, por eso no alcanza una máquina de 1 GB.

**La dirección.** Un subdominio gratuito de DuckDNS apunta a la IP elástica. Con un nombre de dominio, Caddy obtiene un certificado HTTPS válido, y con HTTPS el navegador del celular permite usar la cámara, la brújula y el GPS.

**Los contenedores** (`deploy/docker-compose.yml`):

| Contenedor | Imagen | Qué hace | Puertos hacia afuera |
|---|---|---|---|
| `sothix_web` | `deploy/Dockerfile.web` (Caddy con la interfaz ya compilada) | HTTPS, interfaz y reenvío de `/api` | 80 y 443 |
| `sothix_api` | `deploy/Dockerfile.api` (Python 3.13 con Django y uvicorn) | La API y los 6 pasos; al arrancar aplica las migraciones y carga las fichas | Ninguno (solo la red interna) |
| `oracle23c` | Oracle Database Free oficial, versión 23.26.3 | La base de datos, con su volumen persistente | Ninguno (solo `127.0.0.1` de la máquina) |

**Los puertos.** El grupo de seguridad de AWS (su cortafuegos) deja entrar solo el 80 y el 443 desde cualquier lugar y el 22 (SSH) solo desde la IP del equipo. Oracle (1521) y la API (8000) **no se ven desde internet**: para revisar la base con DBeaver se abre un túnel SSH (`scripts/desplegar.sh tunel`).

**Los secretos.** Las contraseñas de Oracle y de Django están en un archivo `.env` que existe solo en el servidor; nunca en git ni en las imágenes de Docker.

**El arranque.** Los tres contenedores tienen `restart: unless-stopped`: si la máquina se reinicia, todo vuelve a levantarse solo. Oracle crea sus dos usuarios si faltan (`deploy/oracle/01_usuarios.sh`); la API espera a que la base responda, aplica las migraciones, carga el catálogo y las fotos de entrenamiento si la base está vacía y arranca uvicorn (`deploy/iniciar_api.sh`).

## El viaje de una fotografía

{{ figura("secuencia_analizar", "Secuencia: analizar una fotografía, del navegador al servidor y de regreso") }}

1. El usuario toma la foto en «Apuntar» o la elige en «Analizar». Si es un JPEG de más de 2 048 px, el navegador la reduce a ese tamaño y conserva sus datos (`frontend/src/foto.ts`): una foto de varios MB queda en unos cientos de kB. Después la envía por HTTPS a `POST /api/v1/analisis` junto con los datos que tenga (la fecha, el lugar redondeado y la dirección de la cámara). Si se corta la conexión, lo intenta otra vez con la misma foto.
2. Caddy recibe la petición, comprueba que no pase de 16 MB y la reenvía a Django por la red interna de Docker.
3. Django valida el archivo y llama a `analisis.analizar`, que hace los 6 pasos con el catálogo y el modelo activo que ya están en memoria.
4. Django guarda el resultado en la tabla `analisis` (con las estrellas, las constelaciones, la Luna, el Sol y los planetas reconocidos, y lo que recomendó) **sin la foto**, y responde con un JSON: la imagen reducida, las capas en píxeles, el resumen de cada paso, la calidad del cielo, la explicación y las recomendaciones.
5. El navegador dibuja la foto y las capas. El usuario puede prender y apagar cada capa sin volver a preguntar al servidor.

{% if servidor.get("fotos") %}
En el servidor de AWS, el análisis completo de las fotografías de ejemplo tardó como máximo **{{ "%.1f"|format(servidor.segundos_max) }} segundos** medidos desde la computadora del equipo (incluye el envío por internet), contra una meta de {{ servidor.limite_segundos|int }} s.
{% endif %}

## Por qué estas tecnologías

- **Django y Django Ninja:** Django trae el ORM, las migraciones, el admin y las sesiones; Ninja agrega una API con validación de tipos y documentación automática (OpenAPI).
- **Oracle:** la base de datos pedida en la materia; la edición Free es gratuita y corre en Docker.
- **React:** la interfaz se reparte en componentes y se ejecuta en el cliente, lo que libera al servidor de dibujar.
- **Docker Compose:** la misma descripción de tres contenedores sirve en la computadora del equipo y en AWS.
- **Caddy:** obtiene y renueva solo el certificado HTTPS, sin configuración extra.
- **AWS EC2:** una máquina real en internet, con plan gratuito para cuentas nuevas.
