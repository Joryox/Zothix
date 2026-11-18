{{ logo }}

# Guía personal de SothiX

*Documento solo para usted. **Contiene contraseñas: no lo entregue.*** Versión 3.1 (con Rubin). Generada el {{ hoy.strftime('%d/%m/%Y') }} con los datos reales de la base.

**Qué hay aquí:** cómo encender todo (1), las direcciones y contraseñas (2), cómo moverte como pro en el código (3), dónde está —y dónde no— un modelo de lenguaje (4), la base de datos en DBeaver y en la consola (5), la aplicación (6 y 7), 12 ejercicios por historia de usuario con sus soluciones (8 y 9), el guion de la demostración (10) y respuestas para el profesor (11 y 12).

## 1. Encender y apagar

**Encender todo** (con Docker funcionando):

```
cd ~/Escritorio/Proyecto/sothix
docker start oracle23c        # espera ~1 minuto a que diga (healthy)
make demo                     # enciende la API (:8000) y la interfaz (:5173)
```

**Apagar:** `scripts/apagar.sh` apaga la API y la interfaz. Oracle se apaga con `docker stop oracle23c`.

**Comandos útiles:** `make sql` (consola de la base, solo lectura), `make test` (todas las pruebas), `make rubin` (más alertas de Rubin y reentrenar su red), `make candidatos` (que el agente vuelva a priorizar), `make guia` (regenerar esta guía), `scripts/regenerar.sh` (PDF, guía, entrega y comprobación de coherencia).

**Instalar desde cero en otra computadora:** `make env`, `make install`, `docker start oracle23c`, `make db-init`, `make migrate`, `make db-lector`, `make ingest`, `make entrenar`, `make rubin` (necesita la red de ZTF ya entrenada), `make candidatos`, `make usuario-demo`, `make demo`. (`make ingest` tarda unos 40 minutos porque respeta los límites de ALeRCE; `make rubin`, unos 20.)

## 2. Direcciones y credenciales

<div class="secreto">Estas contraseñas están en el archivo <code>.env</code> (fuera de git).</div>

| Qué | Dirección | Usuario | Contraseña |
|---|---|---|---|
| Interfaz (el sistema) | http://127.0.0.1:5173 | no pide | — |
| API, documentación interactiva | http://127.0.0.1:8000/api/docs | no pide | — |
| Cuenta para marcar candidatos (botón «Entrar») | http://127.0.0.1:5173 | {{ e.DEMO_USER }} | {{ e.DEMO_PASSWORD }} |
| Oracle, solo lectura (DBeaver y consola) | 127.0.0.1:1521, servicio FREEPDB1 | {{ e.ORACLE_READONLY_USER }} | {{ e.ORACLE_READONLY_PASSWORD }} |
| Oracle, dueño del esquema (lo usa la API) | 127.0.0.1:1521, servicio FREEPDB1 | {{ e.ORACLE_USER }} | {{ e.ORACLE_PASSWORD }} |

Usa siempre el usuario de **solo lectura** para explorar: no puede borrar ni cambiar nada, y tampoco ve las tablas de cuentas y sesiones.

## 3. El código como pro (VS Code)

### 3.1 Abrir el proyecto bien

Abre la carpeta del proyecto, no la de arriba: **Archivo → Abrir carpeta… → `~/Escritorio/Proyecto/sothix`** (o en una terminal: `code ~/Escritorio/Proyecto/sothix`). Así VS Code carga la configuración de `.vscode/`:

- **Tareas de un clic** (Ctrl+Shift+P → «Tasks: Run Task»): encender, apagar, consola SQL, las 15 consultas de navegación, pruebas del backend y de la interfaz, revisar estilo y regenerar la documentación.
- **Depurador** (F5): «API con depurador» arranca la API con puntos de interrupción y «pytest del archivo abierto» depura una prueba.
- **Pruebas en la barra lateral** (ícono del matraz): ve y corre las {{ pruebas.resumen[0][2] }} pruebas de Python una por una.
- **Extensiones recomendadas:** VS Code las ofrece al abrir (Python, depurador de Python, Ruff y ESLint).

### 3.2 Atajos que más vas a usar

