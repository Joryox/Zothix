# Visión, aprendizaje automático e inteligencia artificial

Este capítulo explica cada uno de los 5 pasos: qué problema resuelve, qué técnica usa, por qué, y cuánto acierta. Las figuras son **la salida real del sistema** con una fotografía de ejemplo (la del botón de ejemplo «Orión y la Vía Láctea» de la pantalla Analizar), generadas por `backend/docgen/pasos.py`.

{% set p = pasos %}
{% if p %}
**La fotografía de ejemplo.** Orión y la Vía Láctea sobre un campo con árboles ({{ p.credito }}). Se subió sin fecha, sin lugar y sin sensores, como una foto que llegó por mensajería. El sistema la reconoció «{{ p.modo }}» en {{ "%.1f"|format(p.segundos) }} segundos: *«{{ p.mensaje }}»*
{% endif %}

| Paso | Materia | Técnica principal | Archivo |
|---|---|---|---|
| 1. Leer la foto | — | Metadatos EXIF y sensores | `metadatos.py` |
| 2. Separar el cielo | Visión por computadora y aprendizaje automático | Clasificación supervisada: regresión logística, bosque aleatorio, red convolucional | `segmentacion.py` |
| 3. Encontrar las estrellas | Visión por computadora | Fondo, umbral, componentes conexas, centroides | `deteccion.py` |
| 4. Reconocer las estrellas | Inteligencia artificial | Búsqueda con árbol KD, rotación por SVD, decisión con Bayes, mínimos cuadrados | `reconocimiento.py` |
| 5. Dibujar y evaluar | Inteligencia artificial | Proyección de cámara y lógica difusa | `superposicion.py`, `calidad.py` |

## Paso 1 · Leer la foto

**Qué resuelve.** Para dibujar planetas, Luna y horizonte hay que saber cuándo y dónde se tomó la foto; para reconocer más rápido conviene saber hacia dónde apuntaba.

**Cómo.** El celular guarda dentro de cada foto unos datos llamados **EXIF**: la fecha y la hora, la ubicación del GPS, la marca de la cámara y la distancia focal del lente (de ella sale cuánto cielo abarca la foto). Cuando la foto se toma con el botón de cámara del sistema, el navegador agrega lo que miden los sensores: hacia dónde apuntaba (brújula), qué tan arriba (inclinación) y qué tan girado estaba el celular (giro). Lo que el usuario escribe en el formulario manda sobre el EXIF.

Después la foto se endereza según el EXIF y **se reduce a 1 024 píxeles de lado largo**. Al reducir, cada píxel nuevo promedia varios de la foto original: el ruido baja y las estrellas débiles se distinguen mejor. Se aceptan JPEG, PNG y WebP de hasta 60 millones de píxeles; las fotos HEIC del iPhone se rechazan con un mensaje que dice cómo cambiar el formato.

## Paso 2 · Separar el cielo

**Qué resuelve.** Un foco, una ventana o el borde brillante de un techo parecen estrellas. Si se buscaran estrellas en toda la foto, el paso 4 recibiría puntos falsos.

**Cómo.** La foto se parte en **cuadritos de {{ ia.bloque }} × {{ ia.bloque }} píxeles** (32 columnas por 24 filas en una foto de 4:3) y un modelo decide, para cada cuadrito, si es «cielo» o «no es cielo». Es **aprendizaje automático supervisado**: las respuestas correctas las marcó una persona en la pantalla «Fotos de entrenamiento» (tabla `bloque_etiquetado`).

{% if p %}<div class="pasos">{{ paso_img(1, "Paso 1: la fotografía de ejemplo, reducida a " ~ p.ancho ~ " × " ~ p.alto ~ " px") }}{{ paso_img(2, "Paso 2: en rojo, los cuadritos que el modelo marcó como «no cielo» (" ~ p.modelo|lower ~ ")") }}</div>{% endif %}

