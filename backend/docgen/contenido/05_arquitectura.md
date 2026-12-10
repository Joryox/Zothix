# Arquitectura cliente-servidor

SothiX sigue el modelo **cliente-servidor**: un programa (el cliente) pide datos y otro (el servidor) los prepara y responde. Hay tres partes, y cada una corre en su propio proceso:

{{ tabla('Las tres partes del sistema', ['Parte', 'Qué hace', 'Tecnología', 'Carpeta', 'Dirección'], [
 ['Cliente', 'Muestra las pantallas en el navegador y pide los datos al servidor', 'React ' ~ '18 con TypeScript, compilado con Vite', 'frontend/src/', 'http://127.0.0.1:5173'],
 ['Servidor', 'Recibe las peticiones, ejecuta la inteligencia artificial y lee y escribe en la base', 'Django ' ~ versiones.get('django', '5.2') ~ ' y Django Ninja ' ~ versiones.get('django-ninja', '') ~ ', servido por uvicorn (ASGI)', 'backend/sothix_web/ y backend/sothix/', 'http://127.0.0.1:8000'],
 ['Base de datos', 'Guarda alertas, modelos, candidatos, planes, cuentas y observaciones', 'Oracle AI Database 26ai Free (23.26) en Docker', 'contenedor oracle23c, esquema SOTHIX', '127.0.0.1:1521, servicio FREEPDB1']], clase='dic ids') }}

Algunos términos: **API** es la lista de direcciones que el servidor atiende y que devuelven datos en formato JSON (texto con estructura); **Django** es el marco de Python con el que está hecho el servidor; **Django Ninja** es la parte que define las rutas de la API dentro de Django; **ASGI** es la forma en que uvicorn le pasa las peticiones a Django y permite mantener conexiones abiertas, como la de «En vivo».

## Cómo viaja una petición

Cuando una pantalla necesita datos, por ejemplo la lista de «Supernovas», ocurre esto:

1. El cliente pide `GET /api/v1/candidatos` a la misma dirección de la que se cargó (`:5173`). El servidor de desarrollo de Vite reenvía todo lo que empieza con `/api` al servidor Django en `:8000` (`frontend/vite.config.ts`).
2. uvicorn entrega la petición a Django (`backend/sothix_web/asgi.py`). Las rutas de Django (`backend/sothix_web/urls.py`) mandan `/api/admin/` al administrador de Django y el resto de `/api/` a la API de Django Ninja (`backend/sothix/api.py`).
3. La API busca la función de esa ruta en `backend/sothix/routers/`, un archivo por tema. Si la ruta escribe datos, exige la cabecera propia `X-SothiX` y, para marcar candidatos, una sesión (`backend/sothix/utils/auth.py`).
4. La función pide una conexión a Oracle con `bd(request)`. El middleware `SesionBaseDatos` (`backend/sothix_web/middleware.py`) confirma los cambios al terminar si todo salió bien y los deshace si hubo error.
5. Si hace falta inteligencia artificial, la función llama al motor (`backend/sothix/services/`), que no depende de Django.
6. La respuesta vuelve como JSON y el cliente la dibuja en pantalla.

## Contenedores

En el modelo C4, un **contenedor** es una pieza que se ejecuta por separado: el navegador con la interfaz, el servidor Django, la base de datos y los comandos de terminal.

{{ figura('c4_contenedores', 'Contenedores: cliente, servidor y base de datos (nivel 2 del modelo C4)', ancho='92%') }}

El servidor Django también ofrece el **administrador de Django** en `/api/admin/`, que muestra las tablas de Oracle en el navegador en modo de solo lectura, y la documentación interactiva de la API en `/api/docs`. Los comandos de terminal (`make ingest`, `make entrenar`, `make candidatos`) usan el mismo motor sin pasar por el servidor (`backend/sothix/cli.py`).

La base de datos tiene dos dueños de tablas: las {{ esquema | reject('in', ['lab_observacion']) | list | length }} tablas del motor se crean y se actualizan con **Alembic** (`backend/alembic/`), y Django crea las suyas con sus propias migraciones (`backend/sothix_web/migrations/`): las de cuentas y sesiones del administrador (`auth_*` y `django_*`) y `lab_observacion`, las observaciones de «Mira tu cielo».

## Capas del servidor

El código del servidor está en `backend/sothix/`, ordenado por capas. Solo las tres primeras saben de HTTP:

- `api.py`: crea la API de Django Ninja y monta sus 12 grupos de rutas (*routers*).
- `routers/`: las rutas, un archivo por tema: `cuentas.py`, `candidatos.py`, `panel.py`, `imagenes.py`, `plan.py`, `modelos.py`, `recorrido.py`, `cielo.py`, `vivo.py`, `preguntale.py`, `salud.py` y `tu_cielo.py`.
- `schemas/` y `utils/`: la forma de los datos que se reciben, y la autenticación, los hilos y el formato JSON.
- `services/`: el motor: descarga de alertas (`ingest.py`, `rubin.py`), candidatos y plan (`pipeline.py`), ingesta en vivo (`vivo.py`), imágenes del cielo (`cielo.py`), estado del sistema (`salud.py`) y vocabulario (`vocabulario.py`).
- `services/ia/`: toda la inteligencia artificial: la red neuronal (`vision.py`, `vision_rubin.py`), las curvas de luz (`curvas.py`, `datos.py`), el agente (`agente/`), «Mira tu cielo» (`tu_cielo.py`) y el filtro «¿es cielo?» (`es_cielo.py`).
- `core/`: configuración, conexión a Oracle, seguridad, disponibilidad de fuentes externas y bitácora de eventos.
- `models/`: las tablas de la base escritas con SQLAlchemy.
- `setup/`: catálogos en YAML (lugares, vocabulario, agujeros negros) y la carga inicial.

**La regla:** `services/`, `core/`, `models/` y `setup/` no importan Django. Así la misma inteligencia corre desde el servidor y desde la terminal. No hay que confundir `backend/sothix/models/` (tablas) con la carpeta `modelos/` de la raíz (modelos entrenados y sus métricas).

Todo lo que hace el sistema queda en una **bitácora de eventos** (tabla `system_event`, escrita por `backend/sothix/core/eventos.py`). La pantalla «En vivo» la lee de Oracle, así que muestra también lo que hace un comando que corre en otra terminal.

## Componentes del servidor

{{ figura('c4_componentes', 'Componentes del servidor por capas (nivel 3 del modelo C4)', ancho='92%') }}

## Despliegue

El **diagrama de despliegue** muestra en qué máquina y en qué proceso corre cada parte. Hoy todo corre en una sola computadora con Linux.

{{ figura('despliegue', 'Despliegue en la computadora de trabajo', ancho='92%') }}

Para abrir el sistema en un celular hay dos caminos: `make web-celular` sirve la interfaz por HTTPS en la red wifi local, y `make celular` (`scripts/celular.sh`) compila la interfaz, la sirve con `vite preview` en el puerto 4173 y la publica por un túnel temporal de Cloudflare con un código QR. El túnel solo deja pasar la API pública `/api/v1`; el administrador y Oracle no salen de la computadora.

## Decisiones de diseño

{{ tabla('Decisiones de diseño y su motivo', ['Decisión', 'Alternativa', 'Motivo'], [
 ['Django para el servidor', 'Un marco más ligero sin administrador', 'Requisito del proyecto. Aporta el administrador para revisar la base, sesiones y migraciones propias.'],
 ['Django Ninja para la API', 'Django REST Framework', 'Cada ruta es una función con tipos; Ninja valida las entradas y genera la documentación interactiva sola.'],
 ['ASGI con uvicorn', 'WSGI', '«En vivo» mantiene conexiones abiertas para enviar eventos; ASGI las atiende sin bloquear el servidor.'],
 ['Alembic para el motor, migraciones de Django para lo de Django', 'Pasar todo al ORM de Django', 'El motor también corre sin Django, desde la terminal; Django solo crea sus tablas.'],
 ['Inteligencia sin Django (services/ no importa Django)', 'Inteligencia dentro de las rutas', 'Se prueba y se ejecuta desde la terminal, y cada parte se encuentra por su carpeta.'],
 ['Oracle en Docker', 'PostgreSQL', 'Requisito del proyecto; se usa un esquema propio (SOTHIX). El controlador oracledb no necesita cliente instalado.'],
 ['SQLAlchemy y Alembic', 'SQL escrito a mano', 'Migraciones con historial; las tablas en código y la base real se comparan automáticamente.'],
 ['ALeRCE para ZTF y Rubin', 'Plataforma de datos de Rubin', 'API pública sin cuenta y con clasificaciones de referencia; la plataforma de Rubin exige cuenta.'],
 ['Red neuronal pequeña de 3 canales', 'Modelo grande preentrenado', 'Sin tarjeta gráfica y con imágenes de 63 × 63 píxeles: entrena en el procesador y se explica con Grad-CAM.'],
 ['Elegir el modelo con validación', 'Elegir el mejor en prueba', 'Elegir con la prueba infla el resultado final; la prueba solo se usa para reportar.'],
 ['Agente con reglas, Bayes y lógica difusa', 'Una sola red neuronal', 'Cada decisión queda explicada paso a paso.'],
 ['Visión clásica en «Mira tu cielo»', 'Un servicio en línea', 'Corre en la computadora, sin internet, y cada paso se puede explicar.'],
 ['Datos locales primero', 'Depender de servicios en línea', 'Lo externo solo actualiza; si falla, el sistema sigue con lo guardado y lo dice.'],
 ['Vocabulario único en YAML', 'Textos repartidos en el código', 'La API, la interfaz y este documento usan las mismas palabras (backend/sothix/setup/vocabulario.yaml).'],
 ['Sesión solo para marcar', 'Pedir cuenta para todo', 'Mirar es libre; la identidad solo hace falta para registrar quién decidió.'],
 ['Eventos en vivo desde la bitácora en Oracle', 'WebSockets o métricas en memoria', 'Un solo sentido y simple; al leer de la base, los números son reales y sobreviven a reinicios.']]) }}
