{{ logo }}

# Guía personal de SothiX

*Documento solo para usted: no lo entregue.* **No trae contraseñas**: cada una está en su archivo `.env` y aquí solo se dice en qué variable. Versión 5.0 (cliente-servidor con Django, capas del backend, ocho pantallas y filtro «¿es cielo?»). Generada el {{ hoy.strftime('%d/%m/%Y') }} con los datos reales de la base.

**Cómo usar esta guía.** Está en tres partes. **Parte A (secciones 1 a 12):** operar el sistema: encenderlo, mover el código, abrir la base, usar las pantallas, ejercicios y el guion de la demostración. **Parte B (secciones 13 a 20): defender el código.** **Parte C (secciones 21 a 24): lo nuevo de la versión 4.** Es lo que más te va a servir con el profesor: dónde está cada cosa, cómo se alimenta y consume datos, dónde está la red neuronal, qué pasa si quitas algo y las preguntas que seguro hará, con respuesta y con el lugar exacto del código para señalar.

Los comandos (encender Oracle en Docker, servidores, pruebas, respaldos y problemas) están aparte, en **`guia_personal/Comandos_SothiX.pdf`**: tenlo abierto junto a esta guía.

| Si quieres… | Ve a la sección |
|---|---|
| Entender cómo viaja una petición, del clic a Oracle y de regreso | **3.4** |
| Abrir la base de datos con DBeaver o con la terminal | **5** |
| Saber qué es cada carpeta y cada archivo | **13** |
| Explicar cómo llegan los datos de ALeRCE a la pantalla y dónde están las APIs | **14** |
| Explicar la red neuronal convolucional (dónde está, capa por capa, cómo se entrena) | **15** |
| Explicar cómo decide el agente y cómo planea la noche | **16** |
| Contestar «¿y si quito tal cosa?» | **17** |
| Prepararte para «a ver, muéstrame dónde…» | **18** |
| Entender las palabras técnicas sin apuros | **19** |
| Practicar y llevar frases de rescate | **20** |
| Explicar Django (dónde está, por qué dos ORM, el admin) | **21** |
| Explicar «Mira tu cielo» y el objetivo social | **22** |
| Contestar «¿y si se cae ALeRCE o el servidor?» | **23** |
| Preguntas nuevas y guion de la versión 4 | **24** |

## 0. Empieza aquí

**La historia en 60 segundos (apréndela casi de memoria):**

> «SothiX recibe **alertas astronómicas reales** por internet desde la **API pública de ALeRCE** (telescopios ZTF y Rubin) y las guarda en una **base de datos Oracle**. Una **red neuronal convolucional** mira tres imágenes de cada alerta y dice si es un objeto real o un defecto de cámara; un **bosque aleatorio** lee la curva de brillo y la clasifica; un **detector de rarezas** mide qué tan atípica es. Luego un **agente de inteligencia artificial**, con reglas, probabilidad de Bayes y lógica difusa, calcula una prioridad y **explica por qué**, y un **planificador** acomoda los mejores candidatos en la noche de un observatorio de México. Es un sistema **cliente-servidor**: el **servidor** (backend) es una **API** hecha en **Django** y el **cliente** es una interfaz hecha en React que se abre en el navegador, también en el celular. Además, cualquier persona puede subir una **foto de su cielo**: SothiX primero revisa que de verdad sea el cielo, luego calcula qué hay arriba y mide qué tan oscuro está, para un mapa ciudadano de contaminación lumínica en México. Y si se cae internet, **sigue funcionando** con lo guardado. Un candidato no es un descubrimiento: la decisión final es de una persona.»

**La fórmula para contestar cualquier pregunta de «¿dónde está…?»:** (1) di **qué** es en una frase, (2) di **en qué archivo** vive, (3) **ábrelo** (Ctrl+P) y señala la función, (4) si puedes, **muéstralo en vivo** (en el sistema, en `/api/docs` o con una consulta SQL). Esta guía te da esos cuatro pasos para casi todo.

**Palabras que vas a oír mucho.** *Cliente-servidor*: un programa pide (el cliente, aquí el navegador con React) y otro responde (el servidor, aquí Django). *API*: la lista de direcciones que el servidor atiende y que contestan con datos. *Backend*: el lado del servidor (Python). *Frontend*: el lado del navegador (React). *Esquema*: el «cajón» de Oracle donde viven las tablas de SothiX (`SOTHIX`).

**Plan de estudio sugerido:** primero lee las secciones 3.3 y 3.4 (el mapa y el viaje de una petición), luego la 13 y la 14 (el mapa y el flujo de datos), después la 15 (la red) y la 16 (el agente). Con eso ya entiendes el 80 %. Termina con la 17 y la 18 y haz el simulacro de la 20 frente al código real.

## 1. Encender y apagar

**Encender todo** (con Docker funcionando):

```
cd ~/Escritorio/Proyecto_Zothix/sothix
docker start oracle23c        # espera ~1 minuto a que diga (healthy) en «docker ps»
make demo                     # enciende la API (:8000) y la interfaz (:5173)
```

**Apagar:** `scripts/apagar.sh` apaga la API y la interfaz. Oracle se apaga con `docker stop oracle23c`. Paso a paso, con qué hacer si algo falla: `Comandos_SothiX.pdf`.

**Comandos útiles:** `make sql` (consola de la base, solo lectura), `make test` (todas las pruebas), `make rubin` (más alertas de Rubin y reentrenar su red), `make candidatos` (que el agente vuelva a priorizar), `make guia` (regenerar esta guía y la de comandos), `make regenerar` (PDF, guía, entrega y comprobación de coherencia).

**Instalar desde cero en otra computadora:** `make env`, `make oracle-up` (crea el contenedor de Oracle), `make install`, `make db-init`, `make migrate` (Alembic y Django), `make admin` (tu usuario del admin), `make db-lector`, `make ingest`, `make entrenar`, `make rubin` (necesita la red de ZTF ya entrenada), `make candidatos`, `make usuario-demo`, `make demo`. (`make ingest` tarda unos 40 minutos porque respeta los límites de ALeRCE; `make rubin`, unos 20.)

## 2. Direcciones y credenciales

<div class="secreto">Las contraseñas <b>no</b> están en esta guía: están en tu archivo <code>.env</code> (en la raíz del proyecto, fuera de git). Para ver una: <code>grep DEMO_PASSWORD .env</code> (cambia el nombre de la variable).</div>

| Qué | Dirección | Usuario | Contraseña |
|---|---|---|---|
| Interfaz (el sistema) | http://127.0.0.1:5173 | no pide | — |
| API, documentación interactiva | http://127.0.0.1:8000/api/docs | no pide | — |
| Admin de Django (ver la base en el navegador) | http://127.0.0.1:8000/api/admin/ | el que creaste con `make admin` | la que elegiste |
| Cuenta para marcar candidatos (botón «Entrar») | http://127.0.0.1:5173 | {{ e.DEMO_USER }} | variable `DEMO_PASSWORD` del `.env` |
| Oracle, solo lectura (DBeaver y consola) | {{ e.ORACLE_HOST }}:{{ e.ORACLE_PORT }}, servicio {{ e.ORACLE_SERVICE }} | {{ e.ORACLE_READONLY_USER }} | variable `ORACLE_READONLY_PASSWORD` del `.env` |
| Oracle, dueño del esquema (lo usa la API) | {{ e.ORACLE_HOST }}:{{ e.ORACLE_PORT }}, servicio {{ e.ORACLE_SERVICE }} | {{ e.ORACLE_USER }} | variable `ORACLE_PASSWORD` del `.env` |

Usa siempre el usuario de **solo lectura** para explorar: no puede borrar ni cambiar nada, y tampoco ve las tablas de cuentas y sesiones.

## 3. El código como pro (VS Code)

### 3.1 Abrir el proyecto bien

Abre la carpeta del proyecto, no la de arriba: **Archivo → Abrir carpeta… → `~/Escritorio/Proyecto_Zothix/sothix`** (o en una terminal: `code ~/Escritorio/Proyecto_Zothix/sothix`). Así VS Code carga la configuración de `.vscode/`:

- **Tareas de un clic** (Ctrl+Shift+P → «Tasks: Run Task»): encender, apagar, consola SQL, las 15 consultas de navegación, pruebas del backend y de la interfaz, revisar estilo y regenerar la documentación.
- **Depurador** (F5): «API con depurador» arranca la API con puntos de interrupción y «pytest del archivo abierto» depura una prueba.
- **Pruebas en la barra lateral** (ícono del matraz): ve y corre las {{ pruebas.resumen[0][2] }} pruebas de Python una por una.
- **Extensiones recomendadas:** VS Code las ofrece al abrir (Python, depurador de Python, Ruff y ESLint).

### 3.2 Atajos que más vas a usar

| Atajo | Qué hace | Pruébalo con |
|---|---|---|
| Ctrl+P | Abrir un archivo por su nombre | escribe `motor` → `agente/motor.py` |
| Ctrl+Shift+O | Saltar a una función del archivo abierto | en `routers/candidatos.py`, escribe `detalle` |
| Ctrl+T | Buscar una función en todo el proyecto | `evaluar_objeto` |
| F12 o Ctrl+clic | Ir a la definición | sobre `evaluar(` en `pipeline.py` |
| Shift+F12 | Ver dónde se usa | sobre `registrar` en `eventos.py` |
| Alt+← / Alt+→ | Regresar o avanzar a donde estabas | después de un F12 |
| Ctrl+Shift+F | Buscar texto en todo el proyecto (ignora lo generado) | `vision_rubin` |
| Ctrl+` | Abrir la terminal | `make sql` |
| F9 / F5 | Poner un punto de interrupción / depurar | ver 3.5 |
| Ctrl+K Ctrl+0 | Plegar todo para ver la estructura | en `routers/candidatos.py` |

### 3.3 Mapa de carpetas (estúdialo primero)

**La regla de capas:** solo cuatro cosas de `backend/sothix/` hablan HTTP: `api.py`, `routers/`, `schemas/` y `utils/`. Todo lo demás (`services/`, `core/`, `models/`, `setup/`) **no importa Django ni Ninja**: es el motor y corre igual desde la terminal (`make ingest`, `make entrenar`). Toda la inteligencia está en `services/ia/`. Si te preguntan «¿y si cambias Django por otro marco (framework) para servidores?», la respuesta es: solo cambian esas cuatro piezas.

| Carpeta | Para qué sirve | Archivos clave |
|---|---|---|
| `backend/sothix/api.py` | Crea la API (`SothixAPI`) y monta los 12 routers bajo `/api/v1` | — |
| `backend/sothix/routers/` | Las rutas, un archivo por tema | `cuentas`, `candidatos`, `panel`, `imagenes`, `plan`, `modelos`, `recorrido`, `cielo`, `vivo`, `preguntale`, `salud`, `tu_cielo` |
| `backend/sothix/schemas/` | La forma de lo que llega en un POST (Pydantic) | `Credenciales`, `Revision`, `Pregunta` |
| `backend/sothix/utils/` | Ayudas de la capa que habla HTTP | `auth.py` (`SESION`, `CABECERA`), `hilos.py` (`RouterEnHilos`), `json.py` |
| `backend/sothix/services/` | El motor: datos y orquestación | `ingest.py`, `rubin.py`, `pipeline.py`, `vivo.py`, `cielo.py`, `salud.py`, `vocabulario.py` |
| `backend/sothix/services/ia/` | Toda la IA y la visión | `vision.py`, `vision_rubin.py`, `curvas.py`, `datos.py`, `tu_cielo.py`, `es_cielo.py`, `agente/` |
| `backend/sothix/core/` | Lo básico que usan todos | `config.py`, `db.py`, `seguridad.py`, `fuentes.py`, `eventos.py` |
| `backend/sothix/models/` | Las {{ esquema | length }} tablas como clases (SQLAlchemy) | `tablas.py`, `esquema.py` |
| `backend/sothix/setup/` | Carga inicial y catálogos YAML | `seed.py`, `lugares.yaml`, `vocabulario.yaml`, `agujeros_negros.yaml` |
| `backend/sothix_web/` | El proyecto Django | `settings.py`, `urls.py`, `asgi.py`, `middleware.py`, `admin.py`, `models.py` (`lab_observacion`) |
| `backend/alembic/` | Migraciones de las tablas del motor | `versions/0001…0007` |
| `modelos/` (raíz) | **No es `sothix/models/`**: los modelos entrenados (`artefactos/`, fuera de git) y sus métricas (`resultados/`) | `vision_metricas.json`… |
| `frontend/src/` | La interfaz en React | `App.tsx`, `api.ts`, `pages/`, `components/` |
| `tests/` y `frontend/src/__tests__/` | Las pruebas | `test_cuentas.py`, `test_es_cielo.py`… |
| `backend/docgen/` | Genera el PDF, esta guía y la entrega; no es parte del sistema | `documento.py`, `diagramas.py`, `coherencia.py` |

### 3.4 Cómo viaja una petición (del clic a Oracle y de regreso)

**La idea:** SothiX es **cliente-servidor**. El **cliente** es la interfaz de React que corre en tu navegador (puerto 5173). El **servidor** es Django (puerto 8000). Hablan con **HTTP**: el cliente manda una **petición** a una dirección (por ejemplo `/api/v1/candidatos/5`) y el servidor contesta con **JSON** (texto con datos ordenados, como un diccionario de Python). El servidor es el único que habla con **Oracle**.

**Ejemplo 1: abrir la ficha de un candidato (una lectura, `GET`).** Recórrelo con F12 en VS Code:

| # | Dónde pasa | Qué pasa |
|---|---|---|
| 1 | `frontend/src/pages/Panel.tsx` | Das clic en un candidato; se abre la vista rápida (`components/VistaRapida.tsx`) |
| 2 | `{{ donde('frontend/src/api.ts', 'export async function obtener') }}` | `obtener("/candidatos/5")` hace `fetch` a `/api/v1/candidatos/5` |
| 3 | `{{ donde('frontend/vite.config.ts', 'proxy: { "/api"') }}` | Vite (el servidor de la interfaz) ve que empieza con `/api` y la **reenvía** al puerto 8000. A eso se le llama *proxy* |
| 4 | `{{ donde('backend/sothix_web/asgi.py', '^application') }}` | **uvicorn** (el programa que escucha el puerto 8000) le entrega la petición a Django |
| 5 | `{{ donde('backend/sothix_web/settings.py', 'SesionBaseDatos') }}` | Django pasa la petición por su *middleware* (filtros en fila); el último, `SesionBaseDatos`, deja lista una sesión con Oracle |
| 6 | `{{ donde('backend/sothix_web/urls.py', 'app.urls') }}` | `urls.py` ve que empieza con `/api/` y se la da a la API (`{{ donde('backend/sothix/api.py', '^app = SothixAPI') }}`) |
| 7 | `{{ donde('backend/sothix/routers/candidatos.py', 'def detalle') }}` | **Capa `routers/`**: Django Ninja revisa que `5` sea un número y llama a `detalle(request, cid)` |
| 8 | `{{ donde('backend/sothix_web/middleware.py', 'def bd') }}` → `{{ donde('backend/sothix/core/db.py', 'def nueva_sesion') }}` | **Capa `core/`**: `bd(request)` da la sesión con Oracle de esta petición |
| 9 | `backend/sothix/models/tablas.py` (`Candidate`, `AstroObject`, `Detection`, `Prediction`) | **Capa `models/`**: cada tabla es una clase de Python; SQLAlchemy convierte la consulta en SQL y Oracle responde filas |
| 10 | Oracle, contenedor `oracle23c`, esquema `SOTHIX` | Lee las tablas `candidate`, `astro_object`, `detection`, `prediction`… |
| 11 | de regreso en `detalle` | Arma un diccionario; Ninja lo convierte en JSON; `SesionBaseDatos` cierra la sesión (*commit* si todo salió bien) |
| 12 | `components/VistaRapida.tsx` | React recibe el JSON y dibuja la ficha. Las imágenes llegan aparte, de `routers/imagenes.py` (`recorte` y `gradcam_objeto`) |

El razonamiento que ves ya estaba guardado en `candidate.reasoning`: lo escribió antes `services/pipeline.py` (`evaluar_objeto`) llamando al agente (`services/ia/agente/motor.py`, `evaluar`).

**Ejemplo 2: preguntarle algo a SothiX (una escritura, `POST`).** Aquí sí entran `schemas/` y `services/ia/`:

| # | Dónde pasa | Qué pasa |
|---|---|---|
| 1 | `frontend/src/pages/Preguntale.tsx` | Escribes la pregunta; `enviar("/preguntar", {pregunta})` (`{{ donde('frontend/src/api.ts', 'export async function enviar') }}`) manda un `POST` con la cabecera `X-SothiX` |
| 2 | pasos 3 a 6 de arriba | Vite → uvicorn → Django → API, igual que antes |
| 3 | `{{ donde('backend/sothix/schemas/preguntale.py', 'class Pregunta') }}` | **Capa `schemas/`**: revisa la forma de lo que llegó (que `pregunta` sea texto de 1 a 500 caracteres) |
| 4 | `{{ donde('backend/sothix/routers/preguntale.py', 'def preguntar') }}` | **Capa `routers/`**: comprueba la cabecera (`utils/auth.py`, `CABECERA`) y llama al servicio |
| 5 | `{{ donde('backend/sothix/services/ia/agente/respuestas.py', 'def responder') }}` | **Capa `services/ia/`**: `interpretar` (Bayes y reglas, en `conversacion.py`) decide la intención y `responder` consulta Oracle para armar la respuesta |
| 6 | tabla `chat_turn` | Guarda la pregunta, la intención, la confianza y la traza |
| 7 | de regreso | JSON → React lo pinta como burbuja de chat, con «Ver por qué respondió así» |

**La regla de capas en una frase:** `routers/` recibe y responde, `schemas/` revisa lo que llega, `services/` (y `services/ia/`) piensa, `models/` describe las tablas, `core/` conecta con Oracle y guarda lo básico, `setup/` carga lo fijo y `utils/` ayuda a la capa HTTP. Si te preguntan «¿por qué capas?»: para poder cambiar una parte (por ejemplo, Django) sin tocar las demás.

### 3.5 Depurar con puntos de interrupción

1. Con la demo encendida, abre `backend/sothix/routers/candidatos.py`, busca `def detalle` (Ctrl+Shift+O) y pon un punto de interrupción (F9) en su primera línea.
2. F5 → **«SothiX: API con depurador»**. La tarea libera el puerto 8000 y arranca la API dentro de VS Code.
3. En el navegador, abre un candidato. VS Code se detiene: en *Variables* mira `cid`; avanza con F10 y revisa `c.reasoning`.
4. Al terminar: detén el depurador (Shift+F5) y corre la tarea **«encender solo la API»** (o `make demo` si también apagaste la interfaz).

## 4. ¿Dónde está el modelo de lenguaje? En ningún lado

SothiX **no usa ningún modelo de lenguaje** (ni ChatGPT, ni Claude, ni uno local). Se comprobó al generar esta guía: en {{ nav.llm_archivos }} archivos de código y dependencias hay **{{ nav.llm_coincidencias }}** menciones a bibliotecas o servicios de modelos de lenguaje. Compruébalo tú en la terminal:

```
grep -rniE "openai|anthropic|ollama|langchain|transformers|llama_cpp" backend/sothix frontend/src backend/pyproject.toml frontend/package.json
```

«Pregúntale a SothiX» parece conversar, pero funciona así:

| Paso | Archivo y función | Qué hace |
|---|---|---|
| 1. Normaliza | `agente/conversacion.py` → `normalizar`, `fichas` | Quita acentos y palabras vacías; parte la pregunta en palabras |
| 2. Clasifica la intención | `conversacion.py` → clase `Bayes` | Bayes ingenuo entrenado con las frases de `agente/intenciones.yaml` ({{ pct(conv.exactitud_bayes, 0) }} de acierto en {{ conv.casos }} frases de prueba) |
| 3. Aplica reglas | `conversacion.py` → `interpretar` | Reconoce un objeto, «este objeto» (contexto) u observatorio; si la confianza es menor a {{ conv.umbral }}, dice «no lo sé» |
| 4. Consulta la base | `agente/respuestas.py` → `responder` | Arma la respuesta con datos reales de Oracle y cita de dónde salen |
| 5. Guarda la traza | tabla `chat_turn` | Pregunta, intención, confianza, fuentes y pasos (consulta 13 en la sección 5) |

**¿Por qué así?** Porque usted pidió que cualquier modelo de lenguaje fuera opcional, sin internet y sin costo, y porque el núcleo debe ser explicable: cada respuesta dice por qué respondió. Si algún día se quiere uno, solo serviría para redactar mejor la respuesta que ya calculó `responder`, nunca para decidir; un modelo local pesa varios gigabytes, así que habría que autorizar la descarga.

## 5. Cómo abrir la base de datos

**Dónde está:** Oracle corre dentro de un **contenedor** de Docker llamado `oracle23c` (un contenedor es como una computadora pequeña y aislada dentro de la tuya). Escucha en el puerto {{ e.ORACLE_PORT }} de tu laptop y las tablas de SothiX están en el esquema `SOTHIX`. Antes de abrirla, Oracle tiene que estar encendido: `docker ps` debe mostrar `oracle23c` con `(healthy)` (cómo encenderlo: `Comandos_SothiX.pdf`, sección 1).

### 5.1 Los objetos que hay

| Telescopio | Objetos | Mediciones | Candidatos pendientes |
|---|---|---|---|
| ZTF | {{ d.objetos_ztf }} | {{ d.detecciones - rubin.detecciones }} | {{ nav.pendientes.get(1, 0) }} |
| Rubin | {{ rubin.objetos }} | {{ rubin.detecciones }} | {{ nav.pendientes.get(2, 0) }} |
| **Total** | **{{ d.objetos }}** | **{{ d.detecciones }}** | **{{ nav.pendientes.get(1, 0) + nav.pendientes.get(2, 0) }}** |

Las 15 consultas guiadas están en **`scripts/sql/navegacion.sql`**, comentadas en español y numeradas (los ejercicios las citan por número): cuántos objetos hay por telescopio (1), los de Rubin (2) y los de ZTF (3), los filtros (4), los candidatos (5), la traza del agente (6), lo que dijo cada modelo (7), las métricas (8), la confiabilidad de Rubin (9), las particiones (10), el plan (11), la bitácora (12), las preguntas a «Pregúntale» (13), el peso de las imágenes (14) y las revisiones humanas (15).

### 5.2 Con DBeaver, paso a paso

DBeaver es un programa para ver y consultar bases de datos con ventanas. Los datos de conexión salen de tu `.env` (las variables se llaman igual en `.env.example`):

| Campo de DBeaver | Variable del `.env` | En tu laptop |
|---|---|---|
| Host | `ORACLE_HOST` | `{{ e.ORACLE_HOST }}` |
| Port | `ORACLE_PORT` | `{{ e.ORACLE_PORT }}` |
| Database → **Service Name** | `ORACLE_SERVICE` | `{{ e.ORACLE_SERVICE }}` |
| Username | `ORACLE_READONLY_USER` | `{{ e.ORACLE_READONLY_USER }}` (solo lectura) |
| Password | `ORACLE_READONLY_PASSWORD` | la que diga tu `.env` (`grep ORACLE_READONLY_PASSWORD .env`) |

1. Abre DBeaver → **Base de datos → Nueva conexión** (o el enchufe con «+», arriba a la izquierda).
2. Elige **Oracle** y pulsa **Siguiente**. Si pide descargar el *driver* (el conector), acepta: solo la primera vez y necesita internet.
3. En la pestaña *Main*: **Connection type** = *Basic*; escribe Host y Port; en *Database* cambia **SID** por **Service Name** y escribe `{{ e.ORACLE_SERVICE }}`. Si eliges SID, no conecta.
4. Escribe el usuario y la contraseña de la tabla. Marca «Save password» solo si la laptop es tuya.
5. **Probar conexión…** Debe decir «Conectado». Si dice *IO Error* o *Connection refused*, Oracle está apagado o no está listo (`docker ps`). Si dice *ORA-01017*, el usuario o la contraseña están mal.
6. **Finalizar**. La conexión aparece en el *Navegador de bases de datos* (columna izquierda).
7. **Dónde están las tablas:** despliega la conexión → **Esquemas → SOTHIX → Tablas**. Si no ves `SOTHIX`, clic derecho en la conexión → *Editar conexión* → pestaña *Esquemas* (o *Filtros*) y quita el filtro; o búscalas en *SOTHIX_LECTOR* como sinónimos. Doble clic en una tabla → pestaña **Datos** para ver filas.
8. **Escribir SQL:** clic derecho en la conexión → **Editor SQL → Nuevo script**. Pon el cursor en una consulta y **Ctrl+Enter**; **Alt+X** corre todo el script. Escribe `sothix.` antes del nombre de la tabla (`sothix.candidate`): las tablas son del dueño (`SOTHIX`) y tú entras como el lector. (El lector también tiene sinónimos, así que sin el prefijo suele funcionar, pero con él nunca hay dudas.)
9. **El diagrama:** clic derecho sobre *SOTHIX* → **Ver diagrama** (o abre una tabla y la pestaña *Diagrama ER*). Es el mismo que el del documento: una prueba lo garantiza.
10. **Las consultas guiadas:** *Archivo → Abrir archivo…* → `scripts/sql/navegacion.sql`, elige la conexión arriba y **Alt+X** (una pestaña de resultados por consulta).
11. **Columnas JSON** (`reasoning`, `metrics`, `trace`): selecciona la celda y pulsa **F7** (panel de valor) para leerla con formato.
12. **Más atajos:** Ctrl+Espacio autocompleta tablas y columnas; F4 abre la estructura de una tabla; Ctrl+Shift+F da formato al SQL; en los resultados, clic derecho → *Exportar datos* (CSV o Excel).
13. **Prueba de seguridad:** la última línea de `navegacion.sql` es un `DELETE`. Quítale los guiones y ejecútala: debe fallar con **ORA-41900** («falta el privilegio DELETE»). Eso demuestra que el usuario es de solo lectura.

### 5.3 Desde la terminal (SQL\*Plus dentro del contenedor)

**SQL\*Plus** es la consola de texto de Oracle. Ya viene **dentro** del contenedor, así que no instalas nada: se entra con `docker exec` («ejecuta este programa dentro del contenedor»).

```
make sql                                       # consola de solo lectura, con formato (la forma fácil)
scripts/sql.sh scripts/sql/navegacion.sql      # corre las 15 consultas guiadas y muestra los resultados
```

`make sql` corre `scripts/sql.sh`: lee el usuario y la contraseña de tu `.env` (no tienes que escribirlos), entra al contenedor `oracle23c`, usa UTF-8 (los acentos salen bien) y deja columnas legibles. Si dice «El contenedor oracle23c no está encendido», enciéndelo primero.

**A mano**, sin el script (te pedirá la contraseña: la de `ORACLE_READONLY_PASSWORD` en tu `.env`; al escribirla no se ve nada, es normal):

```
docker exec -it oracle23c sqlplus {{ e.ORACLE_READONLY_USER }}@//localhost:1521/{{ e.ORACLE_SERVICE }}
```

Dentro de la consola:

| Escribe | Para |
|---|---|
| `SELECT COUNT(*) FROM sothix.astro_object;` | contar los objetos (termina cada consulta con `;`) |
| `DESC sothix.detection` | ver las columnas de una tabla |
| `SELECT table_name FROM all_tables WHERE owner = 'SOTHIX' ORDER BY 1;` | listar las tablas |
| `/` | repetir la última consulta |
| `SET PAGESIZE 50` | resultados de 50 en 50 filas |
| `COLUMN oid FORMAT A20` | ancho de una columna |
| `EXIT` | salir |

### 5.4 Ocho consultas útiles (probadas en esta base)

Cópialas en DBeaver o en `make sql`. Todas son de solo lectura.

```
-- 1. Cuántos objetos hay por telescopio
SELECT s.name AS survey, COUNT(*) AS objetos
FROM sothix.astro_object o JOIN sothix.survey s ON s.id = o.survey_id
GROUP BY s.name;