| Atajo | Qué hace | Pruébalo con |
|---|---|---|
| Ctrl+P | Abrir un archivo por su nombre | escribe `motor` → `agente/motor.py` |
| Ctrl+Shift+O | Saltar a una función del archivo abierto | en `api.py`, escribe `detalle` |
| Ctrl+T | Buscar una función en todo el proyecto | `evaluar_objeto` |
| F12 o Ctrl+clic | Ir a la definición | sobre `evaluar(` en `pipeline.py` |
| Shift+F12 | Ver dónde se usa | sobre `registrar` en `eventos.py` |
| Alt+← / Alt+→ | Regresar o avanzar a donde estabas | después de un F12 |
| Ctrl+Shift+F | Buscar texto en todo el proyecto (ignora lo generado) | `vision_rubin` |
| Ctrl+` | Abrir la terminal | `make sql` |
| F9 / F5 | Poner un punto de interrupción / depurar | ver 3.5 |
| Ctrl+K Ctrl+0 | Plegar todo para ver la estructura | en `api.py` |

### 3.3 Mapa del código

| Capa | Archivo | Qué hace | Materia |
|---|---|---|---|
| Datos | `backend/sothix/ingest.py` | Descarga alertas de ZTF de ALeRCE (pausa, espera creciente, bitácora) | — |
| Datos | `backend/sothix/rubin.py` | Alertas de Rubin: `AlerceRubin`, `guardar`, `flujo_a_mag` (nJy → magnitud) | — |
| Datos | `backend/sothix/models.py` | Las {{ esquema | length }} tablas de Oracle (de aquí salen migraciones, diagrama y diccionario) | — |
| Datos | `backend/alembic/versions/` | Migraciones 0001–0007 (0006: filtros por survey; 0007: tarea de Rubin) | — |
| Visión | `backend/sothix/datos.py` | Recortes, etiquetas débiles (`etiqueta_vision`, `etiqueta_vision_rubin`) y particiones | VCML |
| Visión | `backend/sothix/vision.py` | Red convolucional `Red`, entrenamiento, `gradcam` | VCML |
| Visión | `backend/sothix/vision_rubin.py` | Cambio de dominio: red de ZTF en Rubin y reentrenamiento (`correr`, `p_real`) | VCML |
| ML | `backend/sothix/curvas.py` | 18 variables de la curva (`caracteristicas`), bosque aleatorio, Isolation Forest | VCML |
| IA | `backend/sothix/agente/base_conocimiento.yaml` | Red semántica, reglas R1–R7, Bayes y conjuntos difusos (el conocimiento escrito) | IA |
| IA | `backend/sothix/agente/motor.py` | El agente: `evaluar` (encadenamiento hacia adelante, `posterior_bayes`, `trapecio`) | IA |
| IA | `backend/sothix/agente/planificador.py` | Plan de la noche: `voraz` frente a `ramificar_acotar` | IA |
| IA | `backend/sothix/agente/conversacion.py` | «Pregúntale»: clase `Bayes` (intención), `interpretar` y reglas de contexto | IA |
| IA | `backend/sothix/agente/respuestas.py` | `responder`: consulta la base, cita fuentes y guarda la traza | IA |
| Unión | `backend/sothix/pipeline.py` | `evaluar_objeto` (modelos + agente), `generar_candidatos`, `crear_plan` | IA |
| En vivo | `backend/sothix/vivo.py` | `lanzar`, `_trabajo`, `_inferir`, `metricas` y `flujo` (eventos SSE) | — |
| API | `backend/sothix/api.py` | Todos los puntos `/api/v1/…` (cada `@app.get` o `@app.post` es una ruta) | — |
| Textos | `backend/sothix/vocabulario.yaml` | Todo lo que la interfaz dice en español (clases, modelos, glosario) | — |
| Interfaz | `frontend/src/App.tsx` | Rutas, menú, tema y proveedores | — |
| Interfaz | `frontend/src/api.ts` | `obtener` y `enviar`: las únicas funciones que hablan con la API | — |
| Interfaz | `frontend/src/pages/*.tsx` | Una página por pantalla (Panel, Candidato, ComoPiensa, Explorador, Vivo…) | — |
| Interfaz | `frontend/src/components/*.tsx` | Piezas reutilizables: `Modal`, `CurvaLuz`, `VistaRapida`, `Vivo` (bitácora en vivo) | — |
| Pruebas | `tests/` y `frontend/src/__tests__/` | {{ pruebas.resumen[0][2] }} pruebas de Python y {{ pruebas.resumen[1][2] }} de la interfaz | — |
| Documentos | `backend/docgen/` | Genera el PDF, esta guía, la entrega y la comprobación de coherencia | — |

### 3.4 Sigue un clic hasta Oracle

Cuando das clic en un candidato del Panel pasa esto, y puedes recorrerlo con F12:

1. `frontend/src/pages/Panel.tsx` pinta la lista; el clic abre `components/VistaRapida.tsx`.
2. `VistaRapida` pide `/api/v1/candidatos/<id>` con `obtener` (`frontend/src/api.ts`). Vite reenvía `/api` al puerto 8000 (`frontend/vite.config.ts`).
3. En `backend/sothix/api.py`, la función `detalle(cid)` lee el candidato, su objeto, la curva, lo que dijo cada modelo y la clase de ALeRCE.
4. Las imágenes llegan de `recorte(oid, tipo)` (lee el BLOB `stamp.fits_gz` y lo convierte en PNG) y `gradcam_objeto(oid)` (usa la red de ZTF o la de Rubin según el survey).
5. El razonamiento ya estaba guardado en `candidate.reasoning` (JSON): lo escribió `pipeline.evaluar_objeto` llamando a `agente/motor.evaluar`.

### 3.5 Depurar con puntos de interrupción

1. Con la demo encendida, abre `backend/sothix/api.py`, busca `def detalle` (Ctrl+Shift+O) y pon un punto de interrupción (F9) en su primera línea.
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

## 5. La base de datos como pro

### 5.1 Los objetos que hay

| Telescopio | Objetos | Mediciones | Candidatos pendientes |
|---|---|---|---|
| ZTF | {{ d.objetos_ztf }} | {{ d.detecciones - rubin.detecciones }} | {{ nav.pendientes.get(1, 0) }} |
| Rubin | {{ rubin.objetos }} | {{ rubin.detecciones }} | {{ nav.pendientes.get(2, 0) }} |
| **Total** | **{{ d.objetos }}** | **{{ d.detecciones }}** | **{{ nav.pendientes.get(1, 0) + nav.pendientes.get(2, 0) }}** |

Las 15 consultas guiadas están en **`scripts/sql/navegacion.sql`**, comentadas en español y numeradas (los ejercicios las citan por número): cuántos objetos hay por telescopio (1), los de Rubin (2) y los de ZTF (3), los filtros (4), los candidatos (5), la traza del agente (6), lo que dijo cada modelo (7), las métricas (8), la confiabilidad de Rubin (9), las particiones (10), el plan (11), la bitácora (12), las preguntas a «Pregúntale» (13), el peso de las imágenes (14) y las revisiones humanas (15).

### 5.2 En DBeaver

1. **Nueva conexión** (el enchufe con «+») → **Oracle** → *Main*: Host `127.0.0.1`, Puerto `1521`, **Service name** (no SID) `FREEPDB1`, usuario `{{ e.ORACLE_READONLY_USER }}` y su contraseña. **Probar conexión** → **Finalizar**.
2. **Ver las tablas:** en el árbol, *Esquemas → SOTHIX → Tablas* (si no aparece, *Esquemas → SOTHIX_LECTOR*: son sinónimos de las mismas tablas).
3. **El diagrama:** clic derecho sobre *SOTHIX* → **Ver diagrama** (o abre una tabla y la pestaña *Diagrama ER*). Es el mismo que el del documento: una prueba lo garantiza.
4. **Las consultas guiadas:** *Archivo → Abrir archivo…* → `scripts/sql/navegacion.sql`. Elige la conexión arriba, pon el cursor en una consulta y **Ctrl+Enter**; **Alt+X** ejecuta todas (una pestaña de resultados por consulta).
5. **Columnas JSON** (`reasoning`, `metrics`, `trace`): selecciona la celda y pulsa **F7** (panel de valor) para leerla con formato.
6. **Más atajos:** Ctrl+Espacio autocompleta tablas y columnas; F4 abre la estructura de una tabla; Ctrl+Shift+F da formato al SQL; en los resultados, clic derecho → *Exportar datos* (CSV o Excel).
7. **Prueba de seguridad:** la última línea del archivo es un `DELETE`. Quítale los guiones y ejecútala: debe fallar con **ORA-41900** («falta el privilegio DELETE»). Eso demuestra que el usuario es de solo lectura.

### 5.3 En la consola (SQL\*Plus)

```
make sql                                       # consola interactiva de solo lectura, con formato
scripts/sql.sh scripts/sql/navegacion.sql      # corre las 15 consultas y muestra los resultados
```

El script lee la contraseña de `.env`, entra al contenedor `oracle23c`, usa UTF-8 (los acentos salen bien) y deja columnas legibles. Dentro de la consola:

| Escribe | Para |
|---|---|
| `SELECT COUNT(*) FROM sothix.astro_object;` | contar los objetos (termina cada consulta con `;`) |
| `DESC sothix.detection` | ver las columnas de una tabla |
| `SELECT table_name FROM all_tables WHERE owner = 'SOTHIX' ORDER BY 1;` | listar las tablas |
| `/` | repetir la última consulta |
| `SET PAGESIZE 50` | resultados de 50 en 50 filas |
| `COLUMN oid FORMAT A20` | ancho de una columna |
| `EXIT` | salir |

Si prefieres hacerlo a mano: `docker exec -it oracle23c sqlplus {{ e.ORACLE_READONLY_USER }}/{{ e.ORACLE_READONLY_PASSWORD }}@//localhost:1521/FREEPDB1`.

## 6. La aplicación como pro

| Pantalla | Dirección | Atajos y trucos |
|---|---|---|
| Panel | `/` | Tab recorre la lista, Enter abre la vista rápida, Esc la cierra; la etiqueta ZTF o Rubin dice de dónde viene |
| Ficha de un candidato | `/candidato/<id>` | Escribe el número directo en la barra; «♪ Escuchar la curva» (apagado por defecto) |
| Cómo piensa SothiX | `/como-piensa` | ← → avanzan, Inicio y Fin van al primer o al último paso; «Saltar al resultado» |
| Explorador del cielo | `/explorador` | Flechas mueven, + y − acercan, rueda o pellizco; círculos azules = ZTF, rombos verdes = Rubin |
| Pregúntale | `/preguntale` | Enter envía; «Ver por qué respondió así» abre la traza |
| En vivo | `/vivo` | «Ingerir de ZTF» o «Ingerir de Rubin» (una vez por minuto) |
| Reto, mapa, plan, modelos | `/reto`, `/mapa`, `/plan`, `/modelos` | En «Modelos» está la sección de Rubin |
| Agujeros negros y glosario | `/galeria`, `/glosario` | El glosario tiene buscador |

- **Tema:** el botón ☀/☾ cambia entre claro y oscuro; también `?tema=claro` u `?tema=oscuro` al final de cualquier dirección.
- **Menú «Más»:** se cierra con Esc; ahí está **«Modo presentación (5 min)»**.
- **Celular:** F12 → ícono de teléfono (Ctrl+Shift+M en Firefox) para ver la versión móvil sin otro aparato.
- **La API a mano:** http://127.0.0.1:8000/api/docs → elige una ruta → **Try it out** → **Execute**. La bitácora en vivo se puede ver cruda en http://127.0.0.1:8000/api/v1/vivo/eventos?max_segundos=30.

## 7. Recorridos con capturas

### Panel
{{ cap('panel_oscuro', '92%') }}
1. **Abre** http://127.0.0.1:5173. *Verás:* la guía de bienvenida (la primera vez; se salta con «Saltar» y se reabre con «?»), los cuatro números y la lista. *Significa:* el sistema ya ordenó las alertas de ZTF y de Rubin que merecen una mirada.
2. Cada fila dice de qué telescopio viene, el **tipo de objeto en español**, si parece real, qué tan rara es su curva y su prioridad. Las etiquetas «Visión y ML» e «Inteligencia artificial» dicen qué materia hizo cada cosa.

### Ficha de un candidato
{{ cap('detalle_oscuro', '92%') }}
3. **Da clic en el primero.** «En pocas palabras» explica por qué está ahí; «Ver detalle técnico» muestra la traza con reglas, Bayes y lógica difusa. Las tres fotos están explicadas y al lado está «Dónde miró la red» (Grad-CAM). En Rubin los recortes miden 6″ de lado (en ZTF, 63″) y la curva puede tener hasta seis filtros.
4. **Marca el candidato:** «Entrar» (arriba) con la cuenta de demostración y luego «Marcar como revisado». Queda registrado quién y cuándo.

### Cómo piensa SothiX
{{ cap('piensa_oscuro', '92%') }}
5. **Abre «Cómo piensa».** Son siete pasos de una alerta real. Avanza con «Siguiente», con las flechas ← → o deslizando en el celular; «Saltar al resultado» va directo al final y «Ver todos los pasos» los muestra en lista.

### Centro de control en vivo
{{ cap('vivo_oscuro', '92%') }}
Abre **«En vivo»** (o el indicador «● n/min» del menú). Verás peticiones por minuto frente al límite que el sistema se impone, esperas aplicadas (cuando ALeRCE responde 429), objetos nuevos, filas en Oracle, milisegundos por inferencia y la bitácora transmitida desde el servidor. **«Ingerir de ZTF»** o **«Ingerir de Rubin»** traen hasta 6 objetos recientes de verdad (una vez por minuto) y los analizan; el panel y el mapa se actualizan solos.

### Explorador del cielo
{{ cap('explorador_oscuro', '92%') }}
Arrastra para moverte, usa la rueda o pellizca para acercarte, y con el teclado usa flechas y + −. «Volar hasta…» lleva a un candidato y abre su ficha lateral con una imagen real del cielo. En **«El cielo de esta noche»** elige San Pedro Mártir, Cananea o «Mi ubicación»: verás el horizonte, la Luna y qué candidatos se pueden observar ahora. Casi todo lo de Rubin está muy al sur: desde México solo se ve la franja más al norte.

### Pregúntale a SothiX
{{ cap('preguntale_oscuro', '92%') }}
Escribe «¿Qué miro esta noche desde Cananea?», «Enséñame los más urgentes», «¿Por qué es raro el primero?» y luego «¿y por qué este objeto es raro?» (entiende el contexto), o «Explícame qué es una supernova». Cada respuesta dice de dónde salen los datos. Fuera de su dominio responde «no lo sé».

### Agujeros negros
{{ cap('galeria_oscuro', '92%') }}
Recorre M87*, Sagitario A*, M87* en luz polarizada y el centro de la Vía Láctea. SothiX no detecta agujeros negros: clasifica los objetos que se alimentan de ellos (núcleos activos y cuásares).

## 8. Ejercicios por historia de usuario

Cada ejercicio parte de una historia de usuario del documento (anexo C) y la recorre en **la app**, **el código** y **la base**. Hazlos en orden: del 1 al 4 conoces el flujo principal; del 5 al 12, el resto del sistema. Las soluciones están en la sección 9.

### Ejercicio 1 · Lo más prometedor y por qué (HU-06, HU-08, HU-09)
*«Como revisor quiero ver primero lo más prometedor y entender por qué.»*
1. **App:** en el Panel, anota el nombre y la prioridad del primer candidato. Ábrelo y lee «En pocas palabras» y «Ver detalle técnico».
2. **Código:** Ctrl+P → `api.py`, Ctrl+Shift+O → `candidatos`: ¿por qué columna ordena? Luego F12 sobre `evaluar` en `pipeline.py` para llegar al agente.
3. **Base:** consultas **5** y **6** de `navegacion.sql`.

**Lo lograste si** el nombre, la prioridad y las reglas de la traza coinciden en las tres partes.

### Ejercicio 2 · Una alerta de Rubin de punta a punta (HU-39, HU-31, HU-32)
*«Como operador quiero sumar las alertas de Rubin para no depender solo de ZTF.»*
1. **Base, antes:** corre la consulta **1** y anota cuántos objetos de Rubin hay.
2. **App:** «En vivo» → **«Ingerir de Rubin»**. Mira la bitácora: petición (↗), objeto nuevo (✦), inferencia (◉) y decisión del agente (★).
3. **Código:** en `vivo.py` sigue `lanzar` → `_trabajo` → `_inferir`; en `rubin.py` mira `flujo_a_mag`: ¿qué magnitud tiene un flujo de 3631 Jy?
4. **Base, después:** consulta **1** otra vez y la **12** (bitácora).

**Lo lograste si** el número de Rubin creció y los eventos de la consulta 12 son los mismos que viste en pantalla.

### Ejercicio 3 · ¿Es real o un defecto? (HU-03, HU-25)
*«Como revisor quiero saber si una detección parece real o un defecto.»*
1. **App:** juega tres casos del **Reto**. Luego, en la ficha del primer candidato, mira «Dónde miró la red».
2. **Código:** `vision.py` → clase `Red` (cuatro bloques de convolución) y `gradcam`; `datos.py` → `etiqueta_vision`: ¿qué es «falso» en ZTF?
3. **Base:** consulta **7** (qué dijo cada modelo del primer candidato) y **10** (cuántos casos hubo para entrenar, validar y probar).

**Lo lograste si** puedes decir qué modelo juzgó al primer candidato y con qué probabilidad.

### Ejercicio 4 · ¿Sirve la red de ZTF en otro telescopio? (HU-40)
*«Como revisor quiero saber si el detector funciona con otro telescopio.»*
1. **App:** «Modelos» → sección **Rubin**: compara la red de ZTF sin reentrenar con la reentrenada.
2. **Código:** `vision_rubin.py` → `correr`: ¿cuántos modelos compite y con qué datos elige al ganador? En `datos.py` lee `etiqueta_vision_rubin`.
3. **Base:** consultas **8** (métricas) y **9** (confiabilidad de Rubin).

**Lo lograste si** explicas con los números de la consulta 9 por qué en Rubin «falso» se define distinto que en ZTF.

### Ejercicio 5 · La «g» de ZTF no es la «g» de Rubin (HU-02)
*«Como técnico quiero una base consistente para consultar con SQL.»*
1. **App:** abre el candidato de Rubin con más mediciones (sección 9) y mira la leyenda de su curva.
2. **Código:** `models.py` → clase `Band`; `seed.py` → lista `BANDS`; `backend/alembic/versions/0006_bandas_por_survey.py`.
3. **Base:** consulta **4**; en DBeaver, abre la tabla `band` y su pestaña *Diagrama ER*.

**Lo lograste si** sabes el código y la longitud de onda de la «g» de Rubin y por qué el nombre del filtro ya no es único por sí solo.

### Ejercicio 6 · Qué observar esta noche (HU-07, HU-10, HU-34)
*«Como astrónomo quiero saber qué observar esta noche y cuándo.»*
1. **App:** «Plan» → elige Cananea y lee la explicación y la línea de tiempo. Luego «Explorador» → «El cielo de esta noche» → Cananea.
2. **Código:** `agente/planificador.py` → `voraz` y `ramificar_acotar`: ¿cuál garantiza el mejor acomodo? `cielo.py` → `noche`.
3. **Base:** consulta **11** (horas en UTC).

**Lo lograste si** la primera observación de Cananea en la consulta 11 coincide con la app (la app muestra hora local de Cananea, UTC−7).

### Ejercicio 7 · Pregúntale… y dónde no hay un modelo de lenguaje (HU-36)
*«Como visitante quiero preguntarle al sistema con mis palabras.»*
1. **App:** pregunta «¿Qué miro esta noche desde Cananea?» y abre «Ver por qué respondió así». Luego pregunta algo fuera de tema («¿quién ganó el partido?»). Al final compara «¿Qué es una supernova?» con «Explícame qué es una supernova»: ¿por qué una funciona y la otra no?
2. **Código:** `agente/intenciones.yaml` (frases de entrenamiento), `conversacion.py` → `Bayes` e `interpretar`, `respuestas.py` → `responder`.
3. **Base:** consulta **13**, y para ver la traza completa de la última pregunta:
   `SELECT JSON_QUERY(trace, '$' RETURNING CLOB PRETTY) FROM sothix.chat_turn ORDER BY id DESC FETCH FIRST 1 ROWS ONLY;`
4. **Terminal:** corre el `grep` de la sección 4.

**Lo lograste si** ves la intención y la confianza de cada pregunta, la de fútbol respondió «no lo sé» y sabes explicar la diferencia entre las dos de la supernova.

### Ejercicio 8 · Dejar constancia de una decisión (HU-27, HU-28)
*«Como astrónomo quiero dejar constancia de mi decisión.»*
1. **App:** «Entrar» con la cuenta de demostración → abre un candidato → «Marcar como revisado» con un comentario.
2. **Código:** `seguridad.py` → `hash_contrasena` (scrypt) y `crear_sesion`; `api.py` → `revisar` (exige sesión y la cabecera `X-SothiX`).
3. **Base:** consulta **15**; después intenta `SELECT * FROM sothix.app_user;` con el usuario de lectura.

**Lo lograste si** tu comentario aparece en la consulta 15 y la lectura de `app_user` falla con ORA-00942: las cuentas no están a la vista.

### Ejercicio 9 · Probar la API desde el navegador (HU-12)
*«Como desarrollador quiero probar la API desde el navegador.»*
1. **App:** http://127.0.0.1:8000/api/docs → `GET /api/v1/candidatos` → Try it out → `limite = 3` → Execute.
2. **Código:** en `api.py`, Ctrl+F `@app.get("/api/v1/candidatos"`: compara sus parámetros con lo que muestra la página.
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
1. **App:** «Cómo piensa» → recorre los siete pasos con ← → y fíjate en la etiqueta de materia de cada uno.
2. **Código:** `api.py` → `recorrido`: cada paso declara su `materia`. Con el mapa de la sección 3.3 ubica el archivo de cada paso.

**Lo lograste si** dices qué pasos son de Visión y ML, cuáles de IA, y en qué archivo vive cada uno.

### Ejercicio 12 · Depurar el sistema en vivo (VS Code)
*«Como desarrollador quiero ver al agente pensar línea por línea.»*
1. **Código:** punto de interrupción en `agente/conversacion.py` → `interpretar` (primera línea). F5 → «API con depurador».
2. **App:** en «Pregúntale», pregunta «Explícame qué es una supernova». VS Code se detiene.
3. **Depurador:** F10 línea por línea; en *Variables* mira `top` (las tres intenciones más probables según Bayes) y `conf`; F5 para continuar. Repite con «¿Qué es una supernova?» y observa cómo `conf` queda debajo de `UMBRAL`.

**Lo lograste si** la intención y la confianza que viste en el depurador son las que guardó la consulta 13.

## 9. Soluciones (con los datos del {{ hoy.strftime('%d/%m/%Y') }})

Si vuelves a priorizar (`make candidatos`) o ingieres más objetos, los números cambian: lo que debe coincidir es la app con el código y la base.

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

## 10. Guion de demostración (9 minutos)

**Atajo:** «Más» → «Modo presentación (5 min)» pone en pantalla un guion de siete pasos con cronómetro.

| Minuto | Qué hacer y decir |
|---|---|
| 0–1 | Panel: «SothiX revisa alertas reales de ZTF y de Rubin y te dice qué mirar primero.» Los números son reales. |
| 1–3 | **Cómo piensa SothiX**: «Aquí se ve dónde está cada materia». Pasos 1–4 Visión y ML; 5–7 Inteligencia artificial. |
| 3–4 | Ficha del candidato: fotos explicadas, Grad-CAM, la curva y el razonamiento en frases. |
| 4–5 | **Pregúntale a SothiX**: «¿Qué miro esta noche desde Cananea?»; abre «Ver por qué respondió así» y aclara que no hay modelo de lenguaje. |
| 5–6 | **En vivo**: «Ingerir de Rubin» y muestra la bitácora y el punto nuevo (datos reales). |
| 6–7 | **Modelos → Rubin**: la red de ZTF en otro telescopio baja de AUC {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_ztf }} a {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_rubin }}; reentrenada, {{ '%.3f' % m.rubin.prueba[m.rubin.principal].auc_roc }}. |
| 7–8 | DBeaver: consulta 1 (objetos por telescopio) y consulta 12 (la bitácora que acabas de generar). |
| 8–9 | Cierre: un candidato no es un descubrimiento; limitaciones; trabajo futuro. |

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
| **¿Dónde está la IA?** | En el agente y el planificador: reglas de producción con encadenamiento hacia adelante, red semántica, Bayes, lógica difusa y búsqueda con restricciones (ramificación y acotamiento). La visión y el ML son las redes, el clasificador de curvas y el detector de rarezas. |
| ¿El chat usa ChatGPT u otro modelo de lenguaje? | No. Clasifica la intención con Bayes ingenuo ({{ pct(conv.exactitud_bayes, 0) }} en frases de prueba contra {{ pct(conv.exactitud_palabras_clave, 0) }} de palabras clave), aplica reglas y consulta la base; cada respuesta cita su fuente y guarda su traza. |
| ¿Qué cambió al conectar Rubin? | Seis filtros (u a y), flujos en nanoJansky convertidos a magnitud, recortes de 31 × 31 a 0.2″ y otra definición de «falso». La red de ZTF bajó de {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_ztf }} a {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_rubin }} de AUC: hubo que reentrenarla. |
| ¿Por qué en Rubin «falso» es distinto? | Porque ninguna alerta de Rubin se dispara con confiabilidad menor a 0.5: no hay detecciones únicas con puntaje bajo. Se usó lo que ALeRCE llama artefacto, y la confiabilidad de Rubin quedó como referencia justa. |
| ¿Por qué no se clasifican las curvas de Rubin? | ALeRCE todavía no publica etiquetas de curvas para Rubin; aplicar el modelo de ZTF sin medirlo sería inventar. |
| ¿Por qué el bosque aleatorio si la logística sacó mejor F1 en prueba? | Porque el principal se elige con validación (ahí ganó el bosque: {{ '%.3f' % c.validacion.curvas_random_forest }} contra {{ '%.3f' % c.validacion.curvas_logistica }}). Elegir con la prueba sería hacer trampa. |
| ¿Lo «en vivo» es real? | Sí: cada número sale de la tabla `system_event` o de contar filas, y la transmisión lee esa tabla. Si ALeRCE no responde, se ve el error. |
| ¿Para qué el inicio de sesión? | Solo para registrar quién marcó un candidato; mirar es libre. Contraseñas con scrypt, cookie httpOnly y límite de intentos. |
| ¿Por qué FastAPI y no Django? | Valida con Pydantic, genera la documentación OpenAPI sola y es el estándar para servir modelos; el admin y el ORM de Django no hacían falta. |
| ¿Por qué Oracle? | Fue un requisito suyo y la imagen ya estaba en Docker. Esquema aparte y un usuario de solo lectura. |
| ¿De dónde salen los datos? | De las APIs públicas de ALeRCE para ZTF y para Rubin. Las alertas de Rubin son públicas para todo el mundo y sin embargo. |
| ¿Las etiquetas son la verdad? | No: son reglas explícitas o clases de los clasificadores del broker. Los modelos son «estudiantes»; se mide cuánto las reproducen. |
| ¿Cómo evitó el sobreajuste? | Particiones por objeto con semilla fija, validación para elegir y prueba intocada; comparación contra líneas base. |
| ¿Cumple 3FN? | Sí; la sección 7 del documento da ejemplos. Con Rubin, el filtro pasó a depender del survey (migración 0006). |
| ¿Cómo sabe que el diagrama ER es igual a la base? | Se genera desde Oracle y una prueba falla si difiere. |
| ¿Reporta descubrimientos? | Nunca: solo prepara candidatos para revisión humana. |
| ¿Qué falta? | Curvas de luz de Rubin (falta que ALeRCE publique sus etiquetas), etiquetas confirmadas, calibrar supuestos con astrónomos y despliegue. |
