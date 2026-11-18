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

**Instalar desde cero en otra computadora:** `make env`, `make install`, `docker start oracle23c`, `make db-init`, `make migrate`, `make db-lector`, `make ingest`, `make entrenar`, `make candidatos`, `make demo`. (`make ingest` tarda unos 40 minutos porque respeta los límites de ALeRCE.)

## 2. Direcciones y credenciales

<div class="secreto">Estas contraseñas están en el archivo <code>.env</code> (fuera de git).</div>

| Qué | Dirección | Usuario | Contraseña |
|---|---|---|---|
| Interfaz (el sistema) | http://127.0.0.1:5173 | no pide | — |
| API, documentación interactiva | http://127.0.0.1:8000/api/docs | no pide | — |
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

## 3. Recorrido con capturas

{{ cap('panel_oscuro', '90%') }}

1. **Abra** http://127.0.0.1:5173. *Verá:* el logotipo, el panel con cuatro números y la lista de candidatos. *Significa:* nadie revisa millones de alertas; el sistema ya ordenó las que merecen mirada.
2. **Dé clic en el primer candidato.** *Verá:* tres imágenes, una curva y una lista «Por qué este orden». *Significa:* es la evidencia y el razonamiento del agente.

{{ cap('detalle_oscuro', '90%') }}

3. **Abra «Plan de observación».** *Verá:* horas, altura y distancia a la Luna. *Significa:* el agente buscó el mejor orden posible respetando las restricciones.

{{ cap('plan_oscuro', '90%') }}

4. **Abra «Modelos».** *Verá:* las métricas medidas de cada modelo frente a su línea base.
5. **Pruebe el modo claro** con el botón de arriba a la derecha y la vista de celular (ancho de la ventana pequeño).

## 4. Guion de demostración (8 minutos)

| Minuto | Qué hacer y decir |
|---|---|
| 0–1 | «SothiX filtra alertas del cielo para que una persona vea primero lo raro.» Muestre el panel y los cuatro números reales. |
| 1–2 | Explique la fuente: ALeRCE/ZTF; Rubin usa los mismos brokers. Datos reales y públicos. |
| 2–3 | Abra un candidato: tres imágenes (ciencia, plantilla, diferencia) y la curva de luz. |
| 3–4 | **Materia 1:** «Por qué este orden»: reglas, Bayes y lógica difusa, con la traza. |
| 4–5 | **Materia 1:** Plan de observación: búsqueda con restricciones; compare voraz y óptimo. |
| 5–6 | **Materia 2:** Modelos: CNN real/falso, Grad-CAM, curvas de luz con bosque aleatorio, comparación con líneas base y honestidad sobre las etiquetas. |
| 6–7 | Base de datos: DBeaver con SOTHIX_LECTOR, el diagrama ER, un `SELECT`. |
| 7–8 | Cierre: un candidato no es un descubrimiento; limitaciones; trabajo futuro. Preguntas. |

## 5. Cada modelo, explicado simple

{% set v = m.vision %}{% set c = m.curvas %}
- **Red convolucional (real o falso).** Mira tres imágenes pequeñas y aprende a reconocer si lo que apareció es algo real o un defecto de cámara. Probabilidad de acierto medida en prueba: AUC {{ '%.3f' % v.cnn.auc_roc }} (1 es perfecto, 0.5 es azar).
- **Grad-CAM.** Pinta de colores dónde miró la red al decidir; así sabemos que no decide mirando una esquina cualquiera.
- **Bosque aleatorio (curvas de luz).** Muchos árboles de decisión votan qué tipo de objeto es a partir de números que resumen la curva (amplitud, periodo, color…). F1 macro medido: {{ '%.3f' % c.random_forest.f1_macro }}.
- **Isolation Forest (anomalías).** Marca como raros los objetos que se «aíslan» con pocos cortes en un espacio de números; se probó con clases que nunca vio.
- **Agente.** No es una red: sigue reglas escritas, calcula una probabilidad con el teorema de Bayes y usa lógica difusa para «bastante brillante». Todo queda explicado en una traza.

## 6. Preguntas probables del profesor

| Pregunta | Respuesta |
|---|---|
| ¿Por qué FastAPI y no Django? | Es asíncrono, valida con Pydantic, genera la documentación OpenAPI sola y es el estándar para servir modelos; el admin y el ORM de Django no hacían falta. |
| ¿Por qué Oracle? | Fue un requisito suyo y la imagen ya estaba en Docker. Se creó un esquema aparte y un usuario de solo lectura. |
| ¿De dónde salen los datos? | De la API pública de ALeRCE sobre ZTF, citada con su licencia. Rubin distribuye por los mismos brokers. |
| ¿Las etiquetas son la verdad? | No: son reglas explícitas (visión) o clases del clasificador del broker (curvas). Los modelos son «estudiantes»; se mide cuánto las reproducen. Está dicho en limitaciones. |
| ¿Cómo evitó el sobreajuste? | Particiones por objeto con semilla fija, validación para elegir la época y prueba intocada; comparación contra líneas base. |
| ¿La CNN gana a la base? | Revise la tabla del capítulo 10: gana en AUC {{ '%.3f' % v.cnn.auc_roc }} a {{ '%.3f' % v.base_logistica.auc_roc }} (logística); contra la regla del survey ({{ '%.3f' % v.base_rb.auc_roc }}) hay que aclarar que esa regla ayudó a definir las etiquetas. |
| ¿Qué técnica de IA es el agente? | Basado en utilidad; reglas de producción con encadenamiento hacia adelante, red semántica, Bayes, lógica difusa y búsqueda con poda (ramificación y acotamiento). |
| ¿Por qué comparar voraz y óptimo? | Para medir cuánto mejora la búsqueda sobre una heurística simple y comprobar el óptimo. |
| ¿Cumple 3FN? | Sí; el capítulo 7 da ejemplos con tablas reales y justifica las desnormalizaciones. |
| ¿Cómo sabe que el diagrama ER es igual a la base? | Se genera desde Oracle y una prueba falla si difiere. |
| ¿Reporta descubrimientos? | Nunca: solo prepara candidatos para revisión humana. |
| ¿Por qué no usa un modelo de lenguaje? | El núcleo debe ser explicable; podría añadirse solo para redactar, no para decidir. |
| ¿Qué falta? | Datos de Rubin, verdad de campo, calibrar supuestos con astrónomos y despliegue (capítulo 17). |