-- 2. Los 10 candidatos pendientes más prometedores (lo que muestra «Supernovas»)
SELECT o.oid, ROUND(c.priority, 3) AS prioridad, ROUND(c.p_real, 3) AS p_real
FROM sothix.candidate c JOIN sothix.astro_object o ON o.id = c.object_id
WHERE c.status = 'pendiente' ORDER BY c.priority DESC FETCH FIRST 10 ROWS ONLY;

-- 3. La curva de luz del primer candidato: fecha (MJD), filtro y brillo
SELECT ROUND(d.mjd, 3) AS mjd, b.name AS filtro, ROUND(d.mag, 2) AS mag
FROM sothix.detection d JOIN sothix.band b ON b.id = d.band_id
JOIN sothix.astro_object o ON o.id = d.object_id
WHERE o.oid = '{{ nav.top.oid }}' ORDER BY d.mjd;

-- 4. Qué dijo cada modelo de ese mismo objeto
SELECT m.name AS modelo, p.label AS etiqueta, ROUND(p.score, 3) AS puntaje
FROM sothix.prediction p JOIN sothix.ml_model m ON m.id = p.model_id
JOIN sothix.astro_object o ON o.id = p.object_id
WHERE o.oid = '{{ nav.top.oid }}';

-- 5. Los modelos entrenados y cuál es línea base (el modelo «tonto» para comparar)
SELECT name AS modelo, version, task AS tarea, is_baseline FROM sothix.ml_model ORDER BY task, name;

-- 6. El plan de la noche: qué observar, dónde y a qué hora (UTC)
SELECT ob.name AS observatorio, TO_CHAR(i.start_utc, 'YYYY-MM-DD HH24:MI') AS inicio_utc, o.oid
FROM sothix.plan_item i JOIN sothix.observation_plan pl ON pl.id = i.plan_id
JOIN sothix.observatory ob ON ob.id = pl.observatory_id
JOIN sothix.candidate c ON c.id = i.candidate_id JOIN sothix.astro_object o ON o.id = c.object_id
ORDER BY i.start_utc FETCH FIRST 10 ROWS ONLY;

-- 7. La bitácora: lo último que hizo el sistema (lo mismo que «En vivo»)
SELECT TO_CHAR(created_at, 'YYYY-MM-DD HH24:MI:SS') AS cuando_utc, kind AS tipo, SUBSTR(message, 1, 80) AS mensaje
FROM sothix.system_event ORDER BY created_at DESC FETCH FIRST 10 ROWS ONLY;

-- 8. Las últimas preguntas a «Pregúntale», con su intención y confianza
SELECT SUBSTR(question, 1, 60) AS pregunta, intent AS intencion, ROUND(confidence, 2) AS confianza
FROM sothix.chat_turn ORDER BY created_at DESC FETCH FIRST 10 ROWS ONLY;
```

Hoy la 1 da {{ d.objetos }} objetos en total y la 8 tiene {{ nav.preguntas }} preguntas guardadas. La base tiene {{ nav.tablas }} tablas: las {{ esquema | length }} del motor (las crea Alembic, que además lleva su control en `alembic_version`) y las de Django (`auth_*`, `django_*` y `lab_observacion`).

## 6. Las ocho pantallas del sistema

La interfaz tiene **ocho pantallas** (las rutas están en `frontend/src/App.tsx`):

| Pantalla | Dirección | Atajos y trucos |
|---|---|---|
| **Portada** | `/` | Una sola acción: «Mira tu cielo». Abajo, dos puertas: Supernovas y Pregúntale |
| Mira tu cielo | `/tu-cielo` | Primero el filtro **«¿es cielo?»** (`services/ia/es_cielo.py`) revisa que la foto sea del cielo; si no, lo dice y no guarda nada. Tres fotos de ejemplo; solo el resultado: resumen y 3 bloques (Momento, Arriba, Tu cielo) |
| Supernovas | `/panel` | Tab recorre la lista, Enter abre la vista rápida, Esc la cierra; abajo, «Plan de esta noche» |
| Ficha de un candidato | `/candidato/<id>` | Escribe el número directo en la barra; «♪ Escuchar la curva» (apagado por defecto) |
| Pregúntale | `/preguntale` | Enter envía; «Ver por qué respondió así» abre la traza |
| Cómo funciona | `/como-funciona` | ← → avanzan, Inicio y Fin van al primer o al último paso; abajo, «Los modelos». `/como-piensa` redirige aquí |
| Explorador del cielo | `/explorador` | Flechas mueven, + y − acercan, rueda o pellizco; círculos azules = ZTF, rombos verdes = Rubin |
| En vivo | `/vivo` | «Ingerir de ZTF» o «Ingerir de Rubin» (una vez por minuto) |

- **Tema:** el botón ☀/☾ cambia entre claro y oscuro; también `?tema=claro` u `?tema=oscuro` al final de cualquier dirección.
- **La barra solo tiene 3 entradas** (Mira tu cielo, Supernovas, Pregúntale). En **«Más»** están Cómo funciona, Explorador y En vivo, la «Guía de bienvenida» y **«Modo presentación (5 min)»** (seis pasos, empieza en «Mira tu cielo»). Se cierra con Esc.
- **Celular por internet:** `make celular` (con `make api` encendida en otra terminal) compila la interfaz, la sirve con `vite preview` en 127.0.0.1:4173 y abre un túnel temporal de Cloudflare: imprime una dirección `https://….trycloudflare.com` y un **QR**. El túnel solo reenvía `/api/v1` (el admin `/api/admin` no sale). Cualquiera con el enlace entra mientras esté encendido; Ctrl+C lo apaga.
- **Desde el celular del profe:** en «Mira tu cielo» aparece el botón **«📷 Tomar foto con la cámara»** (en celulares). En lugar de `make web` usa **`make web-celular`**: la interfaz escucha en tu red y por **HTTPS** (el navegador del celular solo da la brújula y el GPS con conexión segura). Vite imprime la dirección *Network*, por ejemplo `https://192.168.1.20:5173`; en el celular ábrela, acepta el aviso del certificado («Avanzado → Continuar») y los permisos de ubicación y movimiento. Las llamadas a `/api` las reenvía Vite a la API de la laptop, así que la API sigue escuchando solo en 127.0.0.1. Al terminar, Ctrl+C y vuelve a `make web`. Detalle en la sección 22.6.
- **Ver cómo se ve en celular sin tener uno:** F12 → ícono de teléfono (Ctrl+Shift+M en Firefox) para ver la versión móvil sin otro aparato.
- **Si la API deja de responder** después de editar código: pasa con `--reload`, porque espera a que se cierren las conexiones y «En vivo» deja una abierta siempre. Ctrl+C en esa terminal y enciéndela otra vez. Para presentar usa `make api` (sin `--reload`).
- **La API a mano:** http://127.0.0.1:8000/api/docs → elige una ruta → **Try it out** → **Execute**. La bitácora en vivo se puede ver cruda en http://127.0.0.1:8000/api/v1/vivo/eventos?max_segundos=30.

## 7. Recorridos con capturas

### Portada
{{ cap('inicio_oscuro', '92%') }}
1. **Abre** http://127.0.0.1:5173. *Verás:* la guía de bienvenida de 3 pasos (la primera vez; se salta con «Saltar» y se reabre con «?») y **un solo botón grande: «📷 Mira tu cielo»**. *Significa:* quien llega sabe qué hacer en 5 segundos; lo técnico está en «Más».