**Los datos.** {{ fotos.total }} fotografías con licencia libre de Wikimedia Commons{% if fotos.por_fuente.get("propia") %} y {{ fotos.por_fuente.propia }} tomadas por el equipo{% endif %}, de escenas con árboles ({{ fotos.por_escena.arboles|default(0) }}), edificios ({{ fotos.por_escena.edificios|default(0) }}), nubes ({{ fotos.por_escena.nubes|default(0) }}), cielo despejado ({{ fotos.por_escena.despejado|default(0) }}), techos ({{ fotos.por_escena.techo|default(0) }}) y otras ({{ fotos.por_escena.otra|default(0) }}). Se separan **por fotografía**: {{ seg.fotos_entrenamiento }} para entrenar ({{ num(seg.cuadritos_entrenamiento) }} cuadritos) y {{ seg.fotos_prueba }} para probar ({{ num(seg.modelos.regla.cuadritos) }} cuadritos). Nunca se mezclan cuadritos de una misma foto entre los dos conjuntos; si se mezclaran, el modelo «reconocería» la foto en lugar de aprender qué es el cielo, y la medición saldría inflada.

**Los cuatro modelos comparados:**

0. **Regla escrita a mano** (línea base, sin aprendizaje): un cuadrito es cielo si sus píxeles son lisos, tienen color de cielo y están unidos al borde de arriba de la foto.
1. **Regresión logística:** una suma pesada de {{ ia.medidas }} medidas del cuadrito (color, brillo, textura, cuántos puntos de luz tiene, a qué altura de la foto está y cómo son sus vecinos), pasada por una curva en forma de S que da una probabilidad.
2. **Bosque aleatorio:** 200 árboles de decisión de hasta 16 niveles; cada uno aprende con una parte de los datos y al final votan.
3. **Red neuronal convolucional:** en lugar de medidas elegidas a mano, aprende sola qué mirar en la foto reducida, incluyendo lo que rodea a cada cuadrito (ve hasta unos 30 cuadritos a la redonda). Tiene unos 110 000 parámetros y se entrena 40 épocas con el optimizador Adam; en cada época las fotos se voltean y se les cambia el brillo al azar (aumento de datos), para que aprenda que un techo es techo aunque la foto salga más clara o más oscura.

Al final, una limpieza quita islas sueltas de cielo y tapa huecos de uno o dos cuadritos (una estrella muy brillante o un foco).

**Los resultados**, con las {{ seg.fotos_prueba }} fotografías de prueba que ningún modelo vio al entrenar:

{{ tabla("Separación del cielo: los cuatro modelos medidos con las mismas fotografías de prueba", ["Modelo", "Exactitud", "IoU", "Precisión", "Sensibilidad", "Exactitud al entrenar", "Entrenar", "Por foto"], filas_modelos(), clase="compacta") }}

Cómo se leen: la **exactitud** es la fracción de cuadritos bien clasificados; la **precisión**, de lo que el modelo llamó cielo, cuánto lo era; la **sensibilidad**, del cielo real, cuánto encontró; el **IoU** (intersección sobre unión) compara la zona de cielo real con la predicha: 1 es idéntica. La columna «Exactitud al entrenar» sirve para ver el **sobreajuste**: el bosque aleatorio acierta {{ pct(seg.modelos.bosque_aleatorio.en_entrenamiento.exactitud) }} con las fotos que ya vio pero {{ pct(seg.modelos.bosque_aleatorio.exactitud) }} con las nuevas; memorizó en lugar de generalizar. La red convolucional tiene la menor diferencia y la mejor exactitud, por eso es el modelo activo.

{% set mc = seg.modelos[seg.activo] %}
{{ tabla("Matriz de confusión del modelo activo (cuadritos de las fotografías de prueba)", ["Realidad", "El modelo dijo «no cielo»", "El modelo dijo «cielo»"], [["No cielo", num(mc.matriz[0][0]), num(mc.matriz[0][1])], ["Cielo", num(mc.matriz[1][0]), num(mc.matriz[1][1])]], clase="compacta") }}

{{ tabla("Exactitud por tipo de escena en las fotografías de prueba", enc_escenas, filas_escenas(), clase="compacta") }}

La regla escrita a mano falla sobre todo con techos y cielos despejados: confunde un techo liso y oscuro con cielo. Los modelos aprendidos usan además la textura, los puntos de luz y lo que hay alrededor, y suben de {{ pct(seg.modelos.regla.exactitud) }} a {{ pct(mc.exactitud) }}.

## Paso 3 · Encontrar las estrellas

**Qué resuelve.** Saber dónde está cada estrella de la foto, con precisión de una fracción de píxel, y qué tan brillante es.

**Cómo.** Es visión por computadora clásica, la idea del programa astronómico SExtractor:

1. **Fondo.** Se toma la mediana del brillo en cuadros de 32 × 32 píxeles (la mediana ignora las pocas estrellas de cada cuadro) para estimar el resplandor del cielo, que cambia de un lado a otro de la foto, y se resta. Queda solo lo que sobresale del fondo.
2. **Ruido.** Se mide con la MAD (mediana de las desviaciones absolutas): σ ≈ 1.4826 · MAD. A diferencia de la desviación estándar, unas cuantas estrellas brillantes no la inflan.
3. **Umbral.** Todo píxel que sobresale más de 5σ es candidato; los vecinos se agrupan en manchas (componentes conexas).
4. **Filtro.** Una estrella es una mancha pequeña, redonda y con un solo pico. Se descartan las grandes (Luna, focos, ventanas), las alargadas (cables, orillas de techos, rastros de aviones), las de varios picos (nubes iluminadas) y las que caen fuera del cielo que marcó el paso 2.
5. **Medida.** El centro de cada estrella es el centro de masa de su brillo y su brillo es la suma de lo que sobresale. Se ordenan de la más brillante a la más débil.

{% if p %}<div class="pasos">{{ paso_img(3, "Paso 3: los puntos de luz encontrados dentro del cielo (se muestran los 300 más brillantes)") }}{{ paso_img(4, "Paso 4: las " ~ p.estrellas ~ " estrellas reconocidas, con el nombre de las más brillantes") }}</div>{% endif %}

## Paso 4 · Reconocer las estrellas

**Qué resuelve.** Decir qué estrella del catálogo es cada punto y, con eso, hacia dónde apuntaba exactamente la cámara. Es el mismo problema que resuelve el **rastreador estelar** de un satélite para saber hacia dónde mira.

**Por qué triángulos.** Tres estrellas forman un triángulo. Aunque la cámara se gire o se mueva, ese triángulo en el cielo no cambia: sus tres lados (los ángulos entre las estrellas) son siempre los mismos. Así, un triángulo de la foto se puede buscar en el catálogo sin saber hacia dónde apuntaba la cámara.

**Cómo:**

1. **Índice.** Del catálogo se arman {{ num(catalogo.triangulos) }} triángulos con las estrellas hasta magnitud {{ ia.mag_indice|int }} y se guardan en un **árbol KD** (KD-tree): una estructura que encuentra los triángulos parecidos a uno dado sin revisarlos uno por uno. Se arma en memoria al arrancar, en menos de un segundo.
2. **Hipótesis.** Con las {{ ia.n_triangulo }} estrellas más brillantes de la foto se forman sus triángulos. Para medir sus lados en grados hay que suponer cuánto cielo abarca la foto (de 30 a 110°, empezando por los 70° típicos de un celular, o el valor del EXIF). Cada triángulo de la foto que se parece a uno del catálogo propone una orientación de la cámara: la rotación que lleva un triángulo sobre el otro, calculada con el **algoritmo de Kabsch** (usa la descomposición SVD de una matriz de 3 × 3).
3. **Decisión con el teorema de Bayes.** Con cada orientación propuesta se mira si las demás estrellas de la foto caen sobre estrellas del catálogo. Si la orientación fuera falsa, una estrella caería cerca de una del catálogo solo por casualidad, con probabilidad p₀ = (número de estrellas del catálogo) × r² / 4, donde r es el radio de búsqueda: la fracción del cielo que cubren. Si es verdadera, con probabilidad p₁ = 0.5. Cada coincidencia multiplica las posibilidades a favor por p₁/p₀ y cada falta por (1 − p₁)/(1 − p₀). **Se acepta solo si la orientación es al menos mil millones de veces (10⁹) más probable que la casualidad**, o un millón (10⁶) si la brújula del celular ya apuntaba a menos de {{ ia.distancia_pista|int }}° de ahí. Si no se llega, el sistema dice «no pude reconocer».
4. **Ajuste fino.** Con todas las estrellas que coinciden se corrigen la orientación, la distancia focal y la distorsión del lente por **mínimos cuadrados**, para que lo que se dibuje caiga en el píxel correcto.

