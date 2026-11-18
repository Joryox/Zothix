{{ logo }}

# Guía personal de SothiX

*Documento solo para usted. **Contiene contraseñas: no lo entregue.***

## 1. Instalar, encender y apagar

**Encender todo** (con Docker funcionando):

```
cd ~/Escritorio/Proyecto/sothix
docker start oracle23c        # espere ~1 minuto a que diga (healthy)
make demo                     # enciende la API y la interfaz
```

**Apagar:** `scripts/apagar.sh` (API e interfaz). Oracle se apaga con `docker stop oracle23c`.

**Instalar desde cero en otra computadora:** `make env`, `make install`, `docker start oracle23c`, `make db-init`, `make migrate`, `make db-lector`, `make ingest`, `make entrenar`, `make candidatos`, `make usuario-demo`, `make demo`. (`make ingest` tarda unos 40 minutos porque respeta los límites de ALeRCE.)

## 2. Direcciones y credenciales

<div class="secreto">Estas contraseñas están en el archivo <code>.env</code> (fuera de git).</div>

| Qué | Dirección | Usuario | Contraseña |
|---|---|---|---|
| Interfaz (el sistema) | http://127.0.0.1:5173 | no pide | — |
| API, documentación interactiva | http://127.0.0.1:8000/api/docs | no pide | — |
| Cuenta para marcar candidatos (botón «Entrar») | http://127.0.0.1:5173 | {{ e.DEMO_USER }} | {{ e.DEMO_PASSWORD }} |
| Oracle, solo lectura (para DBeaver y SQL*Plus) | 127.0.0.1:1521, servicio FREEPDB1 | {{ e.ORACLE_READONLY_USER }} | {{ e.ORACLE_READONLY_PASSWORD }} |
| Oracle, dueño del esquema (la API) | 127.0.0.1:1521, servicio FREEPDB1 | {{ e.ORACLE_USER }} | {{ e.ORACLE_PASSWORD }} |

### Conectarse con DBeaver
1. **Nueva conexión de base de datos** → elija **Oracle**.
2. En *Main*: **Host** `127.0.0.1`, **Puerto** `1521`, y elija **Service name** (no SID) con el valor `FREEPDB1`.
3. **Usuario** `{{ e.ORACLE_READONLY_USER }}` y la contraseña de la tabla de arriba. Deje el rol en *Normal*.
4. **Probar conexión** (DBeaver descargará el controlador la primera vez). Luego **Finalizar**.
5. En el árbol: *Esquemas → SOTHIX_LECTOR* muestra las tablas (son sinónimos de las del esquema SOTHIX). Si no las ve, abra *SOTHIX* directamente.

### Conectarse desde la terminal (SQL\*Plus dentro del contenedor)
```
docker exec -it oracle23c sqlplus {{ e.ORACLE_READONLY_USER }}/{{ e.ORACLE_READONLY_PASSWORD }}@//localhost:1521/FREEPDB1
```
Comandos de ejemplo:
```
SELECT table_name FROM all_tables WHERE owner = 'SOTHIX' ORDER BY 1;
DESC sothix.detection;
SELECT COUNT(*) FROM sothix.astro_object;
SELECT name, task, is_baseline FROM sothix.ml_model;
SELECT oid, ROUND(priority, 3) FROM sothix.candidate JOIN sothix.astro_object ON astro_object.id = candidate.object_id
 WHERE status = 'pendiente' ORDER BY priority DESC FETCH FIRST 5 ROWS ONLY;
EXIT
```
Con **SQLcl** (si lo instala) es igual: `sql {{ e.ORACLE_READONLY_USER }}/<contraseña>@//127.0.0.1:1521/FREEPDB1`. Un `INSERT` con este usuario debe fallar: es lo esperado.

## 3. Recorridos con capturas

### Panel
{{ cap('panel_oscuro', '92%') }}
1. **Abre** http://127.0.0.1:5173. *Verás:* la guía de bienvenida (la primera vez; se salta con «Saltar» y se reabre con «?»), los cuatro números y la lista. *Significa:* el sistema ya ordenó las alertas que merecen una mirada.
2. Cada fila dice el **tipo de objeto en español**, si parece real, qué tan rara es su curva y su prioridad. Las etiquetas «Visión y ML» e «Inteligencia artificial» dicen qué materia hizo cada cosa.

### Ficha de un candidato
{{ cap('detalle_oscuro', '92%') }}
3. **Da clic en el primero.** «En pocas palabras» explica por qué está ahí; «Ver detalle técnico» muestra la traza con reglas, Bayes y lógica difusa. Las tres fotos están explicadas y al lado está «Dónde miró la red» (Grad-CAM). La curva trae «Cómo leer esta gráfica».
4. **Marca el candidato:** «Entrar» (arriba) con la cuenta de demostración y luego «Marcar como revisado». Queda registrado quién y cuándo.

### Cómo piensa SothiX
{{ cap('piensa_oscuro', '92%') }}
5. **Abre «Cómo piensa».** Son siete pasos de una alerta real. Avanza con «Siguiente», con las flechas ← → o deslizando en el celular; «Saltar al resultado» va directo al final y «Ver todos los pasos» los muestra en lista.

