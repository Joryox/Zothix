{{ logo }}

# Guía personal de SothiX 6

*Solo para el equipo. No se entrega ni se sube a git. Todas las cifras y las líneas de código se leen del sistema al generar esta guía (`make guia`): si cambias el código, vuelve a generarla.*

## 1. Lo que tienes que saber en un minuto

**El discurso de 30 segundos.**

> SothiX es un sistema cliente-servidor que **reconoce las estrellas, las constelaciones y los planetas en una fotografía del cielo nocturno**. Tomas una foto con el celular; el servidor, que está en Amazon Web Services con Django y Oracle, separa el cielo de los techos y árboles con una red neuronal, encuentra las estrellas, reconoce cuáles son comparando los triángulos que forman con un catálogo de {{ num(catalogo.estrellas) }} estrellas, y te devuelve la foto con las constelaciones, los nombres, los planetas y la Luna dibujados encima, como Stellarium. No calcula lo que «debería» verse: **mira la foto**.

**Los números que debes saber de memoria:**

| Qué | Cifra | De dónde sale |
|---|---|---|
| Estrellas, constelaciones, líneas del catálogo | {{ num(catalogo.estrellas) }}, {{ catalogo.constelaciones }}, {{ catalogo.lineas }} | Tablas `estrella`, `constelacion`, `linea_constelacion` |
| Triángulos del índice | {{ num(catalogo.triangulos) }} | Se arman al arrancar (`reconocimiento.indice`) |
| Fotos de entrenamiento / prueba | {{ seg.fotos_entrenamiento }} / {{ seg.fotos_prueba }} ({{ num(filas_bd.bloque_etiquetado) }} cuadritos marcados) | `foto_entrenamiento`, `bloque_etiquetado` |
| Exactitud de la red convolucional (paso 2) | {{ pct(seg.modelos.red_convolucional.exactitud) }} (meta ≥ 90 %) | `make entrenar` |
| Regla / regresión logística / bosque aleatorio | {{ pct(seg.modelos.regla.exactitud) }} / {{ pct(seg.modelos.regresion_logistica.exactitud) }} / {{ pct(seg.modelos.bosque_aleatorio.exactitud) }} | Igual |
{% if rec.get("simulados") %}| Cielos simulados con ≥ 10 estrellas reconocidos | {{ pct(rec.simulados.tasa_10) }} de {{ rec.simulados.casos_10 }} (meta ≥ 95 %) | `make evaluar` |
| Todos los simulados / equivocados | {{ pct(rec.simulados.tasa) }} de {{ rec.simulados.casos }} / **{{ rec.simulados.equivocados }}** | Igual |
| Error de lo dibujado | {{ "%.2f"|format(rec.simulados.error_px_medio) }} px de 1 024 | Igual |
{% endif %}{% if rec.get("reales") %}| Fotos reales con constelación en el título | {{ rec.reales.constelacion_correcta }} correctas de las que reconoció; nunca una equivocada | Igual |
{% endif %}| Pruebas automáticas | {{ pruebas.resumen[0][2] + pruebas.resumen[1][2] if pruebas.resumen else "—" }} pasan | `make test` |

**Los 4 objetivos y cómo quedaron:**

{% for o in obj.especificos %}- **{{ o.id }} {{ o.titulo }}:** {{ logros[o.id][0] }} → **{{ {True: "cumple", False: "no cumple", None: "pendiente"}[logros[o.id][1]] }}**.
{% endfor %}

## 2. Guion de la presentación (unos 10 minutos)

1. **(1 min) El problema.** Una foto del cielo no dice qué estrellas son; además salen techos, árboles y focos, y la brújula del celular se equivoca 10 a 20°.
2. **(1 min) Cliente-servidor.** Abre la dirección pública desde el celular (por datos móviles, no wifi de la escuela). Di: «esto no corre en mi laptop: el navegador descarga la interfaz del servidor en AWS; el servidor calcula y el navegador solo dibuja».
3. **(3 min) Demostración.** Pantalla **Analizar** → ejemplo «Orión y la Vía Láctea». Muestra las capas: apaga y prende constelaciones, «Lo que no es cielo», «Puntos de luz detectados». Abre **«¿Cómo lo hizo?»** y recorre los 5 pasos con esa foto. Luego «Una foto de día»: el sistema dice por qué no sirve (no inventa).
4. **(2 min) La inteligencia.** Pantalla **Cómo funciona**: la tabla de los 4 modelos (aprendizaje automático), el reconocimiento con triángulos y Bayes (IA), la lógica difusa de la calidad del cielo.
5. **(1 min) La base de datos.** DBeaver por túnel (o el admin de Django): las 9 tablas, el diagrama entidad-relación, una consulta (sección 5).
6. **(1 min) El documento.** Todo lo que dice se genera del sistema real; `make coherencia` lo comprueba.
7. **(1 min) Cierre.** Las metas y lo medido (tabla de objetivos). Lo que falta (las limitaciones del capítulo 15).