### Panel (Supernovas)
{{ cap('panel_oscuro', '92%') }}
1. **Abre** «Supernovas» en la barra (http://127.0.0.1:5173/panel). *Verás:* los cuatro números y la lista. *Significa:* el sistema ya ordenó las alertas de ZTF y de Rubin que merecen una mirada.
2. Cada fila dice de qué telescopio viene, el **tipo de objeto en español**, si parece real, qué tan rara es su curva y su prioridad. Las etiquetas «Visión y ML» e «Inteligencia artificial» dicen qué materia hizo cada cosa.

### Ficha de un candidato
{{ cap('detalle_oscuro', '92%') }}
3. **Da clic en el primero.** «En pocas palabras» explica por qué está ahí; «Ver detalle técnico» muestra la traza con reglas, Bayes y lógica difusa. Las tres fotos están explicadas y al lado está «Dónde miró la red» (Grad-CAM). En Rubin los recortes miden 6″ de lado (en ZTF, 63″) y la curva puede tener hasta seis filtros.
4. **Marca el candidato:** «Entrar» (arriba) con la cuenta de demostración y luego «Marcar como revisado». Queda registrado quién y cuándo.

### Cómo funciona
{{ cap('como-funciona_oscuro', '92%') }}
5. **Abre «Más» → «Cómo funciona».** Son siete pasos de una alerta real. Avanza con «Siguiente», con las flechas ← → o deslizando en el celular; «Saltar al resultado» va directo al final y «Ver todos los pasos» los muestra en lista.

### Centro de control en vivo
{{ cap('vivo_oscuro', '92%') }}
Abre **«En vivo»** (o el indicador «● n/min» del menú). Verás peticiones por minuto frente al límite que el sistema se impone, esperas aplicadas (cuando ALeRCE responde 429), objetos nuevos, filas en Oracle, milisegundos por inferencia y la bitácora transmitida desde el servidor. **«Ingerir de ZTF»** o **«Ingerir de Rubin»** traen hasta 6 objetos recientes de verdad (una vez por minuto) y los analizan; el panel y el explorador se actualizan solos.

### Explorador del cielo
{{ cap('explorador_oscuro', '92%') }}
Arrastra para moverte, usa la rueda o pellizca para acercarte, y con el teclado usa flechas y + −. «Volar hasta…» lleva a un candidato y abre su ficha lateral con una imagen real del cielo. En **«El cielo de esta noche»** elige San Pedro Mártir, Cananea o «Mi ubicación»: verás el horizonte, la Luna y qué candidatos se pueden observar ahora. Casi todo lo de Rubin está muy al sur: desde México solo se ve la franja más al norte.

### Mira tu cielo
{{ cap('tucielo_oscuro', '92%') }}
Abre **«Mira tu cielo»** y sube una foto (hay tres de ejemplo en `frontend/public/ejemplos/`: de día en la CDMX, de noche en el TESH y una sin datos). Primero el filtro **«¿es cielo?»** comprueba que sea una foto del cielo (si no, lo dice y explica por qué; prueba subiendo una captura de pantalla). Si la foto no trae fecha o lugar, la página los pide. Verás solo el resultado: una línea de resumen y tres bloques, «Momento» (de día o de noche), «Arriba» (Sol, Luna, constelaciones y objetos) y «Tu cielo» (las estrellas marcadas sobre tu foto y el índice de cielo oscuro). La casilla de consentimiento guarda la observación sin la foto (sección 22).

### Pregúntale a SothiX
{{ cap('preguntale_oscuro', '92%') }}
Escribe «¿Qué miro esta noche desde Cananea?», «Enséñame los más urgentes», «¿Por qué es raro el primero?» y luego «¿y por qué este objeto es raro?» (entiende el contexto), o «Explícame qué es una supernova». Cada respuesta dice de dónde salen los datos. Fuera de su dominio responde «no lo sé».

## 8. Ejercicios por historia de usuario

Cada ejercicio parte de una historia de usuario del documento (capítulo 4) y la recorre en **el sistema**, **el código** y **la base**. Hazlos en orden: del 1 al 4 conoces el flujo principal; del 5 al 12, el resto del sistema. Las soluciones están en la sección 9.

### Ejercicio 1 · Lo más prometedor y por qué (HU-06, HU-08, HU-09)
*«Como revisor quiero ver primero lo más prometedor y entender por qué.»*
1. **Sistema:** en el Panel, anota el nombre y la prioridad del primer candidato. Ábrelo y lee «En pocas palabras» y «Ver detalle técnico».
2. **Código:** Ctrl+P → `routers/candidatos.py`, Ctrl+Shift+O → `candidatos`: ¿por qué columna ordena? Luego F12 sobre `evaluar` en `pipeline.py` para llegar al agente.
3. **Base:** consultas **5** y **6** de `navegacion.sql`.

**Lo lograste si** el nombre, la prioridad y las reglas de la traza coinciden en las tres partes.

### Ejercicio 2 · Una alerta de Rubin de punta a punta (HU-39, HU-31, HU-32)
*«Como operador quiero sumar las alertas de Rubin para no depender solo de ZTF.»*
1. **Base, antes:** corre la consulta **1** y anota cuántos objetos de Rubin hay.
2. **Sistema:** «En vivo» → **«Ingerir de Rubin»**. Mira la bitácora: petición (↗), objeto nuevo (✦), inferencia (◉) y decisión del agente (★).
3. **Código:** en `vivo.py` sigue `lanzar` → `_trabajo` → `_inferir`; en `rubin.py` mira `flujo_a_mag`: ¿qué magnitud tiene un flujo de 3631 Jy?
4. **Base, después:** consulta **1** otra vez y la **12** (bitácora).

**Lo lograste si** el número de Rubin creció y los eventos de la consulta 12 son los mismos que viste en pantalla.

### Ejercicio 3 · ¿Es real o un defecto? (HU-03, HU-25)
*«Como revisor quiero saber si una detección parece real o un defecto.»*
1. **Sistema:** en la ficha del primer candidato, mira las tres fotos y «Dónde miró la red».
2. **Código:** `vision.py` → clase `Red` (cuatro bloques de convolución) y `gradcam`; `datos.py` → `etiqueta_vision`: ¿qué es «falso» en ZTF?
3. **Base:** consulta **7** (qué dijo cada modelo del primer candidato) y **10** (cuántos casos hubo para entrenar, validar y probar).

**Lo lograste si** puedes decir qué modelo juzgó al primer candidato y con qué probabilidad.

### Ejercicio 4 · ¿Sirve la red de ZTF en otro telescopio? (HU-40)
*«Como revisor quiero saber si el detector funciona con otro telescopio.»*
1. **Sistema:** «Cómo funciona» → «Los modelos», fila **Rubin**: compara la red de ZTF sin reentrenar con la reentrenada.
2. **Código:** `vision_rubin.py` → `correr`: ¿cuántos modelos compite y con qué datos elige al ganador? En `datos.py` lee `etiqueta_vision_rubin`.
3. **Base:** consultas **8** (métricas) y **9** (confiabilidad de Rubin).

**Lo lograste si** explicas con los números de la consulta 9 por qué en Rubin «falso» se define distinto que en ZTF.

### Ejercicio 5 · La «g» de ZTF no es la «g» de Rubin (HU-02)
*«Como técnico quiero una base consistente para consultar con SQL.»*
1. **Sistema:** abre el candidato de Rubin con más mediciones (sección 9) y mira la leyenda de su curva.
2. **Código:** `models/tablas.py` → clase `Band`; `setup/seed.py` → lista `BANDS`; `backend/alembic/versions/0006_bandas_por_survey.py`.
3. **Base:** consulta **4**; en DBeaver, abre la tabla `band` y su pestaña *Diagrama ER*.

**Lo lograste si** sabes el código y la longitud de onda de la «g» de Rubin y por qué el nombre del filtro ya no es único por sí solo.

### Ejercicio 6 · Qué observar esta noche (HU-07, HU-10, HU-34)
*«Como astrónomo quiero saber qué observar esta noche y cuándo.»*
1. **Sistema:** Supernovas → «Plan de esta noche» → elige Cananea y lee cada observación. Luego «Explorador» → «El cielo de esta noche» → Cananea.
2. **Código:** `agente/planificador.py` → `voraz` y `ramificar_acotar`: ¿cuál garantiza el mejor acomodo? `cielo.py` → `noche`.
3. **Base:** consulta **11** (horas en UTC).

**Lo lograste si** la primera observación de Cananea en la consulta 11 coincide con el sistema (la pantalla muestra hora local de Cananea, UTC−7).

### Ejercicio 7 · Pregúntale… y dónde no hay un modelo de lenguaje (HU-36)
*«Como visitante quiero preguntarle al sistema con mis palabras.»*
1. **Sistema:** pregunta «¿Qué miro esta noche desde Cananea?» y abre «Ver por qué respondió así». Luego pregunta algo fuera de tema («¿quién ganó el partido?»). Al final compara «¿Qué es una supernova?» con «Explícame qué es una supernova»: ¿por qué una funciona y la otra no?
2. **Código:** `agente/intenciones.yaml` (frases de entrenamiento), `conversacion.py` → `Bayes` e `interpretar`, `respuestas.py` → `responder`.
3. **Base:** consulta **13**, y para ver la traza completa de la última pregunta:
   `SELECT JSON_QUERY(trace, '$' RETURNING CLOB PRETTY) FROM sothix.chat_turn ORDER BY id DESC FETCH FIRST 1 ROWS ONLY;`
4. **Terminal:** corre el `grep` de la sección 4.

**Lo lograste si** ves la intención y la confianza de cada pregunta, la de fútbol respondió «no lo sé» y sabes explicar la diferencia entre las dos de la supernova.

### Ejercicio 8 · Dejar constancia de una decisión (HU-27, HU-28)
*«Como astrónomo quiero dejar constancia de mi decisión.»*
1. **Sistema:** «Entrar» con la cuenta de demostración → abre un candidato → «Marcar como revisado» con un comentario.
2. **Código:** `seguridad.py` → `hash_contrasena` (scrypt) y `crear_sesion`; `routers/candidatos.py` → `revisar` (exige sesión y la cabecera `X-SothiX`: `auth=SESION`).
3. **Base:** consulta **15**; después intenta `SELECT * FROM sothix.app_user;` con el usuario de lectura.

**Lo lograste si** tu comentario aparece en la consulta 15 y la lectura de `app_user` falla con ORA-00942: las cuentas no están a la vista.

### Ejercicio 9 · Probar la API desde el navegador (HU-12)
*«Como desarrollador quiero probar la API desde el navegador.»*
1. **Sistema:** http://127.0.0.1:8000/api/docs → `GET /api/v1/candidatos` → Try it out → `limite = 3` → Execute.
2. **Código:** en `routers/candidatos.py`, Ctrl+F `@router.get("/candidatos"`: compara sus parámetros con lo que muestra la página.
3. **Base:** consulta **5**.

**Lo lograste si** los tres primeros resultados de la API, del Panel y de la consulta 5 son los mismos.

### Ejercicio 10 · Explorar la base sin poder dañarla (HU-13)
*«Como alumno quiero explorar la base sin poder dañarla.»*
1. **DBeaver:** conecta con el usuario de lectura, abre el diagrama y corre todo `navegacion.sql` con Alt+X.
2. **Consola:** `make sql` y prueba `DELETE FROM sothix.survey WHERE id = 2;`.
3. **Código:** `scripts/db_lector.sh`: ¿qué tablas quedan fuera del usuario de lectura?

**Lo lograste si** el `DELETE` falla en las dos herramientas y sabes por qué.

### Ejercicio 11 · Dónde está cada materia (HU-23)
*«Como profesor quiero ver dónde está la IA y dónde la visión y el ML.»*
1. **Sistema:** «Cómo funciona» → recorre los siete pasos con ← → y fíjate en la etiqueta de materia de cada uno.
2. **Código:** `routers/recorrido.py` → `recorrido`: cada paso declara su `materia`. Con el mapa de la sección 3.3 ubica el archivo de cada paso.

**Lo lograste si** dices qué pasos son de Visión y ML, cuáles de IA, y en qué archivo vive cada uno.

### Ejercicio 12 · Depurar el sistema en vivo (VS Code)
*«Como desarrollador quiero ver al agente pensar línea por línea.»*
1. **Código:** punto de interrupción en `agente/conversacion.py` → `interpretar` (primera línea). F5 → «API con depurador».
2. **Sistema:** en «Pregúntale», pregunta «Explícame qué es una supernova». VS Code se detiene.
3. **Depurador:** F10 línea por línea; en *Variables* mira `top` (las tres intenciones más probables según Bayes) y `conf`; F5 para continuar. Repite con «¿Qué es una supernova?» y observa cómo `conf` queda debajo de `UMBRAL`.

**Lo lograste si** la intención y la confianza que viste en el depurador son las que guardó la consulta 13.

## 9. Soluciones (con los datos del {{ hoy.strftime('%d/%m/%Y') }})

Si vuelves a priorizar (`make candidatos`) o ingieres más objetos, los números cambian: lo que debe coincidir es lo que muestra el sistema con el código y la base.

| Ejercicio | Respuesta |
|---|---|
| 1 | Primer candidato: **{{ nav.top.oid }}** ({{ nav.top.survey }}), prioridad {{ nav.top.prioridad }}. `candidatos` ordena por `Candidate.priority` de mayor a menor. {% if ejemplo %}Su traza empieza con «{{ ejemplo.razon.traza[0] | replace('|', '&#124;') }}».{% endif %} |
| 2 | 3631 Jy = 3.631 × 10¹² nJy → magnitud AB **0** (`31.4 − 2.5·log10(3.631 × 10¹²)` ≈ 0). Antes de ingerir había {{ rubin.objetos }} objetos de Rubin; deben ser más después. |
| 3 | El primer candidato lo juzgó **{{ nombre_modelo(m.rubin.principal) if nav.top.survey == 'Rubin' else nombre_modelo(m.vision.principal) }}** (consulta 7). En ZTF, «falso» = una sola detección con puntaje del telescopio menor a 0.25. |
| 4 | Compiten cinco modelos y gana el de mejor AUC en **validación** ({{ nombre_modelo(m.rubin.principal) }}: {{ '%.3f' % m.rubin.validacion[m.rubin.principal] }}). Consulta 9: los objetos de una sola detección tienen confiabilidad mínima de **{{ rubin.unica_min }}**, así que no existen «falsos» con menos de 0.25 como en ZTF; en Rubin, «falso» es una detección única que ALeRCE llama artefacto. |
| 5 | La «g» de Rubin es el código **{{ nav.rubin_g.codigo }}** con {{ nav.rubin_g.nm }} nm (la de ZTF: código 1, 480 nm). El candidato de Rubin con más mediciones es **{{ nav.rubin_curva.oid }}** ({{ nav.rubin_curva.n_det }} mediciones, filtros {{ nav.rubin_curva.bandas }}). Como los dos surveys tienen «g», la restricción única es (survey, nombre). |
| 6 | {% if nav.plan %}Primera observación en Cananea: **{{ nav.plan.oid }}** a las {{ nav.plan.utc }} UTC = **{{ nav.plan.local }}** hora de Cananea.{% else %}Esta noche no hay plan para Cananea.{% endif %} `ramificar_acotar` explora todas las combinaciones con poda y garantiza el óptimo; `voraz` es rápida pero no lo garantiza. |
| 7 | «{{ nav.frases.plan.frase }}» → `{{ nav.frases.plan.intencion }}` ({{ nav.frases.plan.conf }}; la regla R-observatorio la confirma). «{{ nav.frases.futbol.frase }}» → `{{ nav.frases.futbol.intencion }}` ({{ nav.frases.futbol.conf }}, menor al umbral {{ conv.umbral }}). «{{ nav.frases.corta.frase }}» → `{{ nav.frases.corta.intencion }}` ({{ nav.frases.corta.conf }}) y «{{ nav.frases.larga.frase }}» → `{{ nav.frases.larga.intencion }}` ({{ nav.frases.larga.conf }}): «que» aparece en las frases de casi todas las intenciones y «supernova» solo en una frase de entrenamiento, así que sin «explícame» la evidencia no alcanza el umbral y el agente prefiere decir «no lo sé». Es un límite real de Bayes ingenuo con pocas frases. El `grep` no encuentra nada ({{ nav.llm_coincidencias }} coincidencias). |
| 8 | Tu comentario aparece con su fecha en la consulta 15 (hoy hay {{ nav.revisiones }} revisiones guardadas). `app_user` da ORA-00942 («la tabla o vista no existe»): Oracle ni siquiera le dice al usuario de lectura que existe, porque `db_lector.sh` no le da permiso. |
| 9 | Los tres primeros: los mismos de la consulta 5 (el primero es {{ nav.top.oid }}). |
| 10 | El `DELETE` da ORA-41900: «falta el privilegio DELETE en "SOTHIX"."SURVEY"» (comprobado en esta base). Quedan fuera `APP_USER` y `USER_SESSION`. |
| 11 | Pasos 1–4: Visión y ML (`datos.py`, `vision.py` o `vision_rubin.py`, `curvas.py`); pasos 5–7: IA (`agente/motor.py`, `pipeline.py`, `agente/planificador.py`). |
| 12 | Con «{{ nav.frases.larga.frase }}», `top[0]` es `{{ nav.frases.larga.bayes }}` con {{ nav.frases.larga.conf }} y la respuesta sale del glosario; con la versión corta, `conf` = {{ nav.frases.corta.conf }} &lt; `UMBRAL` = {{ conv.umbral }}. La consulta 13 guarda las dos con esas confianzas. |

## 10. Guion de demostración (5 minutos, 6 pasos)

**Atajo:** «Más» → «Modo presentación (5 min)» pone en pantalla estos mismos seis pasos con cronómetro.

| Paso | Página | Qué hacer y decir |
|---|---|---|
| 1 | Mira tu cielo | Sube un ejemplo: visión por computadora cuenta estrellas, la lógica difusa da el índice de cielo oscuro y astropy calcula qué hay arriba. Si sobra tiempo, sube una captura de pantalla: «esto no parece el cielo». |
| 2 | Supernovas | «Nadie puede revisar cientos de miles de alertas por noche»: la lista ordenada y el «Plan de esta noche». |
| 3 | Cómo funciona | Pasos 1–4 Visión y ML; 5–7 Inteligencia artificial. Abajo, «Los modelos»: la red de ZTF en Rubin baja de AUC {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_ztf }} a {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_rubin }}; reentrenada, {{ '%.3f' % m.rubin.prueba[m.rubin.principal].auc_roc }}. |
| 4 | Explorador | «Volar hasta» el primer candidato y «El cielo de esta noche» desde Cananea. |
| 5 | En vivo | «Ingerir de ZTF»: peticiones reales (o alertas guardadas sin red) y el objeto nuevo en la bitácora. |
| 6 | Pregúntale | «¿Qué miro esta noche desde Cananea?» y «¿Dónde está la IA?». Cierre: un candidato no es un descubrimiento. |

## 11. Cada modelo, explicado simple

{% set v = m.vision %}{% set c = m.curvas %}{% set r = m.rubin %}
- **Red convolucional (real o falso).** Mira tres imágenes pequeñas y aprende si lo que apareció es real o un defecto de cámara. En prueba: AUC {{ '%.3f' % v.cnn.auc_roc }} (1 es perfecto, 0.5 es azar).
- **Red para Rubin.** La misma arquitectura entrenada con recortes de Rubin. La de ZTF sin reentrenar logró AUC {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_rubin }} en Rubin; reentrenada, {{ '%.3f' % r.prueba[r.principal].auc_roc }}. Es alto porque en Rubin la etiqueta «falso» sale del clasificador de ALeRCE y la red aprende a imitarlo.
- **Grad-CAM.** Pinta dónde miró la red al decidir.
- **Bosque aleatorio (curvas de luz).** Muchos árboles votan el tipo de objeto a partir de números que resumen la curva. F1 macro en prueba: {{ '%.3f' % c.principal_metricas.f1_macro }}. Solo para ZTF.
- **Isolation Forest (anomalías).** Marca como raros los objetos que se aíslan con pocos cortes; se probó con clases que nunca vio. Solo para ZTF.
- **Agente.** No es una red: sigue reglas escritas, calcula una probabilidad con Bayes y usa lógica difusa. Todo queda en una traza.

## 12. Preguntas probables del profesor