{% if p and p.centro %}En la foto de ejemplo, la orientación ganadora explicó {{ p.estrellas }} estrellas de {{ p.constelaciones|length }} constelaciones; el centro de la foto apunta a {{ p.centro.constelacion_nombre }} (ascensión recta {{ "%.1f"|format(p.centro.ra) }}°, declinación {{ "%.1f"|format(p.centro.dec) }}°).{% endif %}

**Cómo se midió.** Con fotos reales no se sabe la respuesta exacta, así que el reconocimiento se mide con **cielos simulados** (`backend/sothix/services/ia/simulador.py`): el simulador elige una orientación al azar, un lente de 45 a 85°, una distorsión, un cielo de ciudad o de campo (hasta magnitud 2.8 a 5.5), error en la posición y puntos falsos (ruido, focos, aviones), y dibuja lo que vería un celular. Como el simulador eligió la orientación, se sabe qué estrella es cada punto. Un reconocimiento cuya orientación se aleja más de {{ rec.error_maximo_grados|default(1.0) }}° de la verdadera cuenta como **equivocado**. Las cifras salen de `python manage.py evaluar` con semilla fija ({{ rec.semilla|default(7) }}); con la misma semilla dan lo mismo.

{% if rec.get("simulados") %}
{{ tabla("Reconocimiento medido con cielos simulados", ["Prueba", "Cielos", "Reconocidos", "Con 10 o más estrellas", "Equivocados", "Error medio (px)", "Tiempo medio"], filas_rec(), clase="compacta") }}

{{ tabla("Cielos simulados reconocidos a ciegas, según cuántas estrellas se ven", ["Estrellas visibles", "Cielos", "Reconocidos"], filas_por_estrellas(), clase="compacta") }}

Con 10 o más estrellas el reconocimiento es casi seguro; con 5 a 9 hay pocos triángulos y el sistema prefiere no responder. En ningún caso aceptó una orientación equivocada: el umbral de Bayes está puesto para eso. {% if rec.get("con_techos") %}Con techo y foco dibujados, los pasos 2, 3 y 4 juntos reconocieron {{ pct(rec.con_techos.tasa) }} de los cielos; el modelo de separación coincidió con el cielo dibujado con un IoU de {{ "%.3f"|format(rec.con_techos.iou_cielo) }}.{% endif %}
{% endif %}

{% if rec.get("reales") and rec.reales.fotos %}
**Con fotografías reales.** Se analizaron {{ rec.reales.fotos }} fotografías (las de `tests/fotos/cielo` y las de entrenamiento de Wikimedia, muchas de ellas con poco cielo, de día o nubladas) y se reconocieron {{ rec.reales.reconocidas }}. En {{ rec.reales.con_constelacion_esperada }} de ellas el título dice qué constelación aparece («Orion over…»); {% set con_titulo = rec.reales.lista|selectattr("esperada")|list %}{% set reconocidas_titulo = con_titulo|selectattr("reconocida")|list %}el sistema reconoció {{ reconocidas_titulo|length }} y **en todas ellas la constelación del título estaba entre las reconocidas** ({{ rec.reales.constelacion_correcta }} de {{ reconocidas_titulo|length }}). Las que no reconoció son fotos con pocas estrellas visibles, movidas o con el cielo muy iluminado: dijo «no pude reconocer» en lugar de inventar. En la computadora del equipo, la foto real más lenta tardó {{ "%.1f"|format(rec.reales.lista|map(attribute="segundos")|max) }} segundos.

{{ tabla("Fotografías reales cuyo título nombra una constelación", ["Fotografía", "Según el título", "Reconocida", "Constelaciones reconocidas", "¿Incluye la del título?"], filas_reales(), clase="compacta") }}
{% endif %}

## Paso 5 · Dibujar y evaluar

**Qué resuelve.** Mostrar sobre la foto lo que hay en ella, en su lugar exacto, y decir qué tan bueno es el cielo de la foto para observar.

**Dibujar.** Con la orientación de la cámara y su lente, cualquier dirección del cielo cae en un píxel exacto de la foto (**modelo de cámara de agujero**, el de la visión por computadora clásica): u = cₓ + f·X/Z, v = c_y + f·Y/Z, con la distorsión del lente r·(1 + k₁·r²). Así se calculan:

- Las líneas de las constelaciones, partidas en tramos de medio grado para que se curven igual que la imagen del lente.
- Los nombres de las constelaciones y de las estrellas más brillantes.
- Los planetas y la Luna, si se sabe la fecha (los calcula astropy con su efeméride interna, sin internet).
- El horizonte y los puntos cardinales, si se saben la fecha y el lugar.