**Si hay tiempo:** toma una foto en vivo con «Tomar foto con la cámara» (solo funciona de noche con estrellas: si es de día, usa los ejemplos).

## 3. Cada paso en un minuto

### Paso 1 · Leer la foto
{{ paso(1, "4.5cm") }}

**Qué decir:** «El celular guarda en la foto la fecha, la hora y el GPS (EXIF). Si se toma con el botón de cámara, el navegador agrega la brújula, la inclinación y el giro. La foto se reduce a 1 024 px; al reducir se promedia el ruido. **La foto nunca se guarda.**»
**Dónde:** `{{ donde("backend/sothix/services/ia/metadatos.py", "def leer_metadatos") }}` y `{{ donde("backend/sothix/services/ia/metadatos.py", "def preparar") }}`.

### Paso 2 · Separar el cielo (visión y aprendizaje automático)
{{ paso(2, "4.5cm") }}

**Qué decir:** «La foto se parte en cuadritos de 32 × 32 px y un modelo dice cuáles son cielo. Comparamos tres modelos contra una regla escrita a mano, con fotos que nunca vieron: ganó la red convolucional con {{ pct(seg.modelos.red_convolucional.exactitud) }}. El bosque aleatorio sacó {{ pct(seg.modelos.bosque_aleatorio.en_entrenamiento.exactitud) }} con las fotos de entrenamiento pero {{ pct(seg.modelos.bosque_aleatorio.exactitud) }} con las nuevas: eso es sobreajuste. Separamos las fotos de prueba **por foto**, no por cuadrito, para no hacer trampa.»
**Dónde:** la red `{{ donde("backend/sothix/services/ia/segmentacion.py", "def _red") }}`; entrenar `{{ donde("backend/sothix/services/ia/segmentacion.py", "def entrenar") }}`; la limpieza `{{ donde("backend/sothix/services/ia/segmentacion.py", "def limpiar") }}`; el comando `{{ donde("backend/sothix_web/management/commands/entrenar_segmentacion.py", "class Command") }}`.

### Paso 3 · Encontrar las estrellas (visión por computadora)
{{ paso(3, "4.5cm") }}

**Qué decir:** «Se resta el fondo (mediana por bloques), se mide el ruido con la MAD, se marca lo que sobresale 5σ, se agrupan las manchas y se quedan solo las pequeñas, redondas y de un pico. El centro es el centro de masa del brillo, con precisión de fracción de píxel.»
**Dónde:** `{{ donde("backend/sothix/services/ia/deteccion.py", "def detectar") }}`.

### Paso 4 · Reconocer las estrellas (inteligencia artificial)
{{ paso(4, "4.5cm") }}

**Qué decir:** «Tres estrellas forman un triángulo que no cambia aunque gires la cámara. Del catálogo guardamos {{ num(catalogo.triangulos) }} triángulos en un árbol KD. Cada triángulo de la foto que se parece a uno del catálogo propone una orientación (algoritmo de Kabsch, con SVD). Para decidir usamos el teorema de Bayes: solo aceptamos si es mil millones de veces más probable que la casualidad. Luego afinamos con mínimos cuadrados. Es lo que hace el rastreador estelar de un satélite.»
**Dónde:** índice `{{ donde("backend/sothix/services/ia/reconocimiento.py", "def indice") }}`; Kabsch `{{ donde("backend/sothix/services/ia/reconocimiento.py", "def _kabsch") }}`; Bayes `{{ donde("backend/sothix/services/ia/reconocimiento.py", "p0 = min") }}`; umbral `{{ donde("backend/sothix/services/ia/reconocimiento.py", "^UMBRAL_CIEGAS") }}`; ajuste `{{ donde("backend/sothix/services/ia/reconocimiento.py", "def _ajustar") }}`.

### Paso 5 · Dibujar y evaluar (inteligencia artificial)
{{ paso(5, "4.5cm") }}