| Pregunta | Respuesta |
|---|---|
| **¿Qué arquitectura tiene?** | Cliente-servidor. El cliente es React en el navegador; el servidor es Django con Django Ninja (la API en `/api/v1`), que es el único que habla con Oracle. Se comunican por HTTP con JSON (sección 3.4). |
| ¿Cómo está organizado el backend? | En capas dentro de `backend/sothix/`: `routers/` (rutas), `schemas/` (lo que llega), `services/` y `services/ia/` (la lógica y la IA), `models/` (tablas), `core/` (conexión, configuración y seguridad), `setup/` (datos fijos) y `utils/` (ayudas HTTP). Solo `api.py`, `routers/`, `schemas/` y `utils/` conocen Django. |
| ¿Cómo lo abro en el celular? | En la misma red: `make web-celular` (HTTPS para brújula y GPS). Desde cualquier red: `make celular`, que abre un enlace temporal de Cloudflare con QR; solo sale `/api/v1`, el admin no. |
| **¿Dónde está la IA?** | En el agente y el planificador: reglas de producción con encadenamiento hacia adelante, red semántica, Bayes, lógica difusa y búsqueda con restricciones (ramificación y acotamiento). La visión y el ML son las redes, el clasificador de curvas y el detector de rarezas. |
| ¿El chat usa ChatGPT u otro modelo de lenguaje? | No. Clasifica la intención con Bayes ingenuo ({{ pct(conv.exactitud_bayes, 0) }} en frases de prueba contra {{ pct(conv.exactitud_palabras_clave, 0) }} de palabras clave), aplica reglas y consulta la base; cada respuesta cita su fuente y guarda su traza. |
| ¿Qué cambió al conectar Rubin? | Seis filtros (u a y), flujos en nanoJansky convertidos a magnitud, recortes de 31 × 31 a 0.2″ y otra definición de «falso». La red de ZTF bajó de {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_ztf }} a {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_rubin }} de AUC: hubo que reentrenarla. |
| ¿Por qué en Rubin «falso» es distinto? | Porque ninguna alerta de Rubin se dispara con confiabilidad menor a 0.5: no hay detecciones únicas con puntaje bajo. Se usó lo que ALeRCE llama artefacto, y la confiabilidad de Rubin quedó como referencia justa. |
| ¿Por qué no se clasifican las curvas de Rubin? | ALeRCE todavía no publica etiquetas de curvas para Rubin; aplicar el modelo de ZTF sin medirlo sería inventar. |
| ¿Por qué el bosque aleatorio si la logística sacó mejor F1 en prueba? | Porque el principal se elige con validación (ahí ganó el bosque: {{ '%.3f' % c.validacion.curvas_random_forest }} contra {{ '%.3f' % c.validacion.curvas_logistica }}). Elegir con la prueba sería hacer trampa. |
| ¿Lo «en vivo» es real? | Sí: cada número sale de la tabla `system_event` o de contar filas, y la transmisión lee esa tabla. Si ALeRCE no responde, se ve el error. |
| ¿Para qué el inicio de sesión? | Solo para registrar quién marcó un candidato; mirar es libre. Contraseñas con scrypt, cookie httpOnly y límite de intentos. |
| ¿Por qué Django? | Fue requisito del curso y aporta el admin, sesiones y migraciones. Las rutas usan Django Ninja, que valida y genera `/api/docs`. Hasta la versión 3 era FastAPI; el JSON quedó idéntico (sección 24). |
| ¿Por qué Oracle? | Fue un requisito suyo y la imagen ya estaba en Docker. Esquema aparte y un usuario de solo lectura. |
| ¿De dónde salen los datos? | De las APIs públicas de ALeRCE para ZTF y para Rubin. Las alertas de Rubin son públicas para todo el mundo. |
| ¿Las etiquetas son la verdad? | No: son reglas explícitas o clases de los clasificadores del broker. Los modelos son «estudiantes»; se mide cuánto las reproducen. |
| ¿Cómo evitó el sobreajuste? | Particiones por objeto con semilla fija, validación para elegir y prueba intocada; comparación contra líneas base. |
| ¿Cumple 3FN? | Sí; la sección 7 del documento da ejemplos. Con Rubin, el filtro pasó a depender del survey (migración 0006). |
| ¿Cómo sabe que el diagrama ER es igual a la base? | Se genera desde Oracle y una prueba falla si difiere. |
| ¿Reporta descubrimientos? | Nunca: solo prepara candidatos para revisión humana. |
| ¿Qué falta? | Curvas de luz de Rubin (falta que ALeRCE publique sus etiquetas), etiquetas confirmadas, calibrar supuestos con astrónomos y despliegue. |

### 12.1 Preguntas sobre los diagramas, la visión y el filtro (versión 5.0)

{% set v = m.vision %}
| Pregunta | Respuesta | Dónde está en el código |
|---|---|---|
| ¿Los diagramas de secuencia son reales o de adorno? | Reales: cada participante es una carpeta o archivo (`routers/candidatos.py`, `services/vivo.py`…) y cada `GET` o `POST` de una flecha es una ruta que existe. `make coherencia` lo comprueba contra el OpenAPI y falla si una no existe | `backend/docgen/diagramas.py` (`SECUENCIAS`) y `{{ donde('backend/docgen/coherencia.py', 'def revisar_secuencias') }}` |
| En la revisión, ¿qué tablas se tocan? | `POST /auth/entrar` verifica la contraseña contra `app_user` (scrypt) y guarda en `user_session` solo el hash del token; `POST /candidatos/{id}/revision` comprueba la sesión, inserta en `human_review` y cambia `candidate.status` | `{{ donde('backend/sothix/routers/cuentas.py', 'def entrar') }}`, `{{ donde('backend/sothix/routers/candidatos.py', 'def revisar') }}` |
| ¿Cómo es la red, capa por capa? | Tres canales de 63 × 63; cuatro bloques de convolución 3 × 3 con normalización por lotes y ReLU (16, 32, 64, 64 filtros; los tres primeros con *max pooling* 2 × 2), promedio global, Dropout 0.3 y una neurona. {{ v.historial | length }} épocas, lotes de 32, AdamW con tasa 0.002; se queda la época con mejor AUC de validación | `{{ donde('backend/sothix/services/ia/vision.py', 'class Red') }}`, `{{ donde('backend/sothix/services/ia/vision.py', 'def entrenar_red') }}` |
| ¿Qué números saca la red? | En prueba ({{ v.cnn.n }} objetos): exactitud {{ '%.3f' % v.cnn.exactitud }}, F1 {{ '%.3f' % v.cnn.f1 }}, AUC {{ '%.3f' % v.cnn.auc_roc }}; matriz [[{{ v.cnn.matriz[0][0] }}, {{ v.cnn.matriz[0][1] }}], [{{ v.cnn.matriz[1][0] }}, {{ v.cnn.matriz[1][1] }}]] (filas: falso, real). Los mismos números están en `ml_model` y en `modelos/resultados/vision_metricas.json` | Consulta 8 de `navegacion.sql`; `{{ donde('backend/sothix/services/ia/vision.py', 'def metricas') }}` |
| ¿Cómo sabe SothiX que una foto no es del cielo? | Con visión clásica, dos medidas: «cielo arriba» (al menos 0.60 de la mitad superior lisa, de color de cielo y unida al borde) y «rectas perfectas» (a lo más 0.01 de bordes exactos en tramos de 15 px, típicos de una captura). Si falla, 422 `no_es_cielo` y no se pide fecha ni se guarda nada | `{{ donde('backend/sothix/services/ia/es_cielo.py', 'def revisar') }}`; `{{ donde('backend/sothix/services/ia/tu_cielo.py', 'raise NoEsCielo') }}` |
| ¿Cómo calibraste el filtro? ¿Falla? | Con 36 fotos (21 cielos reales de Wikimedia, 11 no cielos y 4 capturas): acepta los 21 cielos y rechaza 13 de 15 no cielos. Fallan un retrato con fondo de estudio oscuro y unos monitores bajo una pared lisa (pruebas xfail); tampoco detecta la foto de una pantalla tomada con el celular | `tests/fotos/CALIBRACION.md`; `tests/test_es_cielo.py` |
| ¿Por qué no una red neuronal para el filtro? | Con 36 fotos no se entrena una red; dos medidas explicables se calibran a mano, corren en unos 100 ms sin internet y se pueden defender número por número | `{{ donde('backend/sothix/services/ia/es_cielo.py', '^MIN_CIELO_ARRIBA') }}` |

# PARTE B · DEFENDER EL CÓDIGO

## 13. Mapa completo: qué es cada carpeta y cada archivo

### 13.1 La raíz del proyecto (`~/Escritorio/Proyecto_Zothix/sothix`)

| Carpeta o archivo | Qué contiene | Para qué sirve | Si la borras |
|---|---|---|---|
| `backend/` | Todo el código en Python | El cerebro: ingesta, base de datos, modelos, agente, API | El sistema deja de existir |
| `frontend/` | La interfaz (React + TypeScript) | Lo que ve el usuario en el navegador: el cliente | No hay pantalla, pero la API sigue viva en `/api/docs` |
| `tests/` | {{ pruebas.resumen[0][2] }} pruebas de Python | Comprueban que todo funciona y no se rompe al cambiar algo | El sistema funciona igual; pierdes la red de seguridad y `make coherencia` falla porque la matriz de trazabilidad cita pruebas |
| `scripts/` | Scripts de shell y consultas SQL | Encender, apagar, crear usuarios de Oracle, consola SQL, respaldos | Tendrías que hacer a mano lo que hace `make` |
| `infra/` | Archivos de Docker Compose, los `Dockerfile` y `nginx.conf` | Describen cómo levantar Oracle (desarrollo) y la API + la interfaz en contenedores (`docker-compose.app.yml`) | Oracle ya corre en el contenedor; solo pierdes la receta |
| `modelos/` | `artefactos/` (los modelos entrenados) y `resultados/` (métricas y figuras) | **Aquí viven los «cerebros» entrenados**: `vision_cnn.pt`, `vision_rubin_cnn.pt`, `curvas_rf_iso.joblib`, `vision_rubin.joblib` | Sin `artefactos/` el agente no puede evaluar y la ingesta en vivo falla (ver sección 17); se rehace con `make entrenar` y `make rubin` |
| `datos/` | `cielo_cache/`: imágenes del cielo ya descargadas | Caché para no pedirle lo mismo a SkyView (NASA) | Se vuelven a descargar (hace falta internet) |
| `docs/` | `fuentes/` (requisitos, casos de uso, referencias en YAML), `generado/` (diagramas, capturas, métricas), `insumos/` (logos) | Material con el que se arma el PDF de la documentación | Se pierde la fuente del documento; el sistema no se entera |
| `Entrega_SothiX/` | **`Documentacion_SothiX.pdf`** (el documento final, solo vive aquí), diagramas, casos de uso, wireframes, respaldo SQL, modelos y zip del código | La carpeta que se entrega al profesor | No afecta al sistema; se rehace con `make entrega` |
| `guia_personal/` | Esta guía y `Comandos_SothiX.pdf` | Solo para ti (fuera de git) | Se rehacen con `make guia` |
| `.vscode/` | Tareas, depurador y extensiones recomendadas | Que VS Code funcione «a un clic» | Solo pierdes comodidad |
| `.env` | Contraseñas y direcciones | **Lo lee `config.py`**. Sin él nada se conecta a Oracle | La API y todos los comandos fallan al conectarse (faltan `oracle_user` y `oracle_password`); haz una copia de seguridad |
| `.env.example` | Plantilla del `.env` sin secretos | De aquí lo crea `scripts/gen_env.sh` | Solo pierdes la plantilla |
| `.git/` | El historial de cambios | Versiones y respaldo del código | Pierdes el historial (el código sigue ahí) |
| `.run/` | `api.log`, `web.log` y los pid | Registros y procesos de `make demo` | Se recrea al encender |
| `Makefile` | Los comandos `make …` | Atajos: `make demo`, `make test`, `make entrenar`… | Tendrías que escribir los comandos largos |
| `README.md`, `INSTALACION.md`, `docs/despliegue.md` | Notas del proyecto | Lectura | Nada |

Lo que **no** está en git (por `.gitignore`): `.env`, `.venv/`, `node_modules/`, `datos/`, `modelos/artefactos/`, `Entrega_SothiX/`, `guia_personal/`. Por eso los modelos entrenados **no se recuperan con git**: se vuelven a entrenar.

### 13.2 `backend/sothix/`: el código, carpeta por carpeta

| Archivo | Qué hace en una frase | Quién lo usa | Materia |
|---|---|---|---|
| `api.py` | Crea la API (`SothixAPI`) y monta los 12 routers bajo `/api/v1` | Django (`sothix_web/urls.py`) | — |
| `routers/*.py` | **Las rutas**, un archivo por tema (cuentas, candidatos, panel, imagenes, plan, modelos, recorrido, cielo, vivo, preguntale, salud, tu_cielo) | La interfaz | — |
| `schemas/*.py` | La forma de lo que llega en un POST: `Credenciales`, `Revision`, `Pregunta` | routers | — |
| `utils/auth.py` | `CABECERA` (exige `X-SothiX`) y `SESION` (exige además la cookie) | routers | — |
| `utils/hilos.py`, `utils/json.py` | `RouterEnHilos` (cada ruta en su hilo) y el JSON de fechas y números | routers | — |
| `core/config.py` | Lee `.env` y guarda las direcciones de ALeRCE, de Oracle y la ruta de los modelos | Todos | — |
| `core/db.py` | Abre la conexión a Oracle (SQLAlchemy) y entrega sesiones | Todos | — |
| `core/seguridad.py` | Contraseñas (scrypt), sesiones, límite de intentos | `routers/cuentas.py`, `utils/auth.py` | — |
| `core/fuentes.py`, `core/eventos.py` | ¿Responde la fuente externa? y la bitácora `system_event` | services | — |
| `models/tablas.py` | Define las {{ esquema | length }} tablas como clases de Python | Todo el que consulta | — |
| `models/esquema.py` | Lee el esquema **real** de Oracle (para el diagrama y el diccionario) | Documentación y pruebas | — |
| `setup/seed.py` y `setup/*.yaml` | Lo fijo: telescopios, filtros, observatorios; lugares, vocabulario y los dos agujeros negros | Ingesta, API | — |
| `services/ingest.py` | Pide datos de ALeRCE (ZTF) y los guarda (`guardar`) | `make ingest`, en vivo | — |
| `services/rubin.py` | Lo mismo para Rubin, y convierte flujos a magnitudes | `make rubin`, en vivo | — |
| `services/pipeline.py` | **Pega todo**: modelos + agente → candidatos y planes | CLI, API, en vivo | IA |
| `services/vivo.py` | El modo en vivo: hilo de ingesta, métricas y flujo de eventos | `routers/vivo.py` | — |
| `services/cielo.py`, `salud.py`, `vocabulario.py` | Imágenes del cielo y «el cielo de esta noche»; estado del sistema; textos en español | routers | — |
| `services/ia/datos.py` | Recortes a matrices, etiquetas y particiones | visión | Visión y ML |
| `services/ia/vision.py` | **La red neuronal convolucional** (`Red`), su entrenamiento y Grad-CAM | `make entrenar`, API, en vivo | Visión y ML |
| `services/ia/vision_rubin.py` | La red para Rubin: cambio de telescopio y reentrenamiento | `make rubin`, API, en vivo | Visión y ML |
| `services/ia/curvas.py` | 18 números por curva, bosque aleatorio e Isolation Forest | `make entrenar`, pipeline, en vivo | Visión y ML |
| `services/ia/tu_cielo.py` | «Mira tu cielo»: EXIF, astropy sin red, estrellas y lógica difusa | `routers/tu_cielo.py` | Ambas |
| `services/ia/es_cielo.py` | Filtro «¿es cielo?»: cielo arriba y rectas perfectas | `tu_cielo.analizar` | Visión y ML |
| `services/ia/agente/` | `motor.py` (agente), `planificador.py`, `conversacion.py`, `respuestas.py` y sus YAML | pipeline, routers | IA |
| `cli.py` | Comandos `python -m sothix.cli …` (ingest, rubin, candidatos, usuario-demo) | `Makefile` | — |

Otras carpetas del backend: **`backend/alembic/`** (migraciones: la historia de cómo se fue construyendo la base, 0001 a 0007), **`backend/docgen/`** (el programa que genera el PDF, los diagramas, esta guía y comprueba que todo cuadre; no forma parte del sistema), **`backend/.venv/`** (las librerías de Python instaladas; se recrea con `make install`) y **`backend/pyproject.toml`** (lista de dependencias).

### 13.3 `frontend/src/`: la interfaz

| Archivo o carpeta | Qué es |
|---|---|
| `main.tsx` | El punto de entrada: monta React en la página |
| `App.tsx` | El menú, el tema claro/oscuro y las **rutas** (`/` portada, `/tu-cielo`, `/panel`, `/candidato/:id`, `/explorador`, `/preguntale`, `/como-funciona`, `/vivo`; `/como-piensa` redirige a `/como-funciona`) |
| `api.ts` | **Las únicas dos funciones que hablan con tu API**: `obtener` (GET) y `enviar` (POST con la cabecera `X-SothiX`), más los tipos de los datos |
| `hooks.ts` | `useApi`: pide un dato a la API cuando se abre la pantalla y avisa si falla |
| `pages/` | Una pantalla por archivo: `Inicio` (portada), `TuCielo`, `Panel` (con «Plan de esta noche»), `Candidato`, `ComoPiensa` (página «Cómo funciona», con «Los modelos»), `Explorador`, `Preguntale`, `Vivo` |
| `components/` | Piezas reutilizables: `Modal`, `CurvaLuz`, `VistaRapida`, `Vivo` (bitácora), `Sesion`, `Sonido`, `Presentacion`, `Tema`… |
| `styles/` | Los estilos (colores, claro y oscuro) |
| `__tests__/` | {{ pruebas.resumen[1][2] }} pruebas de la interfaz (incluida una de accesibilidad con axe) |
| `vite.config.ts` (en `frontend/`) | Configura Vite y **reenvía `/api` al puerto 8000** (el «proxy») |
| `public/` | Archivos estáticos (constelaciones, logos) |
| `dist/` y `node_modules/` | Lo compilado y las librerías de Node; se recrean (`npm ci`) |

### 13.4 Las {{ esquema | length }} tablas de Oracle en una frase

| Tabla | Qué guarda |
|---|---|
{% for t in esquema %}| `{{ t }}` | {{ desc[t]['_'] }} |
{% endfor %}
(Todas se pueden ver en DBeaver y están dibujadas en el diagrama entidad-relación del documento.)

## 14. De ALeRCE a tu pantalla: cómo se alimenta y cómo consume

Esta es **la pregunta que más te van a hacer**. Aprende el recorrido completo; después viene el detalle.

### 14.1 La película completa

```
 INTERNET                          TU COMPUTADORA
 ----------------------------------------------------------------------
 ALeRCE ZTF   --JSON, FITS-->  ingest.py ---+
 ALeRCE Rubin --JSON, FITS-->  rubin.py  ---+--> ORACLE ({{ esquema | length }} tablas)
                                                  |
                   datos.py --> vision.py, curvas.py     (ENTRENAR)
                                  guardan: modelos/artefactos/
                                                  |
              pipeline.py + agente/motor.py  --> tabla candidate
              agente/planificador.py         --> tablas del plan
                                                  |
              routers/ (Django, :8000) --JSON--> React (:5173)
                                                  |
 SkyView (NASA) --foto--> cielo.py (caché)        v
                                              TU NAVEGADOR
```

1. **Se alimenta** (una vez, o cuando quieras más): `make ingest` y `make rubin` llaman a ALeRCE y llenan Oracle.
2. **Aprende**: `make entrenar` y `make rubin` leen de Oracle y entrenan los modelos; guardan los pesos en `modelos/artefactos/`.
3. **Decide**: `make candidatos` (o el modo en vivo) usa los modelos y el agente para llenar `candidate` y los planes.
4. **Sirve**: la API lee esas tablas y responde en JSON. La interfaz pide esos JSON y los dibuja.

### 14.2 Las APIs de afuera que SothiX consume

