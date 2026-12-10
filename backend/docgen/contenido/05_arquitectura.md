# Arquitectura

La arquitectura se describe con el modelo C4 {{ cita('c4model') }} (contexto en la sección 3, contenedores y componentes aquí) y con un diagrama de despliegue UML. Todos los diagramas se dibujan por código.

## Contenedores

{{ figura('c4_contenedores', 'Contenedores (nivel 2 del modelo C4)', ancho='92%') }}

La **interfaz web** (React con TypeScript, que se compila a JavaScript, y CSS) solo habla con la **capa web en Django** {{ cita('django') }} (`backend/sothix_web/`). Esa capa publica la API REST con **Django Ninja** {{ cita('django_ninja') }} bajo `/api/v1`; además ofrece el **administrador de Django** en `/api/admin/` para consultar los datos de Oracle desde el navegador. Se sirve con uvicorn sobre la aplicación ASGI de Django, porque «En vivo» transmite eventos con *Server-Sent Events* (SSE).

El paquete `backend/sothix/` está ordenado por capas. Solo `api.py` (crea la API y monta 12 *routers*), `routers/` (las rutas, un archivo por tema), `schemas/` (la forma de las entradas) y `utils/` (sesión y cabecera propia, hilos y JSON) hablan HTTP. El **motor** es `services/` (ingesta, *pipeline*, en vivo, cielo, salud y vocabulario), con toda la inteligencia en `services/ia/` (visión, curvas, agente y «Mira tu cielo»), apoyado en `core/` (configuración, base, seguridad, fuentes y bitácora), `models/` (tablas de SQLAlchemy) y `setup/` (catálogos YAML). La regla: `services/`, `core/`, `models/` y `setup/` no importan Django ni Ninja, así que el mismo código corre desde la terminal (`make ingest`, `make entrenar`). No hay que confundir `sothix/models/` (tablas) con la carpeta raíz `modelos/` (modelos entrenados y sus métricas). Todo lo que hace el sistema queda en una **bitácora de eventos** (tabla `system_event`) que se transmite a la interfaz; como se lee de Oracle, funciona aunque la ingesta corra en otro proceso.

La base Oracle es una sola, con dos dueños de tablas: las {{ esquema | reject('in', ['lab_observacion']) | list | length }} tablas del motor se crean y versionan con **Alembic**, y Django crea y versiona solo las suyas (`auth_*` y `django_*` para el admin, y `lab_observacion` para las observaciones ciudadanas).

## Componentes del backend

{{ figura('c4_componentes', 'Componentes del backend (nivel 3 del modelo C4)', ancho='92%') }}

## Despliegue

{{ figura('despliegue', 'Despliegue actual en la computadora de desarrollo', ancho='88%') }}

{{ nota('Existe un Docker Compose de producción (infra/docker-compose.prod.yml) con Oracle, la API y el sitio estático. No se ha desplegado; la sección 13 lista lo que falta.') }}

## Decisiones de diseño

{{ tabla('Decisiones de diseño y su justificación', ['Decisión', 'Alternativa', 'Motivo'], [
 ['Django para la capa web', 'FastAPI (versión 3)', 'Requisito del proyecto. Aporta el admin para revisar la base, sesiones y migraciones propias; el motor de IA no cambia.'],
 ['Django Ninja para la API', 'Django REST Framework', 'Rutas tipadas que validan entradas y generan OpenAPI solas, con la misma forma que la API anterior: la interfaz no cambió.'],
 ['ASGI con uvicorn', 'WSGI', 'La transmisión «En vivo» (SSE) mantiene conexiones abiertas; ASGI las atiende sin bloquear el servidor.'],
 ['Alembic para el motor, migraciones de Django para la web', 'Pasar todo al ORM de Django', 'Las tablas del motor ya estaban versionadas y el motor también corre sin Django; Django solo crea sus tablas.'],
 ['Motor de IA sin marco web (services/ no importa Django)', 'IA dentro de las vistas', 'Se prueba y se ejecuta desde la terminal; cambiar de marco web no tocó la IA.'],
 ['Backend por capas (routers, services, core, models)', 'Un solo archivo de rutas de 705 líneas', 'Cada ruta se encuentra por su tema y la IA queda separada de lo que habla HTTP.'],
 ['Oracle en contenedor Docker', 'PostgreSQL', 'Requisito del proyecto; se usa un esquema propio (SOTHIX) en el contenedor existente. El controlador oracledb no necesita cliente instalado.'],
 ['SQLAlchemy 2 y Alembic', 'SQL a mano', 'Migraciones versionadas; los modelos y la base real son la fuente del diagrama entidad-relación.'],
 ['ALeRCE para ZTF y Rubin', 'Plataforma de datos de Rubin', 'API pública sin cuenta y con clasificaciones de referencia; la plataforma de Rubin exige derechos de datos.'],
 ['Red neuronal pequeña de 3 canales', 'Modelo preentrenado grande', 'Sin GPU y con imágenes de 63 × 63 píxeles: entrena en CPU y se explica con Grad-CAM.'],
 ['Selección de modelos con validación', 'Elegir el mejor en prueba', 'Elegir con la prueba sesga el resultado final; la prueba solo se usa para reportar.'],
 ['Agente con reglas, Bayes y lógica difusa', 'Una sola red neuronal', 'Cada técnica cubre un tema de IA y la decisión queda explicada.'],
 ['Ramificación y acotamiento en el plan', 'Solo estrategia voraz', 'Permite comprobar el óptimo y medir cuándo mejora a la voraz.'],
 ['Visión clásica y lógica difusa en «Mira tu cielo»', 'Resolver la placa (plate solving) o un servicio en línea', 'Corre en milisegundos, sin internet y se explica paso a paso; identificar cada estrella requeriría catálogos e índices grandes.'],
 ['Datos locales primero', 'Depender de servicios en línea', 'Lo externo solo actualiza; si falla, el sistema sigue con lo guardado y lo dice.'],
 ['Vocabulario único en YAML', 'Textos repartidos en el código', 'La API, la interfaz y este documento usan las mismas palabras.'],
 ['Sesión solo para marcar', 'Login para todo', 'Mirar sigue siendo libre; la identidad solo hace falta para registrar quién decidió.'],
 ['SSE desde la bitácora en Oracle', 'WebSockets o métricas en memoria', 'Unidireccional y simple; al leer de la base, los números son reales y sobreviven a reinicios.'],
 ['Imágenes del cielo por el servidor (SkyView)', 'Visor WebGL como única vía', 'Funciona en cualquier navegador y sin WebGL; con caché y, sin red, el recorte guardado del telescopio.']]) }}