**Qué decir:** «Con la orientación y el lente, cada cosa del cielo cae en un píxel (modelo de cámara de agujero). El servidor manda las líneas en píxeles y el navegador solo las traza. La calidad del cielo sale de lógica difusa: el alcance (la estrella más débil) y el brillo del fondo pertenecen en cierto grado a conjuntos como "bajo" o "medio"; 7 reglas dan urbano, suburbano, rural o muy oscuro.»
**Dónde:** capas `{{ donde("backend/sothix/services/ia/superposicion.py", "def capas") }}`; reglas difusas `{{ donde("backend/sothix/services/ia/calidad.py", "^REGLAS") }}`; evaluación `{{ donde("backend/sothix/services/ia/calidad.py", "def evaluar") }}`; todo unido `{{ donde("backend/sothix/services/ia/analisis.py", "def analizar") }}`.

## 4. Las preguntas probables del profe

**1. ¿Qué es cliente-servidor y dónde está aquí?** El servidor (máquina EC2 de AWS) tiene Django, Oracle y Caddy en tres contenedores y hace todo el cálculo. El cliente es el navegador: descarga la interfaz React del servidor, envía la foto y dibuja la respuesta. Archivo: `deploy/docker-compose.yml`.

**2. ¿Por qué no corre en tu computadora?** Corre en AWS para que cualquiera la use desde internet con HTTPS. En la laptop también corre (para desarrollar), con los mismos contenedores.

**3. ¿Qué hace la inteligencia artificial y qué hace el aprendizaje automático?** Aprendizaje automático: el paso 2 (los modelos aprenden de fotos marcadas). Inteligencia artificial: el paso 4 (búsqueda de hipótesis con un índice y decisión probabilística con Bayes) y el paso 5 (lógica difusa). Visión por computadora: pasos 2 y 3.

**4. ¿Por qué triángulos?** Porque sus lados (ángulos entre estrellas) no cambian si la cámara gira o se mueve: se pueden buscar en el catálogo sin saber hacia dónde apuntaba.

**5. ¿Qué es un árbol KD?** Una estructura que divide el espacio en mitades para encontrar los vecinos más cercanos sin revisar todos los elementos. Aquí busca triángulos con lados parecidos entre {{ num(catalogo.triangulos) }}.

**6. ¿Cómo sabes que no se equivoca?** Con Bayes: comparamos «coinciden de verdad» contra «coinciden por casualidad» y pedimos que la primera sea 10⁹ veces más probable. En {{ rec.simulados.casos if rec.get("simulados") else 300 }} cielos simulados hubo {{ rec.simulados.equivocados if rec.get("simulados") else 0 }} equivocados; en fotos reales, cuando reconoce, la constelación del título siempre está.

**7. ¿Por qué no reconoce algunas fotos?** Porque tienen menos de unas 10 estrellas visibles, están movidas o el cielo está muy iluminado. Preferimos «no pude reconocer» a inventar.

**8. ¿Qué aprende el modelo del paso 2?** A decir, para cada cuadrito de 32 px, si es cielo o no, a partir de color, brillo, textura, puntos de luz, altura en la foto y vecinos (la red convolucional lo aprende sola de los píxeles).

**9. ¿Cómo entrenaste? ¿Con qué datos?** Con {{ fotos.total }} fotos de Wikimedia Commons con licencia libre{% if fotos.por_fuente.get("propia") %} y {{ fotos.por_fuente.propia }} nuestras{% endif %}, marcadas cuadrito por cuadrito en la pantalla «Fotos de entrenamiento». {{ seg.fotos_entrenamiento }} para entrenar y {{ seg.fotos_prueba }} para probar, separadas por foto.

**10. ¿Qué es sobreajuste?** Que el modelo memoriza los datos de entrenamiento y falla con datos nuevos. Se ve en el bosque aleatorio: {{ pct(seg.modelos.bosque_aleatorio.en_entrenamiento.exactitud) }} contra {{ pct(seg.modelos.bosque_aleatorio.exactitud) }}.

**11. ¿Qué son exactitud, precisión, sensibilidad e IoU?** Exactitud: cuadritos bien clasificados. Precisión: de lo que dijo cielo, cuánto lo era. Sensibilidad: del cielo real, cuánto encontró. IoU: intersección sobre unión de la zona de cielo real y la predicha.

**12. ¿Cómo mides el reconocimiento si no sabes la respuesta en una foto real?** Con un simulador que dibuja cielos con una orientación elegida (como Stellarium): como sé la orientación, sé qué estrella es cada punto. Archivo: `{{ donde("backend/sothix/services/ia/simulador.py", "def simular") }}`.