| API | Dirección base | Rutas que usa | Dónde está en el código | Para qué |
|---|---|---|---|---|
| ALeRCE · ZTF | `https://api.alerce.online/ztf/v1` | `/objects/` (lista con filtros), `/objects/{oid}/detections` (mediciones), `/objects/{oid}/probabilities` (clasificaciones del broker) | clase `Alerce` en `{{ donde('backend/sothix/services/ingest.py', 'class Alerce') }}` | Objetos, curvas de luz y clases |
| ALeRCE · recortes ZTF | `https://avro.alerce.online/get_stamp` | parámetros `oid`, `candid`, `type` (ciencia, plantilla, diferencia), `format=fits` | método `stamp` de `Alerce` | Las tres imágenes de cada alerta |
| ALeRCE · Rubin (LSST) | `https://api-lsst.alerce.online` | `/object_api/list_objects`, `/lightcurve_api/detections`, `/probability_api/probability`, `/stamps_api/stamp` | clase `AlerceRubin` en `{{ donde('backend/sothix/services/rubin.py', 'class AlerceRubin') }}` (hereda de `Alerce`) | Lo mismo, para Rubin |
| SkyView (NASA) | `https://skyview.gsfc.nasa.gov/current/cgi/runquery.pl` | imagen DSS2 por coordenadas | función `imagen` en `{{ donde('backend/sothix/services/cielo.py', 'def imagen') }}` | La foto real del cielo de cada candidato (con caché y una consulta por segundo) |

Las direcciones están **en un solo lugar**: `{{ donde('backend/sothix/core/config.py', 'alerce_base_url') }}`. Todas son **públicas y sin llave**. Para verlo tú mismo:

```
grep -n -E "alerce|skyview" backend/sothix/core/config.py backend/sothix/services/cielo.py
```

### 14.3 Cómo hace una petición a ALeRCE (la función `Alerce.get`)

Está en `{{ donde('backend/sothix/services/ingest.py', 'def get') }}`. Es la única puerta de salida a internet de la ingesta:

1. Crea **un cliente HTTP** (`httpx.Client`) con un `User-Agent` que se identifica como proyecto escolar.
2. **Espera 0.15 s** antes de cada petición (`ALERCE_PAUSE_SECONDS`) para no saturar al servicio.
3. Hace `GET` a la dirección base + la ruta, con los parámetros (`params`).
4. Anota el resultado en la tabla `system_event` con `registrar(...)`: de ahí sale lo que ves en «En vivo».
5. Si el servicio responde **429** («calma») o **5xx** (falla suya), **espera cada vez más** (3, 6, 12… hasta 90 s) y reintenta, hasta 7 veces. Si es un error de red, espera 2ⁿ segundos.
6. Si todo sale bien, devuelve el JSON (`r.json()`) convertido a diccionarios y listas de Python.

Para ir más rápido, `ingest()` usa **4 hilos** (`ThreadPoolExecutor`, `ALERCE_MAX_CONCURRENCY`), es decir, hasta cuatro objetos a la vez. Un **hilo** es una tarea que corre en paralelo dentro del mismo programa.

### 14.4 Qué se guarda y dónde (`guardar` en services/ingest.py y en services/rubin.py)

Por cada objeto que baja ALeRCE, el código crea filas en cuatro tablas:

| Tabla | Qué entra | Ejemplo |
|---|---|---|
| `astro_object` | El objeto: identificador (`oid`), posición (ascensión recta y declinación), primera y última fecha, número de detecciones | `ztf18aabiuar`… |
| `detection` | **Cada medición**: fecha (MJD), magnitud, error, filtro, puntaje real/falso del telescopio | una fila por noche y filtro |
| `stamp` | Las **tres imágenes** (ciencia, plantilla, diferencia) en formato FITS comprimido (BLOB) de la detección de referencia | 3 filas por objeto |
| `broker_classification` | Lo que opina el broker: clasificador, clase, probabilidad y lugar en el ranking | «supernova, 0.93» |

Dos detalles que sirven para impresionar: **(1)** el código **no duplica**: si el `oid` ya existe, no lo vuelve a guardar (por eso `make ingest` se puede repetir). **(2)** Rubin entrega el brillo como **flujo en nanoJansky**, no como magnitud; `flujo_a_mag` en `{{ donde('backend/sothix/services/rubin.py', 'def flujo_a_mag') }}` lo convierte con **m = 31.4 − 2.5·log10(flujo)**.

**FITS** es el formato estándar de imágenes astronómicas; `datos.leer_fits` lo convierte en una matriz de números que la red puede leer.

### 14.5 Cómo se usa para entrenar

`vision.correr()` llama a `datos.cargar_vision(s)`, que lee de Oracle los objetos con recortes, arma una matriz **X de forma (N, 3, 63, 63)** (N objetos, 3 imágenes, 63×63 píxeles), pone la etiqueta **y** (1 = real, 0 = falso) con una regla explícita (`etiqueta_vision`) y reparte los objetos en 70 % entrenamiento, 15 % validación y 15 % prueba (`particion`, con semilla fija). La etiqueta es **débil**: no la puso una persona, sale de reglas sobre los datos del broker; por eso el documento nunca dice «verdad absoluta».

### 14.6 Cómo se usa «en vivo» (el botón «Ingerir de ZTF / Rubin»)

1. En la pantalla `En vivo` (`frontend/src/pages/Vivo.tsx`), el botón llama a `enviar("/vivo/ingerir?n=6&survey=...")` (POST).
2. En `routers/vivo.py`, `vivo_ingerir` (`{{ donde('backend/sothix/routers/vivo.py', 'def vivo_ingerir') }}`) llama a `vivo.lanzar`, que arranca **un hilo** (`threading.Thread`) y devuelve de inmediato. Hay un **candado** (`_lock`) y una espera de 60 s para que nadie lance dos ingestas a la vez.
3. El hilo corre `_trabajo` (`{{ donde('backend/sothix/services/vivo.py', 'def _trabajo') }}`): pide a ALeRCE los objetos de los últimos 7 días, quita los que ya están, y por cada nuevo: baja el paquete (`paquete`), lo guarda, corre `_inferir` (la red y los modelos de curvas) y `evaluar_objeto` (el agente). **Cada paso se anota en `system_event`.**
4. La interfaz abre un `EventSource("/api/v1/vivo/eventos")`: es una conexión que el servidor mantiene abierta y por la que **empuja** cada evento nuevo (esto se llama **SSE**, Server-Sent Events). La función que lo hace es `flujo_async` en `services/vivo.py`: lee la tabla `system_event` cada segundo.
5. Resultado: ves aparecer la petición (↗), el objeto nuevo (✦), la inferencia (◉) y la decisión del agente (★) **en el momento en que ocurren**, porque salen de la misma tabla.

### 14.7 Cómo consume tu interfaz a tu API

| Pieza | Qué hace |
|---|---|
| `frontend/src/api.ts` → `obtener` | Hace `fetch("/api/v1" + ruta)` y devuelve el JSON |
| `frontend/src/api.ts` → `enviar` | Igual, pero con `POST`, cuerpo JSON y la cabecera `X-SothiX: 1` |
| `frontend/src/hooks.ts` → `useApi` | Llama a `obtener` cuando la pantalla se abre y guarda el resultado en el estado de React |
| `frontend/vite.config.ts` | El **proxy**: cualquier petición que empiece con `/api` la manda a `http://127.0.0.1:8000` |
| `backend/sothix/routers/*.py` | Recibe la petición, consulta Oracle (con `bd(request)`, la sesión de la petición) y responde JSON |

Por eso en el navegador solo ves el puerto 5173: Vite recibe todo y reenvía a la API lo que empieza con `/api`. Así el navegador cree que habla con un solo servidor.

**Qué pide cada pantalla:**

| Pantalla | Rutas de la API que consume |
|---|---|
| Panel | `/resumen`, `/candidatos` |
| Ficha del candidato | `/candidatos/{id}` y las imágenes `/objetos/{oid}/recorte/{tipo}.png` y `/objetos/{oid}/gradcam.png` |
| Supernovas: plan de esta noche | `/observatorios`, `/plan/{id}` |
| Cómo funciona (recorrido y «Los modelos») | `/recorrido`, `/recorrido/{id}`, `/modelos`, `/resultados`, `/figuras/{nombre}.png` |
| Explorador | `/cielo`, `/cielo/imagen`, `/cielo/noche` |
| Mira tu cielo | `/tu-cielo` (POST), `/tu-cielo/lugares` |
| Pregúntale | `/preguntar` (POST) |
| En vivo | `/vivo`, `/vivo/ingerir` (POST), `/vivo/eventos` (flujo), `/vivo/recientes` |
| Todas | `/vocabulario` (los textos en español), `/auth/yo` y `/auth/entrar` (sesión) |

### 14.8 Cómo demostrarlo en vivo (para cuando te digan «a ver, ¿dónde están las APIs?»)

1. **La API propia (la tuya):** abre `http://127.0.0.1:8000/api/docs`. Cada fila es una ruta; en el código, cada una es una función con `@router.get(...)` o `@router.post(...)` en un archivo de `backend/sothix/routers/` (**Ctrl+Shift+T** busca la función por nombre en todo el proyecto). Prueba una: `GET /api/v1/resumen` → *Try it out* → *Execute*.
2. **Lo mismo por terminal:** `curl -s http://127.0.0.1:8000/api/v1/resumen` devuelve el JSON que usa el Panel.
3. **Mira las peticiones pasar:** `tail -f .run/api.log` muestra cada petición que el navegador le hace a tu API.
4. **La API de afuera (ALeRCE):** abre `backend/sothix/services/ingest.py`, **Ctrl+Shift+O → `get`**. Es la función que llama a internet. Si hay conexión, `curl -s "https://api.alerce.online/ztf/v1/objects/?page=1&page_size=1"` devuelve un objeto real: es exactamente lo que SothiX pide.
5. **Prueba de que lo que baja se guarda:** en DBeaver, consulta **12** de `navegacion.sql` (la bitácora) y la **1** (cuántos objetos hay).
6. **Prueba de que la interfaz usa tu API y no datos inventados:** con el navegador abierto (F12 → pestaña *Network*), recarga el Panel: verás `resumen` y `candidatos` con su respuesta.

### 14.9 Tus rutas, por grupo

| Grupo | Rutas | Qué hacen |
|---|---|---|
| Sesión | `POST /auth/entrar`, `POST /auth/salir`, `GET /auth/yo` | Iniciar y cerrar sesión; saber quién eres |
| Panel | `GET /resumen`, `GET /vocabulario`, `GET /salud` | Números del panel, textos, estado del sistema |
| Candidatos | `GET /candidatos`, `GET /candidatos/{id}`, `POST /candidatos/{id}/revision`, `POST /candidatos/regenerar` | Lista, ficha, marcar revisado y volver a priorizar |
| Imágenes | `GET /objetos/{oid}/recorte/{tipo}.png`, `GET /objetos/{oid}/gradcam.png` | Los recortes (de la base) y el mapa de atención de la red |
| Plan | `GET /observatorios`, `GET /plan/{id}` | Observatorios y el horario de la noche |
| Modelos | `GET /modelos`, `GET /resultados`, `GET /figuras/{nombre}.png` | Métricas y gráficas guardadas |
| Cómo piensa | `GET /recorrido`, `GET /recorrido/{id}` | Los siete pasos de una alerta real |
| Cielo | `GET /cielo`, `/cielo/imagen`, `/cielo/noche` | Puntos, imagen real y cielo de esta noche |
| En vivo | `GET /vivo`, `POST /vivo/ingerir`, `GET /vivo/recientes`, `GET /vivo/eventos` | Métricas, ingesta, últimos objetos y flujo de eventos |
| Mira tu cielo | `POST /tu-cielo`, `GET /tu-cielo/lugares`, `GET /tu-cielo/observaciones` | Analizar una foto (o 422 `no_es_cielo`), lugares y observaciones guardadas |
| Salud | `GET /salud`, `GET /salud/detalle` | ¿En línea o con datos locales? |
| Pregúntale | `POST /preguntar`, `GET /preguntar/evaluacion`, `GET /conversaciones/{id}` | Conversación, su exactitud y su historial |

**Diferencia GET y POST** (te la pueden preguntar): `GET` **lee** y no cambia nada (por eso es libre); `POST` **escribe** o dispara algo (marcar un candidato, ingerir, preguntar), y por eso exige la cabecera `X-SothiX` y, para marcar, una sesión iniciada.

## 15. La red neuronal convolucional (CNN)

{% set v = m.vision %}
### 15.1 ¿Dónde está?

| Qué | Dónde |
|---|---|
| **La red** (la clase `Red`) | `{{ donde('backend/sothix/services/ia/vision.py', 'class Red') }}` |
| El entrenamiento (`entrenar_red`) | `{{ donde('backend/sothix/services/ia/vision.py', 'def entrenar_red') }}` |
| Todo el proceso: entrenar, comparar, guardar (`correr`) | `{{ donde('backend/sothix/services/ia/vision.py', 'def correr') }}` |
| El mapa de atención (Grad-CAM) | `{{ donde('backend/sothix/services/ia/vision.py', 'def gradcam') }}` |
| Los pesos ya entrenados (ZTF) | `modelos/artefactos/vision_cnn.pt` |
| Cargar los pesos al usar la red | `{{ donde('backend/sothix/services/ia/vision.py', 'def cargar_red') }}` |
| La misma red para Rubin | `backend/sothix/services/ia/vision_rubin.py` y `modelos/artefactos/vision_rubin_cnn.pt` |
| Preparar las imágenes y las etiquetas | `backend/sothix/services/ia/datos.py` |
| Las métricas guardadas | `modelos/resultados/vision_metricas.json` y la tabla `ml_model` |

Para mostrarla **sin entrenar** (sirve en vivo, tarda un segundo):

```
cd backend && PYTHONPATH=. .venv/bin/python -c "from sothix.vision import Red; print(Red())"
```

### 15.2 La arquitectura, de entrada a salida

**Entrada:** 3 imágenes apiladas de 63 × 63 píxeles: la imagen **de ciencia** (la foto nueva), la **plantilla** (la foto de referencia) y la **diferencia** (nueva menos referencia: lo que cambió). Es como una imagen a color, pero en vez de rojo, verde y azul, los tres «colores» son esas tres fotos.

```
Entrada (ciencia, plantilla, diferencia)         3 x 63 x 63
c1  Conv 3→16   + BatchNorm + ReLU + MaxPool     16 x 31 x 31
c2  Conv 16→32  + BatchNorm + ReLU + MaxPool     32 x 15 x 15
c3  Conv 32→64  + BatchNorm + ReLU + MaxPool     64 x  7 x  7
c4  Conv 64→64  + BatchNorm + ReLU               64 x  7 x  7
Promedio global de cada mapa                     64 números
Dropout 0.3 + Linear 64→1                        1 número (logit)
Sigmoide                                         P(real), de 0 a 1
```

Tiene **60 929 parámetros** (números que se aprenden): es una red pequeña a propósito, porque hay pocos cientos de objetos y se entrena en una computadora sin tarjeta gráfica.

### 15.3 Qué hace cada pieza (explicado fácil)

| Pieza | Qué hace | Analogía |
|---|---|---|
| **Convolución** (`Conv2d`, filtros 3×3) | Desliza un filtro pequeño por la imagen y mide cuánto se parece cada zona al patrón del filtro. Los filtros se **aprenden**. | Una lupa de 3×3 que busca bordes, manchas, puntos |
| **BatchNorm** | Reajusta los números de cada capa para que no se disparen | Mantener a todos en la misma escala para aprender estable |
| **ReLU** | Deja pasar lo positivo y pone cero a lo negativo | Quedarse solo con lo que «se activó» |
| **MaxPool** (2×2) | Reduce la imagen a la mitad quedándose con el valor más fuerte de cada cuadro | Resumir: «aquí hubo algo fuerte» |
| Capas apiladas (c1→c4) | Las primeras ven cosas simples (bordes); las últimas, formas más complejas | De trazos a figuras |
| **Promedio global** | De cada mapa saca un solo número (cuánto se activó en total) | Un resumen por filtro |
| **Dropout(0.3)** | En entrenamiento apaga al azar el 30 % de las conexiones | Estudiar sin depender de un solo apunte: evita memorizar |
| **Linear + sigmoide** | Combina los 64 resúmenes en un solo número entre 0 y 1 | La «opinión final»: 0.97 = casi seguro real |

**¿Por qué «convolucional»?** Porque usa convoluciones: aprovecha que lo que importa en una imagen (una mancha, un punto) es el mismo sin importar en qué lugar de la imagen esté. Una red totalmente conectada tendría que aprender cada posición por separado.

### 15.4 Cómo se entrena (`entrenar_red`, paso a paso)

1. **Datos:** `cargar_vision` entrega X (N, 3, 63, 63) y y (1 = real, 0 = falso). Hay **{{ v.n }} objetos ({{ v.reales }} reales y {{ v.falsos }} falsos)**, repartidos en {{ v.por_particion.train }} para entrenar, {{ v.por_particion.val }} para validar y {{ v.por_particion.test }} para probar (70 / 15 / 15, **por objeto**, con semilla 7 para que sea reproducible).
2. Se arman **lotes de 32** imágenes mezcladas al azar.
3. A cada lote se le aplica **aumento de datos** (`aumentar`): giro horizontal o vertical y rotación de 0, 90, 180 o 270°. Un objeto real sigue siendo real si lo giras; así la red «ve» más ejemplos.
4. La red da una probabilidad; la **pérdida** (`BCEWithLogitsLoss`) mide qué tan lejos estuvo de la etiqueta. Lleva un `pos_weight` para compensar que hay más de una clase que de otra.
5. **`loss.backward()`** calcula cuánto contribuyó cada parámetro al error (retropropagación) y el optimizador **AdamW** (tasa de aprendizaje 0.002) los ajusta un poquito.
6. Se repite **40 épocas** (40 pasadas por todos los datos). Al final de cada época se mide el **AUC en validación**.
7. Se **guarda el mejor estado** (el de mayor AUC de validación, no el de la última época). Eso evita quedarse con una red sobreentrenada.
8. `correr()` guarda los pesos con `torch.save(...)` en `modelos/artefactos/vision_cnn.pt`, escribe las métricas y registra el modelo en la tabla `ml_model`.

**Se ejecuta con `make entrenar`** (es `python -m sothix.vision`). En una computadora sin GPU entrena en menos de un minuto (así lo dice el apartado de decisiones de diseño del documento).

### 15.5 Cómo sabes que sirve (evaluación)

- Se comparan **tres modelos**: una regla (usar el puntaje real/falso del telescopio), una **regresión logística** sobre píxeles, y la **CNN**. Si la CNN no ganara a los modelos simples, no valdría la pena.
- El principal **se elige con la validación**, nunca con la prueba (hacerlo sería «hacer trampa»); la prueba solo se reporta. Elegido: **{{ nombre_modelo(v.principal) }}**.
- Resultado en la **prueba** ({{ v.cnn.n }} casos que la red nunca vio): CNN con **AUC {{ '%.3f' % v.cnn.auc_roc }}** y exactitud {{ pct(v.cnn.exactitud, 0) }}; la logística, AUC {{ '%.3f' % v.base_logistica.auc_roc }}.
- **AUC** es la probabilidad de que la red le dé más puntaje a un objeto real que a uno falso escogidos al azar: 1 es perfecto; 0.5, adivinar.
- **Matriz de confusión:** aciertos y errores de cada tipo (en `v.cnn.matriz`); la figura está en el documento.