El servidor manda todo en píxeles y el navegador solo traza. El error medio de lo dibujado se mide con los cielos simulados (columna «Error medio» de la tabla anterior) y con las estrellas reconocidas de cada foto real.

{% if p %}<div class="pasos">{{ paso_img(5, "Paso 5: el resultado, con líneas y nombres de constelaciones y estrellas (sin fecha ni lugar no hay planetas ni horizonte)", "11cm", "16cm") }}</div>{% endif %}

**Evaluar la calidad del cielo con lógica difusa.** Se usan dos medidas de la propia foto:

1. **Alcance:** la estrella más débil que se alcanza a ver (su magnitud; más grande es más débil). Sale de comparar el brillo medido de las estrellas reconocidas con su magnitud del catálogo: m = cero − 2.5·log₁₀(brillo). Con esa regla calibrada se calcula la magnitud de las estrellas más débiles detectadas.
2. **Fondo:** el brillo del fondo del cielo (0 negro, 1 blanco), medido solo donde hay cielo.

La **lógica difusa** evita los cortes duros («más de 20 estrellas es cielo rural»): cada medida pertenece en cierto grado (de 0 a 1) a conjuntos con nombre, con forma de trapecio. Por ejemplo, un alcance de magnitud 3.0 es «bajo» en grado 0.5 y «medio» en grado 0.5.

| Medida | Conjuntos (trapecios a, b, c, d) |
|---|---|
| Alcance (magnitud) | bajo hasta 2.5–3.5 · medio 2.5–3.5 a 4.5–5.5 · alto desde 4.5–5.5 |
| Fondo (0 a 1) | oscuro hasta 0.08–0.18 · medio 0.08–0.18 a 0.30–0.45 · claro desde 0.30–0.45 |

Las reglas son: *si el fondo es claro, el cielo es urbano*; *si el alcance es bajo y el fondo medio, urbano*; *medio y medio, suburbano*; *alto y medio, rural*; *bajo y oscuro, suburbano*; *medio y oscuro, rural*; *alto y oscuro, muy oscuro*. Cada regla se activa con la fuerza de su condición (el mínimo de los grados, que es el «Y» difuso) y el índice final, de 0 (ciudad) a 1 (sin luz artificial), es el promedio de los valores de sus conclusiones (urbano {{ ia.valor.urbano }}, suburbano {{ ia.valor.suburbano }}, rural {{ ia.valor.rural }}, muy oscuro {{ ia.valor["muy oscuro"] }}) pesado por esas fuerzas: la defuzzificación de tipo Sugeno.{% if p and p.calidad %} La foto de ejemplo dio un índice de {{ "%.2f"|format(p.calidad.indice) }}: cielo **{{ p.calidad.categoria }}**.{% endif %}

{{ nota("La calidad del cielo es una estimación, no una medición calibrada: depende de la cámara, del tiempo de exposición, de las nubes y de la Luna. Por eso se presenta como categoría y no como un número de magnitudes por segundo de arco cuadrado.", "Límite") }}

## Dónde está la inteligencia artificial

| Técnica | Materia | Dónde | Para qué |
|---|---|---|---|
| Clasificación supervisada (regresión logística, bosque aleatorio) | Aprendizaje automático | `segmentacion.py` | Separar el cielo con medidas de cada cuadrito |
| Red neuronal convolucional | Aprendizaje automático y visión | `segmentacion.py` | Separar el cielo aprendiendo qué mirar |
| Procesamiento de imágenes (fondo, umbral, componentes conexas) | Visión por computadora | `deteccion.py` | Encontrar las estrellas |
| Búsqueda en espacio de hipótesis con índice (árbol KD) | Inteligencia artificial | `reconocimiento.py` | Proponer orientaciones a partir de triángulos |
| Razonamiento probabilístico (teorema de Bayes) | Inteligencia artificial | `reconocimiento.py` | Aceptar o rechazar cada orientación |
| Optimización (SVD, mínimos cuadrados) | Visión por computadora | `reconocimiento.py`, `camara.py` | Calcular y afinar la orientación y el lente |
| Lógica difusa | Inteligencia artificial | `calidad.py` | Calificar la calidad del cielo |