### Centro de control en vivo
{{ cap('vivo_oscuro', '92%') }}
Abre **«En vivo»** (o el indicador «● n/min» del menú). Verás peticiones a ALeRCE por minuto frente al límite que el sistema se impone, esperas aplicadas (cuando ALeRCE responde 429), objetos nuevos, filas en Oracle, milisegundos por inferencia y la bitácora transmitida desde el servidor. **«Ingerir más ahora»** trae hasta 6 objetos recientes de verdad (una vez por minuto) y los analiza; el panel y el mapa se actualizan solos. Si ALeRCE no responde, la pantalla lo dice.

### Explorador del cielo
{{ cap('explorador_oscuro', '92%') }}
Abre **«Explorador»**: arrastra para moverte, usa la rueda o pellizca para acercarte, y con el teclado usa flechas y + −. «Volar hasta…» lleva a un candidato con una animación y abre su ficha lateral con una imagen real del cielo; si te acercas mucho, la imagen aparece sobre la esfera. En **«El cielo de esta noche»** elige San Pedro Mártir, Cananea o «Mi ubicación» (el navegador pedirá permiso): verás el horizonte (línea amarilla, con N, E, S y O), la Luna y qué candidatos se pueden observar en este momento.

### Pregúntale a SothiX
{{ cap('preguntale_oscuro', '92%') }}
Abre **«Pregúntale»** y escribe, por ejemplo, «¿Qué miro esta noche desde Cananea?», «Enséñame los más urgentes», «¿Por qué es raro el primero?» y luego «¿y por qué este objeto es raro?» (entiende el contexto), o «Explícame qué es una supernova». Cada respuesta dice de dónde salen los datos y «Ver por qué respondió así» muestra la traza. Fuera de su dominio responde «no lo sé».

### Agujeros negros
{{ cap('galeria_oscuro', '92%') }}
Abre **«Agujeros negros»** (también aparece en la ficha de cualquier cuásar o AGN). Recorre M87*, Sagitario A*, M87* en luz polarizada y el centro de la Vía Láctea; «Acercarse» hace un zoom y «¿Cómo se obtuvo?» explica el telescopio del tamaño de la Tierra. Recuerda: SothiX no detecta agujeros negros; clasifica los objetos que se alimentan de ellos.

### Mapa, plan, modelos y reto
6. **Mapa:** clic en un punto → vista rápida con una imagen real del cielo (DSS2 vía SkyView). El visor interactivo Aladin solo aparece si sus servidores responden (durante el desarrollo no respondían: la pantalla lo explica).
7. **Plan:** explicación en palabras y la línea de tiempo de la noche.
8. **Modelos:** métricas explicadas; el modelo principal se eligió con validación.
9. **Reto:** diez casos de prueba; al final, tu marcador contra el de la red.
{{ cap('reto_oscuro', '92%') }}

## 4. Guion de demostración (9 minutos)

**Atajo:** en el menú «Más» → «Modo presentación (5 min)» aparece en pantalla un guion de siete pasos con cronómetro; avanza solo cuando pulsas «Siguiente». En la ficha de un candidato, «♪ Escuchar la curva» convierte la curva de luz en sonido (apagado por defecto).


| Minuto | Qué hacer y decir |
|---|---|
| 0–1 | Panel: «SothiX revisa alertas reales del cielo y te dice qué mirar primero.» Los números son reales. |
| 1–3 | **Cómo piensa SothiX** (reproducir): «Aquí se ve dónde está cada materia». Pasos 1–4 Visión y ML; 5–7 Inteligencia artificial. |
| 3–4 | Ficha del candidato: fotos explicadas, Grad-CAM, «cómo leer la curva», razonamiento en frases y el detalle técnico. |
| 3–4 | **Pregúntale a SothiX**: «¿Qué miro esta noche desde Cananea?» y «¿dónde está la IA?»; abre «Ver por qué respondió así». |
| 4–5 | **En vivo**: pulsa «Ingerir más ahora» y muestra la bitácora, el contador y el punto nuevo en el mapa (datos reales). |
| 5–6 | **Reto «¿Humano o IA?»**: invita al profesor a jugar tres casos. |
| 6–7 | **Explorador**: «Volar hasta» el primer candidato y «El cielo de esta noche» desde Cananea. |
| 7–8 | Modelos (selección por validación) e iniciar sesión para marcar un candidato; mostrar human_review y system_event en DBeaver. |
| 8–9 | Cierre: un candidato no es un descubrimiento; limitaciones; trabajo futuro. |

## 5. Cada modelo, explicado simple