### 15.6 Grad-CAM: «¿dónde miró la red?»

`gradcam` (`{{ donde('backend/sothix/services/ia/vision.py', 'def gradcam') }}`) toma la salida de la última capa convolucional (c4) y calcula con el gradiente **qué zonas de la imagen más empujaron la decisión hacia «real»**. Las pinta con colores (más claro = más atención). Sirve para **explicar** la red: si mira la mancha central, es buena señal; si mira una esquina, desconfía. La ruta de la API es `GET /api/v1/objetos/{oid}/gradcam.png` y la ficha del candidato la muestra.

### 15.7 Cómo se usa después de entrenada

| Momento | Quién la usa | Cómo |
|---|---|---|
| Al crear candidatos | `make candidatos` | Lee de la tabla `prediction` las probabilidades que ya se guardaron al entrenar |
| Ingesta en vivo (ZTF) | `vivo._inferir` | `cargar_red()` (una vez por proceso) → `torch.sigmoid(red(imagen))` → guarda la probabilidad en `prediction` |
| Ingesta en vivo (Rubin) | `vivo._inferir` | `vision_rubin.p_real(x)` con su propia red |
| La ficha del candidato | `api.gradcam_objeto` | Carga la red y calcula Grad-CAM al momento |

### 15.8 Y para Rubin: el «cambio de dominio»

Rubin es **otro telescopio**: otros píxeles (0.2″ en vez de 1″), recortes de 31×31 y otra definición de «falso». La red de ZTF, sin tocar, bajó de **AUC {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_ztf }} a {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_rubin }}**: eso es el *cambio de dominio*. Por eso `vision_rubin.py` compara cinco candidatos (regla, logística, red de ZTF sin tocar, red entrenada desde cero con Rubin y red de ZTF **ajustada** con datos de Rubin, o *transferencia de aprendizaje*) y elige con validación.

### 15.9 Los otros modelos de aprendizaje automático

| Modelo | Dónde | Qué hace | Detalle |
|---|---|---|---|
| **Bosque aleatorio** (curvas de luz) | `curvas.py`, `correr` | Clasifica el tipo de objeto (supernova, estrella variable, cuásar…) | 400 árboles; cada árbol vota |
| **18 variables** de la curva | `curvas.py`, `caracteristicas` | Resumen numérico de la curva: amplitud, asimetría, pendiente, periodo (Lomb-Scargle), color g–r… | Lista `NOMBRES` |
| **Isolation Forest** (rarezas) | `curvas.py`, `correr` | Da un puntaje de qué tan «aislable», o sea rara, es una curva | 300 árboles; se probó con clases que nunca vio |
| **Regresión logística** | `vision.py`, `curvas.py` | **Modelo base** de comparación | Simple y rápido |
| **Bayes ingenuo** (conversación) | `agente/conversacion.py`, clase `Bayes` | Adivina la intención de una pregunta | Implementado a mano (sin librería) |

Todos se guardan juntos en `modelos/artefactos/curvas_rf_iso.joblib` (`joblib` guarda objetos de Python en un archivo).

## 16. El agente y el planificador (la parte de IA)

### 16.1 Qué es un «agente» aquí

Un **agente basado en utilidad** (tema 1.7 del temario): **percibe** (recibe hechos de un objeto: probabilidad de ser real, rareza, clase, brillo, días desde la última detección, número de detecciones), **razona** (reglas + Bayes + lógica difusa) y **decide** (una prioridad). Vive en `{{ donde('backend/sothix/services/ia/agente/motor.py', 'def evaluar') }}` y su conocimiento está en `backend/sothix/services/ia/agente/base_conocimiento.yaml` (**el conocimiento está separado del código**: puedes cambiar una regla sin tocar Python).

### 16.2 Las cuatro piezas de `evaluar`

| Pieza | Qué hace | Dónde |
|---|---|---|
| **Red semántica** («es-un») | Sube de una clase (por ejemplo `SNIa`) a su familia (`Transitorio`); cada familia tiene un interés científico | `familia_de`, sección `red_semantica` del YAML |
| **Bayes** | Combina la opinión de la red neuronal y la rareza en una probabilidad: «¿vale la pena este candidato?» | `posterior_bayes` |
| **Lógica difusa** | Convierte brillo, recencia y evidencia en grados de 0 a 1 con «trapecios» | `trapecio`, sección `difusa` |
| **Reglas de producción** | «SI p_real < 0.3 ENTONCES descartar», «SI es raro Y es urgente ENTONCES bono» | sección `reglas`; encadenamiento hacia adelante en `evaluar` |

**Bayes, con números simples (inventados para ilustrar):** la probabilidad a priori de que un candidato sea interesante es 0.05. Si la red dice 0.95 de «real» y se entrenó con 60 % de reales, la razón de verosimilitud es (0.95/0.05)/(0.6/0.4) ≈ 12.7; si la rareza es alta, otra razón de 3. Las «odds» posteriores = 0.05/0.95 × 12.7 × 3 = 2.0, o sea probabilidad **0.667**. Se lee: «partiendo de que pocos candidatos valen la pena, la evidencia lo sube a dos de cada tres».

**Lógica difusa:** «brillante» no es sí o no. Con el trapecio [0, 0, 19, 21]: una magnitud de 18 es brillante en grado 1.0; una de 20, en grado 0.5; una de 21 o más, en 0. Lo mismo para «reciente» y «con evidencia». Se combinan con pesos (0.35, 0.35, 0.30).

**Encadenamiento hacia adelante:** se ordenan las reglas por prioridad y se recorren; las que se cumplen **se disparan**; una regla puede crear un hecho (por ejemplo, la bandera «raro») que activa otra (R6 pide «raro» y «urgente»). Se repite hasta que no se dispara ninguna nueva. Si una regla descarta, termina.

**La prioridad (utilidad):**

```
utilidad = raíz(posterior) x (0.5 x interés_familia + 0.5) x base_difusa + bonos de las reglas
```

> **Detalle que te pueden señalar:** la utilidad **no está acotada a 1**. Los bonos (+0.25 raro, +0.20 urgente, +0.15 combinación) se suman al final, así que un candidato muy bueno puede tener, por ejemplo, 1.02. Es una **escala para ordenar**, no un porcentaje: lo que importa es qué candidato queda arriba. La interfaz la describe con palabras (alta, media, baja).

### 16.3 Un caso real, con su traza

Así razonó el agente sobre el mejor candidato al generar esta guía (es la «traza» que guarda `candidate.reasoning` y muestra «Ver detalle técnico»):

{% if ejemplo %}{% for t in ejemplo.razon.traza %}- {{ t }}
{% endfor %}{% endif %}

### 16.4 El planificador de la noche (`agente/planificador.py`)

Es un **problema de satisfacción de restricciones con optimización**: cada candidato necesita una ranura de 20 minutos; hay restricciones (noche astronómica con el Sol a más de 18° bajo el horizonte, altura de al menos 30°, Luna a más de 30°, una observación por ranura) y se quiere **maximizar la suma de prioridades**. Las posiciones del Sol, la Luna y los objetos se calculan con **astropy**.

| Estrategia | Cómo funciona | Garantía |
|---|---|---|
| **Voraz** (`voraz`) | Cada candidato, del mejor al peor, toma la primera ranura libre donde sea visible | Rápida, pero **no** garantiza lo mejor |
| **Ramificación y acotamiento** (`ramificar_acotar`) | Búsqueda en profundidad que prueba asignaciones y **poda** las ramas que ya no pueden superar a la mejor encontrada (cota optimista) | **Garantiza el óptimo** si no se agota el límite de nodos (400 000) |

Se usa la segunda para el plan y la primera como **base de comparación**. En la última ejecución (*Voraz* y *Óptima* son la suma de prioridades que logra cada estrategia; *Nodos* es cuántas ramas exploró):

| Observatorio | Visibles | Voraz | Óptima | Nodos | ¿Óptimo? | Observaciones |
|---|---|---|---|---|---|---|
{% for p in planes %}| {{ p.obs }} | {{ p.params.visibles }} de {{ p.params.considerados }} | {{ '%.3f' % p.params.voraz }} | {{ '%.3f' % p.params.optimo }} | {{ p.params.nodos }} | {{ 'Sí' if p.params.exacto else 'No' }} | {{ p.n }} |
{% endfor %}

### 16.5 El chat «Pregúntale a SothiX» (sin modelo de lenguaje)

`agente/conversacion.py` → `interpretar` y `agente/respuestas.py` → `responder`. **Bayes ingenuo**: cuenta cuántas veces aparece cada palabra en las frases de ejemplo de cada intención (`intenciones.yaml`) y calcula `P(intención | palabras) ∝ P(intención) × Π P(palabra | intención)`, con **suavizado de Laplace** (suma 1 para que una palabra nueva no dé probabilidad cero). Si la confianza queda debajo de **0.45**, responde «no lo sé». Reglas extra reconocen un identificador de objeto (`ztf…`), un observatorio o «este objeto» (contexto de la conversación). La respuesta se arma con **consultas a Oracle** y cita sus fuentes.

## 17. ¿Qué pasa si quito…? (el interrogatorio favorito)

> **Cómo comprobarlo sin romper nada:** mueve el archivo a otro lugar en vez de borrarlo, **reinicia la API** (los modelos se cargan una sola vez por proceso, así que si no reinicias no verás el efecto) y devuélvelo al terminar:
> ```
> mv modelos/artefactos/vision_cnn.pt /tmp/    # quitar
> scripts/apagar.sh && make demo               # reiniciar y probar
> mv /tmp/vision_cnn.pt modelos/artefactos/    # devolver (y reiniciar otra vez)
> ```

### 17.1 Archivos y servicios

| Quitas | Qué pasa | Cómo se arregla |
|---|---|---|
| `.env` | `config.py` no encuentra `oracle_user` ni `oracle_password` y falla: nada se conecta a Oracle (API, ingesta, entrenamiento) | Restaurar una copia del `.env` (guárdala fuera del proyecto, por ejemplo en una memoria USB; esta guía no trae las contraseñas). `make env` crea contraseñas **nuevas** que no coincidirían con las de los usuarios que ya existen en Oracle |
| **Oracle apagado** (`docker stop oracle23c`) | La API enciende (conecta bajo demanda), pero toda ruta que consulta la base da error 500, `/api/v1/salud` falla y la interfaz avisa que no puede cargar. Siguen respondiendo las rutas que no usan la base, como `/vocabulario` | `docker start oracle23c` y esperar «healthy» |
| `modelos/artefactos/vision_cnn.pt` | `cargar_red()` falla: no hay inferencia de ZTF en vivo ni mapa de atención (Grad-CAM) de ZTF. El Panel y las fichas siguen (leen de la base) | `make entrenar` (no está en git) |
| `modelos/artefactos/curvas_rf_iso.joblib` | `contexto_agente` falla: no se pueden generar candidatos, ni evaluar objetos nuevos en vivo, ni usar «regenerar». Lo ya guardado se sigue viendo | `make entrenar` |
| `vision_rubin_cnn.pt` o `vision_rubin.joblib` | `vision_rubin.cargar()` falla: no hay inferencia ni Grad-CAM para Rubin; ZTF sigue normal | `make rubin` |
| `agente/base_conocimiento.yaml` | `cargar_base()` falla: no hay agente, ni candidatos, ni plan | Restaurar el archivo (está en git) |
| `agente/intenciones.yaml` | «Pregúntale» deja de funcionar | Restaurar (git) |
| `setup/vocabulario.yaml` | Fallan las rutas que traducen clases y frases (candidatos, ficha, definiciones) | Restaurar (git) |
| `setup/agujeros_negros.yaml` | «Mira tu cielo» ya no puede señalar M87* ni Sagitario A* | Restaurar (git) |
| `frontend/vite.config.ts` (el proxy) | Las peticiones a `/api` las contesta Vite con su página, no con JSON: todas las pantallas muestran error de carga | Restaurar (git) |
| `frontend/node_modules/` o `backend/.venv/` | La interfaz o la API no arrancan | `npm ci` o `make install` |
| `datos/cielo_cache/` | Las imágenes del cielo se vuelven a pedir a SkyView; sin internet, el explorador usa el recorte guardado del telescopio | Volver a tener internet |
| `modelos/resultados/` | La sección «Los modelos» de «Cómo funciona» pierde gráficas y parte de las métricas | `make entrenar` y `make rubin` |
| `tests/` | El sistema funciona igual; `make coherencia` y `make docs` fallan porque comprueban que las pruebas existan | Restaurar (git) |
| `Entrega_SothiX/`, `guia_personal/`, `docs/generado/` | **Nada** en el sistema; son salidas | `make entrega`, `make docs`, `make guia` |
| **Internet** | La ingesta falla con un error visible en la bitácora; **todo lo ya guardado sigue funcionando**; las imágenes ya vistas salen de la caché | Reconectar |
| **La base completa** (el volumen de Docker) | Se pierden los datos | Rehacer: `make db-init migrate db-lector ingest entrenar rubin candidatos usuario-demo`; hay un respaldo SQL en `Entrega_SothiX/4_Base_de_datos/` |

### 17.2 Piezas del código y decisiones de diseño

| Quitas o cambias | Qué pasa |
|---|---|
| **`Dropout(0.3)`** de la red | La red tiende a memorizar los pocos datos (sobreajuste): la pérdida de entrenamiento baja pero el AUC de validación mejora menos |
| **`BatchNorm`** | El entrenamiento es más lento y menos estable |
| **`aumentar`** (giros y rotaciones) | Menos variedad de ejemplos; más sobreajuste con solo unos cientos de objetos |
| **`pos_weight`** en la pérdida | La red favorece a la clase más común y falla más con la otra |
| **La semilla** (`torch.manual_seed`, `random_state`) | Cada entrenamiento da números distintos: ya no es reproducible |
| Repartir **por detección** en vez de por objeto | Fuga de datos: el mismo objeto cae en entrenamiento y en prueba y la métrica sale inflada |
| Elegir el modelo con la **prueba** en vez de la validación | Se «hace trampa»: el resultado reportado es optimista |
| Quitar la **CNN** y dejar solo la logística | Baja el AUC ({{ '%.3f' % m.vision.base_logistica.auc_roc }} contra {{ '%.3f' % m.vision.cnn.auc_roc }}) y desaparece Grad-CAM; el código ya contempla elegir el mejor con validación |
| La regla **R1** (descartar si `p_real < 0.3`) | Dejan de descartarse los que la red cree falsos y se cuelan al plan |
| `prior_interesante` de 0.05 a 0.5 | Sube la probabilidad de todos los candidatos; ya no se distingue lo realmente raro |
| `altitud_min_deg` de 30 a 60 | Menos candidatos visibles y planes más cortos |
| `UMBRAL` de la conversación a 0 | El chat contesta siempre algo, aunque no entienda |
| `time.sleep` y más hilos en la ingesta | ALeRCE responde 429; el código espera y reintenta, pero te arriesgas a que te bloqueen |
| El candado `_lock` de `vivo.py` | Se podrían lanzar dos ingestas a la vez: peticiones de más y choques al guardar el mismo objeto |
| `registrar(...)` / tabla `system_event` | La pantalla «En vivo» se queda sin bitácora ni métricas |
| `exige_cabecera` (`X-SothiX`) | Una página de otra dirección de internet podría mandar un POST a tu API usando tu sesión (ataque CSRF) |
| `Depends(usuario_actual)` en `revisar` | Cualquiera podría marcar candidatos sin iniciar sesión |
| `scrypt` y guardar la contraseña en claro | Quien lea la tabla `app_user` vería las contraseñas |
| El **usuario de solo lectura** | Explorar con el dueño permitiría borrar tablas por accidente |
| `CORSMiddleware` | En desarrollo casi no se nota (el proxy hace que parezca un solo servidor); protege si la interfaz se sirve desde otro origen |
| `seed_catalogs` (`seed.py`) | Faltan telescopios, filtros y observatorios; la ingesta falla por llaves foráneas |
| La migración `0006` (bandas por survey) | Rubin no puede guardar sus filtros: la «g» de ZTF y la de Rubin chocarían |
| El **proxy** de Vite en producción | Hay que poner otro (nginx o similar) que reenvíe `/api`; por eso `docker-compose.prod.yml` lo contempla |

## 18. Preguntas «a ver, muéstrame…» (con respuesta y dónde señalar)

### 18.1 Datos y APIs

| Pregunta | Respuesta | Dónde mostrarlo |
|---|---|---|
| **¿De dónde saca los datos? ¿Cómo trae la información de allá a aquí?** | De la **API pública de ALeRCE** (ZTF y Rubin). `ingest.py` hace peticiones HTTP `GET` con `httpx`, recibe **JSON** y recortes **FITS**, y los guarda en Oracle con SQLAlchemy | `services/ingest.py` → clase `Alerce`, función `get`; luego `guardar`. En DBeaver, consulta 1 |
| **¿Dónde están las APIs?** | Hay **dos tipos**: las que **consume** (ALeRCE ZTF, ALeRCE Rubin, SkyView) y la que **ofrece** (la tuya, en Django con Django Ninja) | Las de afuera: `config.py` (direcciones) y `ingest.py`, `rubin.py`, `cielo.py`. La tuya: `api.py` y `routers/`, y `http://127.0.0.1:8000/api/docs` |
| **¿Qué es una API REST?** | Una forma de comunicar programas por HTTP: cada recurso tiene una dirección (`/candidatos/5`) y los verbos `GET` (leer) y `POST` (escribir) dicen qué hacer; responde **JSON** | `/api/docs`, ruta `/api/v1/candidatos` |
| **¿Cómo se alimenta el sistema?** | Con `make ingest` y `make rubin` (carga inicial) y con el botón «Ingerir» (en vivo). Después se reentrena (`make entrenar`) y se priorizan candidatos (`make candidatos`) | `Makefile`; sección 14.1 de esta guía |
| **¿Qué pasa si ALeRCE se cae o te limita?** | El código espera cada vez más y reintenta (429 y 5xx), anota el aviso y, si no se recupera, muestra el error: **no inventa datos** | `Alerce.get` (ingest.py); pantalla «En vivo» |
| **¿Cómo evitas saturar a ALeRCE?** | Pausa de 0.15 s entre peticiones, 4 hilos, esperas crecientes, y en vivo máximo 10 objetos y una ingesta por minuto | `config.py` (`alerce_pause_seconds`, `alerce_max_concurrency`) y `vivo.py` (`ESPERA_ENTRE_INGESTAS_S`) |
| **¿Descargaste todo ALeRCE?** | No: una **muestra** (hoy {{ d.objetos }} objetos), suficiente para entrenar y demostrar, porque el equipo tiene poco espacio y no hay GPU | Consulta 1 |
| **¿Cómo evitas duplicados?** | `guardar` revisa si el `oid` ya existe; además `oid` es **único** en la tabla | `services/ingest.py` → `guardar`; diccionario del documento |
| **¿Qué es un recorte y qué es FITS?** | Una imagen pequeña centrada en el objeto (ciencia, plantilla y diferencia) en **FITS**, el formato estándar de la astronomía | `datos.py` → `leer_fits`, `tripleta` |
| **¿Cómo se conecta Python con Oracle?** | Con **SQLAlchemy** (ORM) y el controlador **oracledb**; la dirección se arma con `.env` | `config.py` → `database_url`; `db.py` |
| **¿Qué es un ORM y qué es una migración?** | El **ORM** convierte tablas en clases (`AstroObject`) para no escribir SQL a mano; una **migración (Alembic)** es un guion versionado que crea o cambia tablas | `models.py`; carpeta `backend/alembic/versions/` |
| **¿Cómo habla la interfaz con el backend?** | React usa `fetch` a `/api/v1/...`; Vite reenvía `/api` al puerto 8000; Django contesta JSON | `frontend/src/api.ts`, `frontend/vite.config.ts`, `api.py` |
| **¿Qué es CORS, el proxy y la cookie httpOnly?** | **CORS**: reglas del navegador para peticiones entre direcciones distintas; aquí no hace falta abrirlo porque Vite (y nginx en producción) sirven la interfaz y la API desde el mismo origen. **Proxy**: Vite reenvía `/api`. **httpOnly**: la cookie de sesión no se puede leer desde JavaScript | `vite.config.ts`, `infra/nginx.conf`, `seguridad.py` |