**13. ¿Copiaste Stellarium?** No. Stellarium es GPL y no usamos su código. Reproducimos la idea con datos abiertos: estrellas y figuras de d3-celestial (BSD-3) y planetas con astropy.

**14. ¿Qué es la lógica difusa aquí?** En lugar de cortes duros («más de 20 estrellas = rural»), cada medida pertenece en un grado de 0 a 1 a conjuntos con forma de trapecio; las reglas se activan con el mínimo de los grados y el resultado es el promedio pesado (Sugeno).

**15. ¿Qué guarda la base? ¿Guarda las fotos?** Nunca guarda la foto del usuario: solo el resultado en `analisis` y sus estrellas y constelaciones reconocidas. El lugar, solo con permiso y redondeado a 0.1°. Archivo: `{{ donde("backend/sothix/routers/analisis.py", "round\\(reg\\[.lat.\\], 1\\)") }}`.

**16. ¿Por qué Django y no otro ORM?** Django trae ORM, migraciones, admin y sesiones; usamos solo su ORM (en la versión 5 había dos y lo simplificamos). Modelos: `{{ donde("backend/sothix_web/models.py", "class Analisis") }}`.

**17. ¿Cómo proteges el servidor?** HTTPS con Let's Encrypt, solo puertos 80 y 443 abiertos, SSH solo desde nuestra IP, Oracle sin salida a internet (`{{ donde("deploy/docker-compose.yml", "127.0.0.1:1521") }}`), secretos solo en `.env` del servidor, la API sin privilegios de administrador, contraseñas con scrypt y bloqueo de 15 minutos tras 5 intentos.

**18. ¿Qué pasa si se reinicia la máquina?** Los contenedores tienen `restart: unless-stopped`; la API espera a Oracle, aplica migraciones y arranca sola (`{{ donde("deploy/iniciar_api.sh", "migrate") }}`).

**19. ¿Cuánto tarda y cuánto cuesta?** El análisis tarda unos segundos{% if servidor.get("fotos") %} (máximo {{ "%.1f"|format(servidor.segundos_max) }} s medido en AWS){% endif %}. La máquina cuesta unos 0.10 USD por hora, pagados con los créditos de la cuenta nueva; se apaga después de la calificación.

**20. ¿Cómo sabes que el documento coincide con el sistema?** El PDF se genera leyendo Oracle, la API y las métricas; `make coherencia` compara tablas, rutas, diagramas, archivos citados y objetivos, y falla si algo no coincide.

**21. ¿Qué mejorarías?** Más fotos propias de celular en México; reconocer con 5 a 9 estrellas usando cuadriláteros; marcar satélites y aviones.

## 5. Mostrar la base de datos

**Con DBeaver por túnel al servidor:** en una terminal `scripts/desplegar.sh tunel` (déjala abierta). En DBeaver: Host `127.0.0.1`, puerto `15210`, Service Name `{{ e.ORACLE_SERVICE }}`, usuario `{{ e.ORACLE_READONLY_USER }}` y la contraseña de `ORACLE_READONLY_PASSWORD` del `.env` **del servidor**.

**En local:** `make sql` y luego las consultas guiadas: `scripts/sql.sh scripts/sql/consultas.sql` (cuántas filas por tabla, las estrellas más brillantes, las últimas fotos analizadas, los modelos y cuál está activo).

**Qué señalar en el diagrama entidad-relación:** las 3 zonas (catálogo, análisis, aprendizaje); una constelación tiene muchas estrellas; un análisis tiene muchas estrellas reconocidas, cada una apunta a una estrella del catálogo; un modelo se usa en muchos análisis.

## 6. Si algo falla durante la presentación

| Falla | Qué hacer |
|---|---|
| No hay internet en el salón | Usa los datos del celular como módem, o enseña el sistema local (`make demo`) y explica que es el mismo |
| El servidor de AWS no responde | `scripts/desplegar.sh estado` muestra los contenedores; mientras, usa el local |
| Una foto tomada en vivo no se reconoce | Es lo esperado con pocas estrellas: explica que no inventa y usa un ejemplo |
| Pregunta que no sabes | «Está en el archivo …» y ábrelo: cada respuesta de esta guía trae su archivo y línea |

**Antes de salir de casa:** `make test`, `make coherencia`, abrir la dirección pública en el celular, `make respaldo-servidor`, cargar la laptop y llevar este PDF y el de comandos.