{% set v = m.vision %}{% set c = m.curvas %}
- **Red convolucional (real o falso).** Mira tres imágenes pequeñas y aprende a reconocer si lo que apareció es algo real o un defecto de cámara. Probabilidad de acierto medida en prueba: AUC {{ '%.3f' % v.cnn.auc_roc }} (1 es perfecto, 0.5 es azar).
- **Grad-CAM.** Pinta de colores dónde miró la red al decidir; así sabemos que no decide mirando una esquina cualquiera.
- **Bosque aleatorio (curvas de luz).** Muchos árboles de decisión votan qué tipo de objeto es a partir de números que resumen la curva (amplitud, periodo, color…). F1 macro medido en prueba: {{ '%.3f' % c.principal_metricas.f1_macro }}.
- **Isolation Forest (anomalías).** Marca como raros los objetos que se «aíslan» con pocos cortes en un espacio de números; se probó con clases que nunca vio.
- **Agente.** No es una red: sigue reglas escritas, calcula una probabilidad con el teorema de Bayes y usa lógica difusa para «bastante brillante». Todo queda explicado en una traza.

## 6. Preguntas probables del profesor

| Pregunta | Respuesta |
|---|---|
| **¿Dónde está la IA?** | En el agente y el planificador: reglas de producción con encadenamiento hacia adelante, red semántica, teorema de Bayes, lógica difusa y búsqueda con restricciones (ramificación y acotamiento). La visión y el ML son la red neuronal, el clasificador de curvas y el detector de rarezas. «Cómo piensa SothiX» lo muestra paso a paso con la materia de cada uno. |
| ¿Por qué el bosque aleatorio si la logística sacó mejor F1 en prueba? | Porque el principal se elige con validación (ahí ganó el bosque: {{ '%.3f' % m.curvas.validacion.curvas_random_forest }} contra {{ '%.3f' % m.curvas.validacion.curvas_logistica }}). Elegir con la prueba sería hacer trampa; con tan pocos casos de prueba esa diferencia es inestable. |
| ¿El chat usa ChatGPT u otro modelo de lenguaje? | No. Clasifica la intención con Bayes ingenuo (85 % de exactitud en frases de prueba contra 63 % de la línea base de palabras clave), aplica reglas y consulta la base; cada respuesta cita su fuente y guarda su traza. |
| ¿SothiX encuentra agujeros negros? | No. Clasifica núcleos activos y cuásares, que brillan porque un agujero negro supermasivo traga gas. Las imágenes de la galería son del Event Horizon Telescope y de ESO, con su crédito y licencia CC BY 4.0. |
| ¿Lo «en vivo» es real? | Sí: cada número sale de la tabla system_event (cada petición, espera, inferencia y decisión queda anotada) o de contar filas. La transmisión usa Server-Sent Events leyendo esa tabla. Si ALeRCE no responde, se ve el error. |
| ¿Para qué el inicio de sesión? | Solo para registrar quién marcó un candidato; mirar es libre. Contraseñas con scrypt, cookie httpOnly y límite de intentos. |
| ¿Qué corrigieron en la versión 2? | El agente contaba como «poca evidencia» a objetos con muchas observaciones (funciones difusas mal cerradas); se corrigió. |
| ¿Por qué FastAPI y no Django? | Es asíncrono, valida con Pydantic, genera la documentación OpenAPI sola y es el estándar para servir modelos; el admin y el ORM de Django no hacían falta. |
| ¿Por qué Oracle? | Fue un requisito suyo y la imagen ya estaba en Docker. Se creó un esquema aparte y un usuario de solo lectura. |
| ¿De dónde salen los datos? | De las APIs públicas de ALeRCE para ZTF y para Rubin, citadas con su licencia. Las alertas de Rubin son públicas para todo el mundo y sin embargo. |
| ¿Las etiquetas son la verdad? | No: son reglas explícitas (visión) o clases del clasificador del broker (curvas). Los modelos son «estudiantes»; se mide cuánto las reproducen. Está dicho en limitaciones. |
| ¿Cómo evitó el sobreajuste? | Particiones por objeto con semilla fija, validación para elegir la época y prueba intocada; comparación contra líneas base. |
| ¿La CNN gana a la base? | Sección 8.3 del documento: gana en AUC {{ '%.3f' % v.cnn.auc_roc }} a {{ '%.3f' % v.base_logistica.auc_roc }} (logística); contra la regla del survey ({{ '%.3f' % v.base_rb.auc_roc }}) hay que aclarar que esa regla ayudó a definir las etiquetas. |
| ¿Qué técnica de IA es el agente? | Basado en utilidad; reglas de producción con encadenamiento hacia adelante, red semántica, Bayes, lógica difusa y búsqueda con poda (ramificación y acotamiento). |
| ¿Por qué comparar voraz y óptimo? | Para medir cuánto mejora la búsqueda sobre una heurística simple y comprobar el óptimo. |
| ¿Cumple 3FN? | Sí; la sección 7 da ejemplos con tablas reales y justifica las desnormalizaciones. |
| ¿Cómo sabe que el diagrama ER es igual a la base? | Se genera desde Oracle y una prueba falla si difiere. |
| ¿Reporta descubrimientos? | Nunca: solo prepara candidatos para revisión humana. |
| ¿Por qué no usa un modelo de lenguaje? | El núcleo debe ser explicable; podría añadirse solo para redactar, no para decidir. |
| ¿Qué falta? | Curvas de luz de Rubin (ALeRCE aún no publica sus etiquetas), etiquetas confirmadas, calibrar supuestos con astrónomos y despliegue (sección 16). |