### 18.2 Modelos

| Pregunta | Respuesta | Dónde mostrarlo |
|---|---|---|
| **¿Dónde está la red neuronal convolucional?** | En `backend/sothix/services/ia/vision.py`, clase `Red`: cuatro bloques de convolución y una capa final. Sus pesos entrenados están en `modelos/artefactos/vision_cnn.pt` | `{{ donde('backend/sothix/services/ia/vision.py', 'class Red') }}`; sección 15 |
| **¿Qué hace cada capa?** | Convoluciones buscan patrones; BatchNorm estabiliza; ReLU deja lo positivo; MaxPool reduce; el promedio global resume; Dropout evita memorizar; Linear + sigmoide da la probabilidad | Sección 15.3 |
| **¿Cómo la entrenaste y con cuántos datos?** | Con {{ v.n }} objetos ({{ v.reales }} reales, {{ v.falsos }} falsos): 70/15/15 por objeto, lotes de 32, AdamW, 40 épocas, aumento de datos, y se queda con la época de mejor AUC en validación | `entrenar_red`; `make entrenar` |
| **¿Cómo sabes que funciona?** | Se mide en datos de **prueba** que nunca vio: AUC {{ '%.3f' % v.cnn.auc_roc }}, y se compara con modelos simples (logística {{ '%.3f' % v.base_logistica.auc_roc }}) | Pantalla «Modelos»; `modelos/resultados/vision_metricas.json` |
| **¿Por qué una CNN pequeña y no una enorme preentrenada?** | Imágenes de 63×63, pocos datos y sin GPU: la pequeña entrena en minutos, se explica con Grad-CAM y basta | Documento, decisiones de diseño |
| **¿Qué es Grad-CAM?** | Un mapa que muestra qué zona de la imagen pesó más en la decisión | Ficha de un candidato; `gradcam` |
| **¿Cómo se guardan y se cargan los modelos?** | `torch.save` guarda los pesos; `cargar_red()` los carga una vez por proceso; los modelos de scikit-learn se guardan con `joblib` | `vision.py` (`correr` y `cargar_red`); `curvas.py` |
| **¿Qué es sobreajuste y cómo lo evitaste?** | Memorizar los datos de entrenamiento. Se evitó con partición por objeto, validación para elegir, Dropout, aumento de datos, la época de mejor validación y una prueba intocada | Secciones 15.3 y 15.4 |
| **¿Qué es AUC? ¿Y F1?** | **AUC**: probabilidad de ordenar bien un par real/falso. **F1**: equilibrio entre precisión y exhaustividad; «macro» promedia clases por igual | Sección 19 |
| **¿Por qué «etiquetas débiles»?** | Porque no hay una verdad confirmada: «falso» y «real» salen de reglas sobre datos del broker. Los modelos se miden contra ellas y así se dice | `datos.py` → `etiqueta_vision` |
| **¿Qué usa para clasificar curvas y detectar rarezas?** | Bosque aleatorio (400 árboles) con 18 variables numéricas de la curva, e Isolation Forest (300 árboles) | `curvas.py` |
| **¿Funciona igual en Rubin?** | No: el cambio de telescopio bajó el AUC de {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_ztf }} a {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_rubin }}; se reentrenó | `vision_rubin.py`; «Modelos» → Rubin |

### 18.3 IA, sistema y calidad

| Pregunta | Respuesta | Dónde mostrarlo |
|---|---|---|
| **¿Por qué es un «agente»?** | Percibe hechos, razona con reglas, Bayes y lógica difusa, y decide una prioridad para maximizar su utilidad | `agente/motor.py` → `evaluar` |
| **¿Cómo calcula la prioridad?** | Raíz del posterior de Bayes × interés de la familia × base difusa + bonos de reglas. Puede pasar de 1: es una escala de orden | Sección 16.2 |
| **¿Qué es el encadenamiento hacia adelante y dónde está?** | Recorrer reglas, disparar las que se cumplen, y repetir si una crea un hecho nuevo | `evaluar`, el `while cambio` |
| **¿Cómo arma el plan de la noche?** | Ranuras de 20 min en la noche astronómica, restricciones de altura y Luna, y búsqueda por ramificación y acotamiento (con la voraz como comparación) | `agente/planificador.py` |
| **¿Cómo entiende el chat sin ChatGPT?** | Bayes ingenuo sobre frases de ejemplo, reglas para objetos y observatorios, y consulta a Oracle | `agente/conversacion.py`; sección 4 |
| **¿Qué es el modo en vivo?** | Un hilo que descarga objetos nuevos, corre los modelos y el agente, y anota cada paso en la base; la interfaz los recibe por SSE | `vivo.py`; pantalla «En vivo» |
| **¿Cómo aseguraste el sistema?** | Contraseñas con scrypt y sal, cookie httpOnly, caducidad de 8 h, límite de 5 intentos, cabecera propia en escrituras, validación con Pydantic y usuario de solo lectura | `seguridad.py`; documento 12.1 |
| **¿Cómo lo probaste?** | {{ pruebas.resumen[0][2] }} pruebas de Python (pytest) y {{ pruebas.resumen[1][2] }} de la interfaz (Vitest, con axe para accesibilidad), más una matriz de trazabilidad | `tests/`; `make test` |
| **¿Por qué Docker?** | Para tener Oracle sin instalarlo en el sistema, con un contenedor reproducible | `infra/docker-compose.yml` |
| **¿Qué lenguajes y librerías usa?** | Python (Django, Django Ninja, SQLAlchemy, oracledb, Alembic, httpx, PyTorch, scikit-learn, astropy, numpy, Pydantic, Jinja2, WeasyPrint) y TypeScript (React, Vite, React Router, Framer Motion, Vitest) | `backend/pyproject.toml`, `frontend/package.json` |
| **¿Qué limitaciones tiene?** | Etiquetas débiles, muestra pequeña y reciente, supuestos expertos sin calibrar, curvas de Rubin sin etiquetas, sin pruebas con usuarios reales | Documento, 12.3 |
| **¿Qué mejorarías?** | Etiquetas confirmadas, curvas de Rubin cuando existan, calibrar con astrónomos, despliegue con HTTPS | Documento, sección 16 |
| **¿Reporta descubrimientos?** | Nunca; un candidato es una sugerencia para revisión humana | Aviso en cada ficha |

## 19. Palabras técnicas, explicadas fácil

| Palabra | Qué es, en simple |
|---|---|
| **Alerta** | Aviso de un telescopio: «algo cambió de brillo o de lugar en esta zona del cielo» |
| **Broker** | Servicio intermediario (ALeRCE) que recibe las alertas, las organiza y las clasifica |
| **Curva de luz** | Gráfica del brillo de un objeto a lo largo del tiempo |
| **Magnitud** | Escala de brillo: **menor número = más brillante** |
| **API** | Una «ventanilla» para que un programa le pida datos a otro |
| **Endpoint / ruta** | Una dirección concreta de la API (`/api/v1/candidatos`) |
| **JSON** | Formato de texto para intercambiar datos (listas y diccionarios) |
| **HTTP, GET, POST** | El protocolo con el que el navegador habla con un servidor; GET lee, POST escribe |
| **Código 404, 422, 429, 500** | No existe; datos inválidos; demasiadas peticiones; falla del servidor |
| **ORM (SQLAlchemy)** | Traductor entre clases de Python y tablas de SQL |
| **Migración (Alembic)** | Guion versionado que construye o cambia la base |
| **Sesión de base de datos** | Una «conversación» con Oracle que se confirma (`commit`) o se deshace (`rollback`) |
| **Hilo (thread)** | Una tarea que corre en paralelo dentro del mismo programa |
| **Candado (lock)** | Impide que dos hilos hagan lo mismo a la vez |
| **SSE** | El servidor mantiene una conexión abierta y va empujando eventos al navegador |
| **Proxy** | Intermediario que reenvía peticiones (Vite reenvía `/api` a la API) |
| **CORS** | Regla del navegador sobre peticiones entre direcciones distintas |
| **Docker / contenedor** | Una caja con un programa y todo lo que necesita (Oracle) |
| **uv, venv** | Herramienta que instala las librerías de Python en un entorno aparte |
| **npm, Vite, React, TypeScript** | Instalador de librerías de JavaScript; servidor de desarrollo; librería para pantallas; JavaScript con tipos |
| **Hook (`useApi`)** | Función de React que pide datos y los guarda en el estado |
| **Tensor** | Matriz de números con varias dimensiones (aquí, 3 × 63 × 63) |
| **Época** | Una pasada completa por todos los datos de entrenamiento |
| **Pérdida (loss)** | Número que dice qué tan mal predice la red; se busca bajarlo |
| **Sobreajuste** | Memorizar el entrenamiento y fallar con datos nuevos |
| **Entrenamiento, validación, prueba** | Para aprender; para elegir; para reportar (intocada) |
| **Modelo base (baseline)** | Un modelo simple contra el que hay que ganar |
| **AUC** | 0.5 = adivinar, 1 = perfecto: qué tan bien ordena reales sobre falsos |
| **Exactitud, precisión, recall, F1** | Aciertos totales; de los que dijo «real», cuántos lo eran; de los reales, cuántos encontró; equilibrio de los dos |
| **Matriz de confusión** | Tabla de aciertos y errores de cada tipo |
| **Normalización (3FN)** | Organizar tablas para no repetir datos |
| **Llave primaria / foránea** | Identificador de una fila / enlace a otra tabla |
| **Etiqueta débil** | Etiqueta que sale de reglas, no de una persona experta |
| **Cambio de dominio** | Cuando los datos nuevos (otro telescopio) se parecen poco a los de entrenamiento |
| **Transferencia de aprendizaje** | Partir de una red ya entrenada y ajustarla con datos nuevos |
| **Regla de producción** | «SI condición ENTONCES acción» |
| **Encadenamiento hacia adelante** | Usar hechos para disparar reglas que crean hechos nuevos |
| **Bayes** | Actualizar una probabilidad inicial con evidencia |
| **Lógica difusa** | Grados de verdad entre 0 y 1 en lugar de sí o no |
| **Voraz vs. ramificación y acotamiento** | Tomar lo mejor de cada paso vs. buscar con poda hasta garantizar el óptimo |

## 20. Simulacro, frases de rescate y lista del día

### 20.1 Veinte «señala» para practicar (hazlos abriendo el código)

1. Abre el archivo que **llama a internet** para traer alertas y señala la función `get`. → `ingest.py`
2. Señala dónde está la **dirección** de la API de ALeRCE y explica por qué está ahí y no en el código. → `config.py` y `.env`
3. Señala dónde se **guarda** un objeto nuevo y qué cuatro tablas llena. → `services/ingest.py`, `guardar`
4. Señala la **red neuronal** y cuenta sus capas. → `vision.py`, `class Red`
5. Señala dónde se **entrena** y dónde se guardan los pesos. → `entrenar_red` y `correr` (`torch.save`)
6. Muestra el **archivo de pesos** en la carpeta. → `modelos/artefactos/vision_cnn.pt`
7. Señala dónde se **usa** la red cuando llega un objeto nuevo. → `vivo.py`, `_inferir`
8. Señala dónde se calcula **Grad-CAM**. → `vision.py`, `gradcam`
9. Abre las **reglas del agente** y cambia un número (por ejemplo, el umbral de R1). → `base_conocimiento.yaml`
10. Señala el **encadenamiento hacia adelante**. → `motor.py`, `evaluar`
11. Señala la fórmula de **Bayes** y explica «odds». → `motor.py`, `posterior_bayes`
12. Señala **voraz** y **ramificación y acotamiento**. → `planificador.py`
13. Abre `http://127.0.0.1:8000/api/docs` y ejecuta `GET /candidatos`.
14. Sigue un clic del Panel hasta Oracle (sección 3.4).
15. Muestra en DBeaver las tablas y el diagrama.
16. Muestra la **bitácora** («En vivo» y consulta 12).
17. Señala dónde se **protege** la escritura (`Cabecera`) y dónde se piden sesiones (`class Sesion`). → `backend/sothix/utils/auth.py`
18. Muestra las **pruebas**: abre `tests/` y corre `make test` (o una sola prueba con el matraz de VS Code).
19. Explica qué haría `make docs`, `make entrega` y `make guia`.
20. Quita (muévelo) un modelo, reinicia y muestra qué falla; devuélvelo (sección 17).

### 20.2 Frases de rescate (cuando no te acuerdes)

- «Déjeme abrir el archivo para mostrárselo» (y usa Ctrl+P, Ctrl+Shift+O o Ctrl+Shift+F). Buscar en el código **es parte de saber el código**.
- «Eso está en el archivo X, función Y; la idea es …» (aunque no recuerdes cada línea).
- «No lo tengo de memoria, pero lo veo aquí, en la tabla `candidate`, y lo comprobamos con una consulta.»
- «Esa decisión la tomé por esta razón: …» (sección 17.2 y el apartado «Decisiones de diseño» del documento te dan razones).
- Si no sabes: **«no lo sé, pero así lo comprobaría»** y muestra el procedimiento. Es mejor que inventar.

### 20.3 Sobre cómo contestar con honestidad

Si te preguntan **cómo se desarrolló**, responde con la verdad y sin nervios. Lo que sí debes poder explicar es **qué hace el sistema, por qué se tomó cada decisión y dónde está cada cosa**; esta guía existe para eso. Si usaste asistentes o herramientas para escribir el código, dilo si te lo preguntan; lo importante es que ahora puedas recorrerlo, justificarlo y probarlo.

### 20.4 Lista del día

- [ ] `docker start oracle23c` (esperar «healthy») y `make demo` (la API y la interfaz).
- [ ] Abre **VS Code** en la carpeta `sothix` y deja abiertos: `services/ingest.py`, `services/ia/vision.py`, `services/ia/agente/motor.py`, `routers/candidatos.py`.
- [ ] DBeaver conectado con el usuario de solo lectura y `navegacion.sql` abierto.
- [ ] Navegador con la interfaz y con `/api/docs` en pestañas.
- [ ] Esta guía, `Comandos_SothiX.pdf` y el documento (`Entrega_SothiX/Documentacion_SothiX.pdf`) a la mano.
- [ ] Repasa las secciones 14 y 15; son las que más preguntan. Y la 21 a la 23: son lo nuevo.
- [ ] `make precargar-cielo` hecho, una foto de ejemplo a la mano (`frontend/public/ejemplos/`) y probado el modo sin wifi.

# PARTE C · LO NUEVO DE LA VERSIÓN 4 (DJANGO, «MIRA TU CIELO» Y AUTOSUFICIENCIA)

Esta parte responde a las tres cosas que pidió el profesor: **Django**, que el sistema **se valga por sí mismo** y un **objetivo social** con algo que **la persona ingresa** a la IA y a la visión.

## 21. Django: dónde está y qué hace

### 21.1 La idea en una frase

> «La capa que atiende las peticiones HTTP es **Django**: recibe las peticiones, maneja la sesión con la base, sirve la documentación y el **admin**. Las rutas se escriben con **Django Ninja**, una extensión de Django que valida los datos y genera `/api/docs`. **El motor de IA no cambió**: Django solo lo llama.»

### 21.2 Mapa de `backend/sothix_web/` (el proyecto Django)

| Archivo | Qué hace | Señala |
|---|---|---|
| `backend/manage.py` | La puerta de Django: `migrate`, `createsuperuser`, `shell` | — |
| `sothix_web/settings.py` | Configuración: Oracle (`DATABASES`), apps instaladas, idioma es-mx, zona horaria de México, límite de 6 MB por subida | `{{ donde('backend/sothix_web/settings.py', 'DATABASES') }}` |
| `sothix_web/urls.py` | Las tres puertas: `/api/admin/`, `/api/static/` y `/api/` (la API) | `{{ donde('backend/sothix_web/urls.py', 'urlpatterns') }}` |
| `sothix_web/asgi.py` | Lo que arranca uvicorn: `sothix_web.asgi:application` | — |
| `sothix_web/middleware.py` | `SesionBaseDatos`: abre una sesión con Oracle por petición, hace *commit* si todo salió bien y *rollback* si falló | `{{ donde('backend/sothix_web/middleware.py', 'class SesionBaseDatos') }}` |
| `sothix/utils/hilos.py` | `RouterEnHilos`: cada ruta corre en su propio hilo, así una petición lenta (SkyView) no congela a las demás | `{{ donde('backend/sothix/utils/hilos.py', 'class RouterEnHilos') }}` |
| `sothix_web/models.py` | `ObservacionCielo` (tabla nueva `lab_observacion`, la crea Django) y modelos de **solo lectura** de las tablas del motor, para el admin | `{{ donde('backend/sothix_web/models.py', 'class ObservacionCielo') }}` |
| `sothix_web/admin.py` | El admin: 11 tablas, todas de solo lectura (`SoloLectura`) | `{{ donde('backend/sothix_web/admin.py', 'class SoloLectura') }}` |
| `sothix_web/migrations/` | Migraciones de Django (solo para sus tablas: `auth_*`, `django_*`, `lab_observacion`) | — |
| `sothix/api.py` y `sothix/routers/` | La API y sus rutas `/api/v1/…` (cada `@router.get` o `@router.post` es una ruta) | `{{ donde('backend/sothix/api.py', '^app = SothixAPI') }}` |
| `sothix/routers/tu_cielo.py` | Las 3 rutas de «Mira tu cielo» | `{{ donde('backend/sothix/routers/tu_cielo.py', 'def analizar_foto') }}` |

### 21.3 Un clic, ahora con Django

1. React pide `/api/v1/candidatos/5` (`frontend/src/api.ts`). Vite lo reenvía al puerto 8000.
2. **uvicorn** entrega la petición a Django (`asgi.py`). Django recorre su *middleware*; el último, `SesionBaseDatos`, prepara la sesión con Oracle.
3. `urls.py` ve que empieza con `/api/` y se la pasa a la API de Ninja.
4. Ninja valida los parámetros (si mandas `n=-1`, responde 422 sin tocar tu código) y llama a `detalle(request, cid)` en `routers/candidatos.py`.
5. La función usa `bd(request)` para leer Oracle con SQLAlchemy y devuelve un diccionario; Ninja lo convierte en JSON.

### 21.4 ¿Por qué hay dos ORM (Django y SQLAlchemy)? (te lo van a preguntar)

**Respuesta corta:** «Las 20 tablas del motor ya existían con SQLAlchemy y Alembic, con pruebas y diagramas que dependen de ellas. Reescribirlas era riesgo sin ganancia. Así que **cada quien es dueño de lo suyo**: Alembic, de las tablas del motor; Django, de sus tablas (usuarios del admin, sesiones y la tabla nueva de observaciones). Para que el admin pueda *ver* las tablas del motor, Django tiene modelos con `managed = False`: los lee, pero nunca los crea ni los cambia.»

- Por eso `make migrate` corre **dos** pasos: `alembic upgrade head` y `python manage.py migrate`.
- Alembic ignora las tablas de Django (`backend/alembic/env.py`, `include_object`) y la comprobación de esquema también (`backend/sothix/models/esquema.py`).

### 21.5 El admin de Django (para «¿dónde está tu base?»)

- Dirección: **http://127.0.0.1:8000/api/admin/**. Primero crea tu usuario: `make admin` (te pide nombre y contraseña; queda solo en tu Oracle).
- Ahí se ven candidatos, objetos, predicciones, modelos, bitácora, chat y las **observaciones ciudadanas**. Todo es de solo lectura: el admin sirve para *mirar*, no para alterar datos científicos.

## 22. «Mira tu cielo»: lo que la persona ingresa

### 22.1 La idea en una frase

> «Subes una foto del cielo tomada con tu celular. SothiX lee **cuándo y dónde** la tomaste, calcula **qué hay arriba** en ese momento y **mira la foto** para medir qué tan oscuro es tu cielo. Con tu permiso, guarda la observación —**nunca la foto**— y así se arma un mapa de contaminación lumínica de México hecho por ciudadanos.»

### 22.2 Los tres pasos (cada uno es una función de `backend/sothix/services/ia/tu_cielo.py`)

| Paso | Pregunta | Función | Técnica | Materia |
|---|---|---|---|---|
| 1 | ¿Dónde y cuándo? | `leer_metadatos` (`{{ donde('backend/sothix/services/ia/tu_cielo.py', 'def leer_metadatos') }}`) | Lee el **EXIF** de la foto con Pillow: fecha, hora, GPS y, si hay, brújula. Si faltan (WhatsApp los borra), la interfaz los pide con una lista de lugares (`lugares.yaml`) | — |
| 2 | ¿Qué hay arriba? | `calcular_cielo` (`{{ donde('backend/sothix/services/ia/tu_cielo.py', 'def calcular_cielo') }}`) | **astropy sin internet**: altura del Sol → día, crepúsculo o noche; Luna y su fase; constelaciones sobre el horizonte (`cielo_base.json`); objetos de SothiX visibles | IA (conocimiento) |
| 3 | ¿Qué tan oscuro está? | `mirar_foto` (`{{ donde('backend/sothix/services/ia/tu_cielo.py', 'def mirar_foto') }}`) e `indice_oscuridad` (`{{ donde('backend/sothix/services/ia/tu_cielo.py', 'def indice_oscuridad') }}`) | **Visión por computadora propia**: escala de grises, se resta el fondo por bloques, se buscan máximos locales (estrellas) y se mide el brillo del fondo. Luego **lógica difusa** (conjuntos `CONJ_ESTRELLAS`, `CONJ_BRILLO` y `REGLAS`) da el índice de 0 a 1 | VCML + IA |

`analizar` (`{{ donde('backend/sothix/services/ia/tu_cielo.py', 'def analizar') }}`) junta los tres pasos y contrasta: «es de noche, pero la foto es muy clara: hay contaminación lumínica».

### 22.3 Privacidad y seguridad (dilo antes de que te lo pregunten)

- La foto se analiza **en memoria** y se descarta; **nunca** se guarda. Una prueba lo comprueba (`tests/test_tu_cielo.py`).
- Solo se guarda si la persona marca la casilla de consentimiento, y el lugar se **redondea a ~1 km** (2 decimales).
- Límite de 5 MB, solo JPEG, PNG o WEBP (415 si no), y exige la cabecera `X-SothiX` como las demás escrituras.
- La tabla es `lab_observacion`; se ve en el admin y en `GET /api/v1/tu-cielo/observaciones`.

### 22.4 Límites honestos (están escritos en la pantalla)

No identifica cada estrella de la foto: dice qué hay **en esa zona del cielo**. Los cuásares y agujeros negros «están ahí aunque tu cámara no los vea». Un celular de noche con poca luz puede subestimar las estrellas.

### 22.5 Objetivo social: ciencia ciudadana en México

- **El problema:** la contaminación lumínica crece y casi nadie la mide fuera de los observatorios.
- **Lo que aporta SothiX:** cualquier persona —una escuela, un grupo de astronomía, alguien con su celular— mide su cielo y suma un dato. Funciona **sin internet**, así que sirve en escuelas rurales.
- **Si te preguntan por los ODS:** se relaciona con el 4 (educación de calidad) y el 11 (ciudades y comunidades sostenibles). El documento trae el objetivo social en la introducción, con fuentes (Falchi 2016, Globe at Night).

### 22.6 Brújula, giroscopio y GPS del celular

**La idea:** al tocar «📷 Tomar foto con la cámara», la página enciende los sensores del celular y muestra en vivo hacia dónde apuntas («🧭 312° (noroeste) · 35° sobre el horizonte · 📍 GPS ±12 m»). En el momento de tomar la foto guarda esa lectura y la manda junto con la foto: **rumbo, latitud, longitud y hora**. Así SothiX marca «· en tu foto» las constelaciones y objetos que estaban justo en esa dirección, aunque la foto no traiga EXIF.

**Explícalo en un minuto:** «El celular da tres ángulos: alfa (giro como brújula), beta (inclinación adelante-atrás) y gama (de lado). Con una matriz de rotación R = Rz(alfa)·Rx(beta)·Ry(gama) paso la dirección de la cámara de atrás, que en el celular es (0, 0, −1), al marco de la Tierra (este, norte, arriba). Con `atan2(este, norte)` sale el rumbo y con `asin(arriba)` la altura. El servidor compara ese rumbo con el azimut de cada constelación, calculado con astropy: si la diferencia es menor que la mitad del campo de visión de la cámara, está en tu foto.»

| Pieza | Dónde | Qué hace |
|---|---|---|
| La matemática | `{{ donde('frontend/src/sensores.ts', 'export function rumboCamara') }}` | Ángulos → rumbo y altura de la cámara (función pura, con prueba) |
| Los sensores | `{{ donde('frontend/src/sensores.ts', 'export function useSensores') }}` | Pide permisos al tocar el botón; escucha la brújula (`deviceorientationabsolute` en Android, `webkitCompassHeading` en iPhone) y el GPS (`watchPosition`) |
| El envío | `{{ donde('frontend/src/pages/TuCielo.tsx', 'Sensores del celular') }}` | Agrega `rumbo`, `lat`, `lon` y `fecha` al formulario |
| El servidor | `{{ donde('backend/sothix/services/ia/tu_cielo.py', 'rumbo_origen = round') }}` | El rumbo del celular manda sobre el del EXIF y queda `rumbo_origen = "celular"` |
| «¿Está en tu foto?» | `{{ donde('backend/sothix/services/ia/tu_cielo.py', 'def en_direccion') }}` | Diferencia angular ≤ campo/2 |
| Las pruebas | `tests/test_tu_cielo.py::test_rumbo_del_celular` y `src/__tests__/sensores.test.ts` | Rumbo 180 marca solo lo del sur; 400 → 422; celular vertical al norte → 0° |

**Por qué HTTPS:** los navegadores solo dan la ubicación y la orientación en una conexión segura (o en `localhost`). Por la red local no hay `localhost`, así que `make web-celular` usa un certificado propio (`@vitejs/plugin-basic-ssl`); por eso el celular avisa «la conexión no es privada»: es tu propio certificado y se acepta una vez.

**Límites (salen en pantalla):** la brújula falla de 10 a 20° cerca de metal o imanes (calíbrala moviendo el celular en forma de 8); sostén el celular vertical. Si no hay permisos o sensores, todo sigue igual que antes (EXIF o formulario).

**Prueba en casa (5 min):** `make api` y `make web-celular` → en el celular abre la dirección *Network* → «Mira tu cielo» → «Tomar foto» → apunta al sur → revisa que diga «Apuntaba ~180° (brújula del celular)».

## 23. ¿Y si se cae ALeRCE, los observatorios o el servidor?

### 23.1 La tabla que debes saber explicar

| Área | ¿Depende de fuera? | Qué pasa si se cae | Dónde está |
|---|---|---|---|
| **Inteligencia** (red, bosque, agente, chat) | **No.** Modelos propios entrenados aquí, en CPU. No hay ChatGPT ni APIs de IA | Nada: sigue igual | `modelos/artefactos/`, `agente/` |
| **Datos guardados** | **No.** Todo está en Oracle, dentro de Docker, en tu laptop | Nada | Oracle (`make sql`) |
| **Infraestructura** | **No.** No hay servidor en la nube. Oracle corre en Docker y, con `make docker-app`, también la API (Django) y la interfaz (nginx), con reinicio automático | Si se apaga la laptop, se vuelve a encender: `docker start oracle23c && make demo` (o `make docker-app`) | `infra/docker-compose.app.yml`, `scripts/respaldo.sh` |
| **Observatorios** (San Pedro Mártir, Guillermo Haro) | **No.** Son **solo coordenadas** para planear la noche; nunca se conecta a ellos | Nada | `backend/sothix/setup/seed.py` |
| **Imágenes del cielo** (SkyView) | Solo para fotos nuevas | Usa la caché local y, si no hay, el recorte de ciencia guardado en Oracle (`X-Fuente: recorte`) | `{{ donde('backend/sothix/services/cielo.py', 'def imagen_o_recorte') }}` |
| **Datos nuevos** (ALeRCE) | **Sí**, es la única fuente de alertas nuevas | El sistema **sigue** con lo guardado, **lo avisa** con un aviso arriba de la página y «En vivo» **reproduce** alertas guardadas con la inferencia real, marcadas «sin conexión» | `{{ donde('backend/sothix/services/vivo.py', 'def _repeticion') }}` |
| **Segunda fuente: la gente** | **No.** Foto + cálculo local + Oracle | Nada | `tu_cielo.py` |

**La frase:** «Lo externo solo sirve para **actualizar**. Si se cae, SothiX sigue funcionando, lo dice con honestidad, y además tiene una fuente que no depende de nadie: **la gente**.»

### 23.2 Las piezas

- `backend/sothix/core/fuentes.py`: `disponible` pregunta si una fuente responde (3 s como máximo) y **recuerda** la respuesta: 5 minutos si falló y 1 minuto si respondió, para no preguntar en cada clic.
- `SOTHIX_SIN_RED=1` en `.env` (o `config.sin_red`): no se consulta nada de afuera. Sirve para ensayar.
- `GET /api/v1/salud/detalle` (`backend/sothix/services/salud.py`, `detalle`): Oracle, modelos, caché, fuentes y última ingesta. Si ALeRCE no responde, `modo` = «datos locales».
- La interfaz (`frontend/src/components/EstadoLocal.tsx`) muestra «Funcionando con datos locales · última ingesta …» cuando ese es el modo.
- `make precargar-cielo` llena la caché de imágenes (con internet, una vez). `make respaldo` saca una copia de Oracle.

### 23.3 La demostración: apagar el wifi frente al profesor

1. Antes: `make precargar-cielo` (una vez, con internet) y la demo encendida.
2. Apaga el wifi (`nmcli networking off` o desde el ícono).
3. Recorre el Panel, una ficha y el Explorador: todo responde. Aparece el aviso «Funcionando con datos locales».
4. En «En vivo», pulsa «Ingerir»: se reproducen alertas guardadas marcadas «sin conexión».
5. En «Mira tu cielo», sube una foto de ejemplo: el análisis sale completo sin internet.
6. Vuelve a encender el wifi (`nmcli networking on`).

## 24. Preguntas nuevas del profesor (versión 4)

| Pregunta | Respuesta | Dónde mostrarlo |
|---|---|---|
| **¿Dónde está Django?** | En `backend/sothix_web/` (configuración, middleware, modelos, admin) y en `backend/sothix/api.py` y `routers/`, cuyas rutas se escriben con Django Ninja | Sección 21.2; `/api/admin/` y `/api/docs` |
| ¿Qué es Django Ninja? | Una extensión de Django para hacer APIs: valida los datos con tipos de Python y genera la documentación OpenAPI. Las vistas siguen siendo vistas de Django | `routers/*.py`, `app = SothixAPI(...)` |
| ¿Por qué cambiaste de FastAPI a Django? | Fue un requisito del curso. Aporta el admin para revisar la base, sesiones y migraciones propias. El motor de IA no cambió y las rutas responden el mismo JSON, así que la interfaz no se tocó | `05_arquitectura` (decisiones) |
| ¿Por qué no usas el ORM de Django para todo? | Sección 21.4: cada ORM es dueño de sus tablas; reescribir 20 tablas probadas era riesgo sin ganancia | `alembic/env.py`, `sothix_web/models.py` (`managed = False`) |
| **¿Dónde está la base de datos?** | En Oracle 23ai, dentro del contenedor Docker `oracle23c`, esquema `SOTHIX` | `docker ps`; admin; DBeaver |
| ¿Qué corre en Docker? | Oracle siempre. Con `make docker-app`, también la API (imagen `sothix-api`, Python + Django) y la interfaz (imagen `sothix-web`, nginx que sirve React y reenvía `/api`) en http://127.0.0.1:8080 | `infra/Dockerfile.api`, `infra/Dockerfile.web`, `infra/nginx.conf`; `docker ps` |
| ¿Qué es lo que ingresa el usuario a la IA? | Una foto del cielo. La visión cuenta estrellas y mide el fondo; la lógica difusa da el índice de oscuridad; astropy calcula qué hay arriba | Sección 22; página «Mira tu cielo» |
| ¿Dónde está la visión por computadora de «Mira tu cielo»? | `mirar_foto` en `tu_cielo.py`: fondo por bloques, umbral y máximos locales. Es propia, no una librería de detección | `{{ donde('backend/sothix/services/ia/tu_cielo.py', 'def mirar_foto') }}` |
| ¿Y la lógica difusa? | `indice_oscuridad`: conjuntos trapezoidales para «pocas/algunas/muchas estrellas» y «fondo oscuro/medio/claro», reglas y desdifusión por promedio ponderado. Es la misma idea que en el agente (`motor.py`, `trapecio`) | `{{ donde('backend/sothix/services/ia/tu_cielo.py', 'CONJ_ESTRELLAS') }}` |
| ¿Guardas la foto o la ubicación exacta de la gente? | No. La foto nunca se guarda y el lugar se redondea a ~1 km, solo con consentimiento | `routers/tu_cielo.py`, `_guardar` |
| **¿Y si se cae ALeRCE?** | Sección 23: sigue funcionando con lo guardado, lo avisa y reproduce alertas guardadas | Apaga el wifi |
| ¿Y si se cae el servidor? | No hay servidor externo: corre en la laptop con Docker. Si se apaga, se enciende de nuevo; hay respaldo con `make respaldo` | `Makefile` |
| ¿Cuál es el objetivo social? | Ciencia ciudadana: medir la contaminación lumínica de México con fotos de celular, sin internet, para escuelas y comunidades | Sección 22.5; el texto de arriba de «Mira tu cielo»; introducción del documento |
| ¿Por qué la portada es tan sencilla si el sistema hace tanto? | Porque quien llega solo necesita una acción: tomar una foto. Las otras siete páginas siguen ahí: dos en la barra y tres en «Más» para quien quiera ver cómo funciona por dentro | `pages/Inicio.tsx`, `MenuMas` en `App.tsx` |
| ¿Cómo sabes hacia dónde apunta el celular? | La brújula y el giroscopio dan tres ángulos; una matriz de rotación da el rumbo y la altura de la cámara de atrás. Se mandan con la foto y el servidor marca lo que cae en el campo de visión | Sección 22.6; `sensores.ts`, `rumboCamara` |
| ¿Por qué no se instala en el celular (APK) ni es una cámara en vivo tipo planetario? | Es el trabajo futuro: el sistema, abierto en el navegador del celular, ya usa los mismos sensores y funciona en cualquier celular sin instalar nada | Conclusiones del documento |
| ¿Por qué no está en internet (Vercel u otro)? | Vercel no ejecuta Docker ni Oracle, y PyTorch pesa ~780 MB, más que el límite de sus funciones. Además, subirlo a la nube lo haría depender de la nube, que es justo lo que usted preguntó («¿y si se cae?»). Corre en la laptop y en cualquier celular de la misma red | `docker ps`; `make web-celular` y el celular abre la dirección *Network* |
| ¿Cómo trabajaste? | Por frentes con requisitos y pruebas, cada uno en su rama de git y unidos al final: cada requisito tiene su componente y su prueba, y `make coherencia` comprueba que existan | `docs/fuentes/requisitos.yaml`; `git log --oneline --graph` |

### 24.1 Guion de demostración v4 (9 minutos)

| Minuto | Qué hacer y decir |
|---|---|
| 0–1 | **Portada**: «Tomas una foto del cielo y SothiX te dice qué hay arriba y qué tan oscuro está. Ese es el objetivo social: ciencia ciudadana contra la contaminación lumínica.» |
| 1–3 | **Mira tu cielo**: sube la foto de ejemplo de noche o, mejor, que el profe tome una con su celular (`make web-celular`): que vea el rumbo en vivo y las constelaciones «en tu foto»; muestra el día/noche, las constelaciones, las estrellas marcadas y el índice; explica los 3 pasos y que la foto no se guarda. |
| 3–4 | **Supernovas** (Panel) y una ficha: alertas reales de ZTF y Rubin, Grad-CAM, curva y razonamiento. |
| 4–5 | «Más» → **Cómo funciona**: dónde está cada materia. |
| 5–6 | **Admin de Django** (`/api/admin/`): la observación recién guardada y las tablas de Oracle. `/api/docs`: la API. |
| 6–8 | **Apaga el wifi**: el aviso de datos locales, el Explorador y «En vivo» reproduciendo alertas guardadas. Enciende el wifi. |
| 8–9 | Cierre: un candidato no es un descubrimiento; lo externo solo actualiza; limitaciones y trabajo futuro. |
