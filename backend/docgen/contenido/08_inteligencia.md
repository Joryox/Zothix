# Visión, aprendizaje automático e inteligencia artificial

Este capítulo explica cada uno de los 6 pasos: qué problema resuelve, qué técnica usa, por qué, y cuánto acierta. Las figuras son **la salida real del sistema** con una fotografía de ejemplo (la del botón de ejemplo «Orión y la Vía Láctea» de la pantalla Analizar), generadas por `backend/docgen/pasos.py`.

{% set p = pasos %}
{% if p %}
**La fotografía de ejemplo.** Orión y la Vía Láctea sobre un campo con árboles ({{ p.credito }}). Se subió sin fecha, sin lugar y sin sensores, como una foto que llegó por mensajería. El sistema la reconoció «{{ p.modo }}» en {{ "%.1f"|format(p.segundos) }} segundos: *«{{ p.mensaje }}»*
{% endif %}

| Paso | Materia | Técnica principal | Archivo |
|---|---|---|---|
| 1. Leer la foto | — | Metadatos EXIF y sensores | `metadatos.py` |
| 2. Separar el cielo | Visión por computadora y aprendizaje automático | Clasificación supervisada: regresión logística, bosque aleatorio, red convolucional | `segmentacion.py` |
| 3. Encontrar las estrellas | Visión por computadora y aprendizaje automático | Diferencia de gaussianas, umbral, componentes conexas, centroides; de día, tres redes convolucionales pequeñas para el Sol | `deteccion.py`, `sol.py` |
| 4. Reconocer las estrellas | Inteligencia artificial | Búsqueda con árbol KD, rotación por SVD, decisión con Bayes, mínimos cuadrados; reglas para la Luna, el Sol y los planetas | `reconocimiento.py`, `cuerpos.py` |
| 5. Dibujar y evaluar | Visión por computadora e inteligencia artificial | Proyección de cámara y lógica difusa | `superposicion.py`, `calidad.py` |
| 6. Explicar y recomendar | Inteligencia artificial | Sistema experto: hechos, base de conocimientos y motor de reglas | `explicacion.py`, `recomendacion.py` |

## Paso 1 · Leer la foto

**Qué resuelve.** Para dibujar planetas, Luna y horizonte hay que saber cuándo y dónde se tomó la foto; para reconocer más rápido conviene saber hacia dónde apuntaba.

**Cómo.** El celular guarda dentro de cada foto unos datos llamados **EXIF**: la fecha y la hora, la ubicación del GPS, la marca de la cámara y la distancia focal del lente (de ella sale cuánto cielo abarca la foto). Cuando la foto se toma con «Apuntar al cielo», el navegador agrega lo que medía el celular en ese instante: la hora, el lugar, hacia dónde apuntaba (brújula), qué tan arriba (inclinación) y qué tan ladeado estaba (giro). Lo que el usuario escribe en el formulario manda sobre el EXIF.

La brújula no señala el norte verdadero, sino el magnético: en Huixquilucan se aparta unos 4° y en Tijuana, 11°. El servidor calcula esa diferencia para cada lugar con un modelo del campo magnético de la Tierra (`declinacion_magnetica`, en `backend/sothix/services/ia/camara.py`) y el navegador la suma.

Después la foto se endereza según el EXIF y **se reduce a 1 024 píxeles de lado largo**. Al reducir, cada píxel nuevo promedia varios de la foto original: el ruido baja y las estrellas débiles se distinguen mejor. Se aceptan JPEG (también los de celular con HDR, que traen una segunda imagen adentro), PNG y WebP de hasta 60 millones de píxeles; las fotos HEIC del iPhone se rechazan con un mensaje que dice cómo cambiar el formato.

## Paso 2 · Separar el cielo

**Qué resuelve.** Un foco, una ventana o el borde brillante de un techo parecen estrellas. Si se buscaran estrellas en toda la foto, el paso 4 recibiría puntos falsos.

**Cómo.** La foto se parte en **cuadritos de {{ ia.bloque }} × {{ ia.bloque }} píxeles** (32 columnas por 24 filas en una foto de 4:3) y un modelo decide, para cada cuadrito, si es «cielo» o «no es cielo». Es **aprendizaje automático supervisado**: el modelo aprende de fotos en las que cada cuadrito ya tiene marcada la respuesta correcta (tabla `bloque_etiquetado`).

{% if p %}<div class="pasos">{{ paso_img(1, "Paso 1: la fotografía de ejemplo, reducida a " ~ p.ancho ~ " × " ~ p.alto ~ " px") }}{{ paso_img(2, "Paso 2: en rojo, los cuadritos que el modelo marcó como «no cielo» (" ~ p.modelo|lower ~ ")") }}</div>{% endif %}

**Los datos.** {{ fotos.total }} fotografías con licencia libre de Wikimedia Commons{% if fotos.por_fuente.get("propia") %} y {{ fotos.por_fuente.propia }} tomadas por el equipo{% endif %}, de escenas con árboles ({{ fotos.por_escena.arboles|default(0) }}), edificios ({{ fotos.por_escena.edificios|default(0) }}), nubes ({{ fotos.por_escena.nubes|default(0) }}), cielo despejado ({{ fotos.por_escena.despejado|default(0) }}), techos ({{ fotos.por_escena.techo|default(0) }}) y otras ({{ fotos.por_escena.otra|default(0) }}). Se separan en dos conjuntos: {{ seg.fotos_entrenamiento }} para **entrenar** ({{ num(seg.cuadritos_entrenamiento) }} cuadritos) y {{ seg.fotos_prueba }} para **probar** ({{ num(seg.modelos.regla.cuadritos) }} cuadritos).

**Cómo se evita la fuga de datos.** Dos fotos del mismo bosque y la misma noche son casi iguales. Si una estuviera en entrenamiento y la otra en prueba, el modelo «reconocería» el lugar en vez de aprender qué es el cielo, y la medición saldría inflada. Por eso cada foto pertenece a un **grupo** (columna `grupo` de la tabla `foto_entrenamiento`): el de su autor o, si la tomó el equipo, el de su noche. Todas las fotos de un grupo van al mismo conjunto, y el comando de entrenamiento no arranca si encuentra un grupo repartido entre los dos.

**Cómo se marcaron las fotos.** Un programa propuso por dónde pasa el borde del cielo, a partir de la textura y los puntos de luz. Después se corrigieron las marcas foto por foto, mirando cada imagen. En la pantalla «Fotos de entrenamiento» el equipo puede revisarlas pintando sobre la foto, y la columna `revisada_por` guarda quién lo hizo. Hasta ahora el equipo ha revisado {{ fotos.revisadas_equipo }} de {{ fotos.total }}.

**Los cuatro modelos comparados:**

0. **Regla escrita a mano** (línea base, sin aprendizaje): un cuadrito es cielo si sus píxeles son lisos, tienen color de cielo y están unidos al borde de arriba de la foto.
1. **Regresión logística:** una suma pesada de {{ ia.medidas }} medidas del cuadrito (color, brillo, textura, cuántos puntos de luz tiene, a qué altura de la foto está y cómo son sus vecinos), pasada por una curva en forma de S que da una probabilidad.
2. **Bosque aleatorio:** 200 árboles de decisión de hasta 16 niveles; cada uno aprende con una parte de los datos y al final votan.
3. **Red neuronal convolucional:** en lugar de medidas elegidas a mano, aprende sola qué mirar en la foto reducida, incluyendo lo que rodea a cada cuadrito: para decidir uno mira una ventana de unos 31 × 31 cuadritos. Tiene 9 capas de convolución y {{ num(ia.parametros_red) }} parámetros, y se entrena {{ ia.epocas }} épocas con el optimizador Adam; en cada época ve una versión distinta de cada foto (**aumento de datos**): volteada, recortada, con otro brillo o con el cielo casi negro. Así aprende que un techo es techo aunque la foto salga más clara o más oscura, en lugar de memorizar las fotos.

Al final, una limpieza quita islas sueltas de cielo y tapa huecos de uno o dos cuadritos (una estrella muy brillante o un foco).

**Un caso especial.** En una foto casi negra, sin techos ni árboles que sirvan de referencia, el modelo no puede saber si ve cielo o una sombra. Si dice que casi no hay cielo y la foto es casi negra, el sistema busca estrellas en toda la foto; si de verdad no era cielo, el paso 4 no reconocerá nada.

**Cómo se eligió el modelo.** Las fotos de prueba son para dar la cifra final; si también se usaran para escoger, dejarían de ser nuevas. Por eso el modelo se elige con **validación cruzada**, solo con las {{ seg.fotos_entrenamiento }} fotos de entrenamiento: se reparten en {{ seg.partes_validacion }} partes, sin separar las de un mismo grupo; se entrena con todas menos una parte, se mide con la que quedó fuera, y se repite hasta que cada parte quedó fuera una vez. El sistema usa el modelo con el mejor promedio: {{ lectura.activo }}.

{{ tabla("Validación cruzada: exactitud con las fotos que quedaron fuera en cada vuelta", enc_validacion, filas_validacion(), clase="compacta") }}

{% if lectura.ventaja < 0.02 %}
La ventaja sobre {{ lectura.segundo }} es pequeña ({{ "%.1f"|format(100 * lectura.ventaja) }} puntos de porcentaje; gana en {{ lectura.ganadas }} de las {{ seg.partes_validacion }} vueltas): con tan pocas fotos, cada vuelta depende mucho de cuáles tocaron.{% if seg.activo == "red_convolucional" %} La red tiene otras dos ventajas: es la más rápida de las que aprenden ({{ "%.2f"|format(seg.modelos.red_convolucional.segundos_por_foto) }} segundos por foto) y nadie tuvo que inventarle las medidas.{% endif %}

{% endif %}
**Los resultados.** Después, cada modelo se entrenó otra vez con todas las fotos de entrenamiento y se midió con las {{ seg.fotos_prueba }} fotografías de prueba, de autores que no aparecen en el entrenamiento:

{{ tabla("Separación del cielo: los cuatro modelos medidos con las mismas fotografías de prueba", ["Modelo", "Exactitud", "IoU", "Precisión", "Sensibilidad", "Exactitud al entrenar", "Entrenar", "Por foto"], filas_modelos(), clase="compacta") }}

{% set mc = seg.modelos[seg.activo] %}
Cómo se leen: la **exactitud** es la fracción de cuadritos bien clasificados; la **precisión**, de lo que el modelo llamó cielo, cuánto lo era; la **sensibilidad**, del cielo real, cuánto encontró; el **IoU** (intersección sobre unión) compara la zona de cielo real con la predicha: 1 es idéntica. La exactitud sola engaña: como {{ pct((mc.matriz[1][0] + mc.matriz[1][1]) / mc.cuadritos) }} de los cuadritos de prueba son cielo, un programa que siempre dijera «cielo» ya acertaría eso. Por eso se miran también el IoU y la matriz de confusión.

{{ tabla("Matriz de confusión del modelo activo (cuadritos de las fotografías de prueba)", ["Realidad", "El modelo dijo «no cielo»", "El modelo dijo «cielo»"], [["No cielo", num(mc.matriz[0][0]), num(mc.matriz[0][1])], ["Cielo", num(mc.matriz[1][0]), num(mc.matriz[1][1])]], clase="compacta") }}

{% set baja = seg.modelos[lectura.que_mas_baja] %}{% set menos = seg.modelos[lectura.que_menos_baja] %}
**¿Aprendieron o memorizaron?** Un modelo que se aprende los ejemplos de memoria acierta mucho con las fotos que ya vio y menos con las nuevas: eso es el **sobreajuste**. El que más baja es {{ con_articulo[lectura.que_mas_baja] }}, de {{ pct(baja.en_entrenamiento.exactitud) }} a {{ pct(baja.exactitud) }}. El que menos cambia es {{ con_articulo[lectura.que_menos_baja] }}, de {{ pct(menos.en_entrenamiento.exactitud) }} a {{ pct(menos.exactitud) }}{% if lectura.que_menos_baja == "red_convolucional" %}, porque el aumento de datos le enseña en cada época una versión distinta de cada foto y no la deja memorizar{% endif %}.{% if menos.exactitud > menos.en_entrenamiento.exactitud %} Que acierte un poco más con las nuevas es casualidad: son otras fotos, y unas son más fáciles que otras.{% endif %}

<div class="pasos">{{ grafica("sobreajuste", "Exactitud con las fotos que cada modelo ya vio y con las de prueba. Mientras más separados los dos puntos, más memorizó", "7.9cm") }}{{ grafica("perdida", "La pérdida (el error que la red intenta bajar) en cada una de las " ~ seg.epocas ~ " épocas", "7.9cm") }}</div>

{{ tabla("Exactitud por tipo de escena en las fotografías de prueba", enc_escenas, filas_escenas(), clase="compacta") }}

La regla escrita a mano toma por cielo casi todo lo liso y oscuro, aunque sea un techo o el suelo; su peor caso son las fotos {{ lectura.peor_regla[0] }}, con {{ pct(lectura.peor_regla[1].exactitud) }}. Los modelos que aprenden usan además la textura, los puntos de luz y lo que hay alrededor. Con {{ lectura.activo }} la exactitud sube de {{ pct(seg.modelos.regla.exactitud) }} a {{ pct(mc.exactitud) }}, y su peor caso son las fotos {{ lectura.peor_activo[0] }}, con {{ pct(lectura.peor_activo[1].exactitud) }}. Estas cifras por escena son solo orientativas: de algunas hay una o dos fotos de prueba.

## Paso 3 · Encontrar las estrellas

**Qué resuelve.** Saber dónde está cada estrella de la foto, con precisión de una fracción de píxel, y qué tan brillante es.

**Cómo.** Es visión por computadora clásica, sin red neuronal. (De día no se ven estrellas y se busca el Sol; se explica al final del paso 4).

1. **Resaltar los puntos.** Se hacen dos copias borrosas de la foto: una apenas desenfocada (filtro gaussiano de 1 píxel) y otra un poco más (3 píxeles). Al restarlas, lo que cambia despacio —el resplandor de la ciudad, una nube, la Vía Láctea— sale casi igual en las dos y se cancela; un punto de luz no, y queda resaltado. Se llama **diferencia de gaussianas** y es la misma idea con la que el algoritmo SIFT encuentra puntos de interés en una imagen. Lo que el paso 2 marcó como «no es cielo» no entra en el promedio: así, un techo oscuro no hace parecer brillante al cielo que tiene al lado.
2. **Ruido.** Se mide con la MAD (mediana de las desviaciones absolutas): σ ≈ 1.4826 · MAD. A diferencia de la desviación estándar, unas cuantas estrellas brillantes no la inflan.
3. **Umbral.** Todo píxel que sobresale más de 5σ es candidato; los vecinos se agrupan en manchas (componentes conexas).
4. **Filtro.** Una estrella es una mancha pequeña, redonda y con un solo pico. Se descartan las alargadas (cables, orillas de techos, rastros de aviones), las de varios picos (nubes iluminadas) y las que caen fuera del cielo que marcó el paso 2. A una mancha grande se le mira el **núcleo**: si es pequeño y redondo, es una estrella muy brillante con su resplandor (Sirio, Júpiter) y se acepta; si no, no es una estrella y no entra a los triángulos.
5. **Medida.** El centro de cada estrella es el centro de masa de su brillo y su brillo es la suma de lo que sobresale. Se ordenan de la más brillante a la más débil.
6. **Luces grandes.** La Luna y los focos se buscan aparte. Se desenfoca la foto un poco (filtro gaussiano de 2 píxeles) para que las estrellas, que son puntos, casi se borren. Lo que sigue claro es una luz grande, y hay de dos clases:
   - **Redonda y de orilla nítida,** como la Luna con zoom. Se separa del cielo con el **umbral de Otsu**: prueba muchos cortes de brillo y se queda con el que deja la parte clara y la oscura lo más distintas entre sí. Luego le ajusta un círculo por mínimos cuadrados. La orilla iluminada de la Luna siempre es medio círculo, en cualquier fase; por eso basta con que siga el círculo {{ luna.arco }}° seguidos.
   - **Quemada:** casi blanca y con resplandor, como salen la Luna y los focos en la foto de un celular. Basta con que sea una mancha compacta.

   De cada luz se mide qué tan redonda es y cuánto cielo la rodea. Todavía no se sabe si es la Luna; eso lo decide el paso 4.

{% if p %}<div class="pasos">{{ paso_img(3, "Paso 3: los puntos de luz encontrados dentro del cielo (se muestran los 300 más brillantes)", alto="9.4cm") }}{{ paso_img(4, "Paso 4: las " ~ p.estrellas ~ " estrellas reconocidas, con el nombre de las más brillantes", alto="9.4cm") }}</div>{% endif %}

## Paso 4 · Reconocer las estrellas

**Qué resuelve.** Decir qué estrella del catálogo es cada punto y, con eso, hacia dónde apuntaba exactamente la cámara. Es el mismo problema que resuelve el **rastreador estelar** de un satélite para saber hacia dónde mira.

**Por qué triángulos.** Tres estrellas forman un triángulo. Aunque la cámara se gire o se mueva, ese triángulo en el cielo no cambia: sus tres lados (los ángulos entre las estrellas) son siempre los mismos. Así, un triángulo de la foto se puede buscar en el catálogo sin saber hacia dónde apuntaba la cámara.

**Cómo:**

1. **Índice.** Del catálogo se arman {{ num(catalogo.triangulos) }} triángulos con las estrellas hasta magnitud {{ ia.mag_indice|int }}. De cada uno se guardan tres números: lado corto ÷ lado largo, lado mediano ÷ lado largo (la *forma*) y el lado largo (el *tamaño*). Van en un **árbol KD** (KD-tree): una estructura que encuentra los triángulos parecidos a uno dado sin revisarlos uno por uno. Se arma en memoria al arrancar, en menos de un segundo.
2. **Hipótesis.** Con las {{ ia.n_triangulo }} estrellas más brillantes de la foto se forman todos sus triángulos ({{ ia.trios }}). Para medir sus lados en grados hay que suponer cuánto cielo abarca la foto: se prueban {{ ia.campos }} valores, de {{ ia.campo_min }} a {{ ia.campo_max }}°, o solo los cercanos al que diga el EXIF. Cada triángulo de la foto que se parece a uno del catálogo propone una **hipótesis**: la rotación que lleva un triángulo sobre el otro, calculada con el **algoritmo de Kabsch** (usa la descomposición SVD de una matriz de 3 × 3). Salen decenas de miles.
3. **Conteo rápido.** Para cada hipótesis se cuenta cuántas de las {{ ia.n_conteo }} estrellas más brillantes de la foto caen junto a una del catálogo. No se miden distancias: hay un mapa del cielo dividido en celdas donde ya está marcado qué lugares tienen una estrella a menos de medio grado, y basta leer una casilla. Las {{ ia.mejores }} mejores que sean distintas entre sí pasan a la siguiente etapa.
4. **Ajuste fino.** Con cada una se empareja cada estrella de la foto con la del catálogo que le queda más cerca y se corrigen, por **mínimos cuadrados**, la orientación, la distancia focal, la distorsión del lente y su centro (que se mueve si la foto se recortó). Se repite con radios cada vez más chicos, de 20 a 3 píxeles, y con más estrellas. Si después de tres vueltas ninguna estrella apoya la hipótesis, se abandona para no perder tiempo.
5. **Decisión con el teorema de Bayes.** Se comparan dos explicaciones: «la orientación es correcta» y «todo es casualidad». Si fuera casualidad, una estrella de la foto caería a menos de r = 3 píxeles de alguna del catálogo con probabilidad p₀ = N·π·r² / A, donde N es con cuántas del catálogo se compara y A el área de la foto. Si la orientación es correcta, cae con probabilidad p₁ = 0.5 (a veces falta: una nube la tapa). Cada coincidencia multiplica las posibilidades a favor por p₁/p₀ y cada falta por (1 − p₁)/(1 − p₀). **Se acepta solo si la orientación es al menos mil millones de veces (10⁹) más probable que la casualidad**, o un millón (10⁶) si la brújula del celular ya apuntaba a menos de {{ ia.distancia_pista|int }}° de ahí. Si no se llega, el sistema dice «no pude reconocer». Se pide tanto porque se prueban muchas orientaciones{% if evidencia.hipotesis %} (unas {{ num(evidencia.hipotesis) }} en una foto que no se reconoce){% endif %}: es como comprar muchos boletos de lotería, y con un umbral bajo alguna orientación falsa pasaría por pura suerte.
6. **Otros intentos.** Si nada alcanza, se repite con otras estrellas: las más brillantes de cada parte de la foto y las de cinco zonas (el centro y las esquinas), siete intentos en total. Sirve cuando unas luces o un planeta ocupan los primeros lugares.
7. **Último ajuste.** Ya aceptada la respuesta, se ajusta la cámara una vez más con todas las estrellas, para que lo que se dibuje caiga en su píxel.

{{ nota("La estrella más brillante de la foto se compara con las 20 más brillantes del catálogo que caben en ella. En una foto de 1 024 × 768 píxeles, p₀ = 20 · π · 3² / 786 432 = 0.0007: que coincida vale 0.5 / 0.0007 ≈ 700 veces a favor. Las siguientes se comparan con más estrellas (24, 28, 32…) y valen un poco menos. Las primeras tres coincidencias no cuentan, porque con ellas se ajustó la cámara. Las cuatro que siguen valen 435, 386, 348 y 316: multiplicadas dan 1.8 × 10¹⁰, más de mil millones. Con tres no alcanzaría (5.8 × 10⁷). Por eso, sin brújula, hacen falta al menos 7 estrellas bien reconocidas. (Con 12 o más coincidencias se ajustan también la distorsión y el centro del lente, y entonces no cuentan las primeras cuatro.)", "Un ejemplo con números") }}

{% if p and p.centro %}En la foto de ejemplo, la orientación ganadora explicó {{ p.estrellas }} estrellas de {{ p.constelaciones|length }} constelaciones; el centro de la foto apunta a {{ p.centro.constelacion_nombre }} (ascensión recta {{ "%.1f"|format(p.centro.ra) }}°, declinación {{ "%.1f"|format(p.centro.dec) }}°).{% endif %}

**Cómo se midió.** Todas las cifras salen de `python manage.py evaluar` con semilla fija ({{ rec.semilla|default(7) }}): con la misma semilla dan lo mismo.

*Con cielos simulados.* En una foto real no se sabe la respuesta exacta. Por eso existe el simulador (`backend/sothix/services/ia/simulador.py`): elige una orientación al azar, un lente de 45 a 85°, una distorsión, un cielo de ciudad o de campo (hasta magnitud 2.8 a 5.5), error en la posición y puntos falsos (ruido, focos, aviones), y produce los puntos que vería un celular. Como él eligió la orientación, se sabe qué estrella es cada punto. Un reconocimiento cuya orientación se aleja más de {{ rec.error_maximo_grados|default(1.0) }}° de la verdadera cuenta como **equivocado**.

{% if rec.get("simulados") %}
{{ tabla("Reconocimiento medido con cielos simulados", ["Prueba", "Cielos", "Reconocidos", "Con 10 o más estrellas", "Equivocados", "Error medio (px)"], filas_rec(), clase="compacta") }}

{{ tabla("Cielos simulados reconocidos a ciegas, según cuántas estrellas se ven", ["Estrellas visibles", "Cielos", "Reconocidos"], filas_por_estrellas(), clase="compacta") }}

Con 10 o más estrellas el reconocimiento es casi seguro. Con 5 a 9 hay pocos triángulos para comparar y pocas coincidencias que sumar: muchas veces el sistema prefiere no responder. {% if rec.get("con_techos") %}Con techo y foco dibujados, los pasos 2, 3 y 4 juntos reconocieron {{ pct(rec.con_techos.tasa) }} de los cielos; el modelo de separación coincidió con el cielo dibujado con un IoU de {{ "%.3f"|format(rec.con_techos.iou_cielo) }}.{% endif %}
{% endif %}

{% if rec.get("espejo") %}
*¿Inventa respuestas?* Es la pregunta más importante, y se contesta con un control: **fotos en espejo**. Una foto volteada de izquierda a derecha tiene los mismos puntos, igual de brillantes y separados, pero ese cielo no existe. Si el sistema «reconociera» alguna, estaría inventando. De {{ rec.espejo.simulados.casos }} cielos simulados en espejo aceptó {{ rec.espejo.simulados.aceptados }}{% if rec.espejo.get("fotos") %}, y de {{ rec.espejo.fotos.casos }} fotografías reales en espejo, {{ rec.espejo.fotos.aceptados }}{% endif %}. La mayor evidencia que juntó una de esas respuestas falsas fue de 10^{{ rec.espejo.simulados.mayor_evidencia if not rec.espejo.get("fotos") else [rec.espejo.simulados.mayor_evidencia, rec.espejo.fotos.mayor_evidencia]|max }}, muy lejos del 10⁹ que se exige.
{% endif %}

{% if rec.get("examen") %}
{% set ex = rec.examen %}
*Con fotografías reales nuevas: el examen.* Medir el programa con las mismas fotos con las que se corrigió sería como calificar a un alumno con las preguntas que ya vio. Por eso se apartaron {{ ex.fotos }} fotografías de Wikimedia Commons que no se usaron ni para entrenar ni para ajustar el reconocimiento (`tests/fotos/examen`). Salieron de 36 búsquedas («starry night», «cielo estrellado»…): todas las del cielo de noche tomadas con celular que encontraron, y una muestra al azar de las tomadas con cámara. Antes de correr el programa se anotó a ojo cuáles eran **aptas**: fotos normales en las que se distinguen al menos 10 estrellas. Las demás (de día, trazos de estrellas, mosaicos, telescopio, dibujos) se dejaron para ver qué responde el sistema. Después se revisó a ojo **cada** foto reconocida, con las constelaciones dibujadas encima, para comprobar que las líneas cayeran sobre las estrellas. Una sola cosa se corrigió gracias a estas fotos, y no tiene que ver con las estrellas: el sistema rechazaba algunas fotos de celular con HDR porque traen una segunda imagen adentro.

{{ tabla("El examen: fotografías reales que el sistema nunca había visto", ["Grupo", "Fotos", "Reconocidas", "Equivocadas"], filas_examen(), clase="compacta") }}

{{ examen_no_reconocidas() }}{% if examen_autores.repetidas %} Entre las aptas hay {{ examen_autores.repetidas }} de autores que también tienen fotos en el conjunto del paso 2; sin contarlas, se reconocen {{ examen_autores.reconocidas }} de {{ examen_autores.fotos }}.{% endif %}


{{ examen_no_aptas() }}

{{ grafica("evidencia", "Evidencia que juntó cada fotografía real, de desarrollo y de examen. Cada punto es una foto; las de abajo son las mismas, volteadas") }}

**El umbral no se escogió para que salieran bien estas fotos.** Entre lo que el sistema acepta y lo que rechaza queda un hueco: la foto del examen reconocida con menos evidencia, {{ evidencia.mas_justa }}, juntó 10^{{ evidencia.menor_reconocida }}, y la no reconocida que juntó más llegó a 10^{{ evidencia.mayor_rechazada }}. Cualquier umbral entre esos dos habría dado el mismo resultado.
{% endif %}

{% if rec.get("reales") and rec.reales.fotos %}
{% set con_titulo = rec.reales.lista|selectattr("esperada")|list %}{% set reconocidas_titulo = con_titulo|selectattr("reconocida")|list %}
*Con las fotografías de desarrollo.* Son las {{ rec.reales.fotos }} de `tests/fotos/cielo` y del conjunto de entrenamiento; con ellas se encontraron y se corrigieron errores del programa, así que su resultado no vale como examen. Se reconocen {{ rec.reales.reconocidas }}; entre las demás hay fotos de día, nubladas, de ciudad o con las estrellas movidas. En {{ con_titulo|length }} el título dice qué constelación aparece («Orion over…»): el sistema reconoció {{ reconocidas_titulo|length }} y **en {{ "todas ellas" if rec.reales.constelacion_correcta == reconocidas_titulo|length else rec.reales.constelacion_correcta ~ " de ellas" }} la constelación del título estaba entre las reconocidas**.
{% endif %}

{% if rec.get("tiempos") %}
*El tiempo.* El análisis completo de una foto tarda en promedio {{ "%.1f"|format(rec.tiempos.medio) }} segundos en la computadora del equipo, y {{ "%.1f"|format(rec.tiempos.maximo) }} la más lenta (medido con {{ rec.tiempos.fotos }} fotos, una a la vez). Las más lentas son las que no se reconocen, porque se agotan todos los intentos.
{% endif %}

### La Luna y los planetas

**Qué resuelve.** Lo primero que casi todos fotografían es la Luna. En la foto de un celular sale como una luz grande y blanca, sin dibujo ni manchas, porque brilla muchísimo más que las estrellas. Un foco sale igual. Hay que decir cuál es cuál y explicar cómo se supo.

**Cómo.** Con {{ luna.reglas|length }} reglas (`cuerpos.py`). Cada una junta lo que se ve en la foto (las luces grandes del paso 3) con lo que se puede calcular: dónde estaba la Luna a esa hora, vista desde ese lugar. Ese cálculo lo hace la biblioteca astropy, sin internet. Las reglas se prueban en orden y vale la primera que se cumple. Si no se cumple ninguna, el sistema no menciona la luz.

{{ tabla("Las reglas para reconocer la Luna, en el orden en que se prueban", ["", "Qué se sabe", "Qué se exige", "Qué responde"], luna.reglas, clase="compacta") }}

Una luz **se ve como la Luna** si la rodea puro cielo, o si es redonda y tiene cielo arriba, aunque abajo haya un techo o una torre. Un farol pegado a su poste no cumple ninguna de las dos.

**Por qué así:**

- **Son reglas y no una red neuronal** porque así el sistema puede decir por qué lo decidió.
- **Sin estrellas ni brújula, lo más que dice es «Parece».** Un foco lejano se puede ver idéntico a la Luna. Al ajustar las reglas, a un foco lo tomó por ella aun con la fecha y el lugar. Por eso la regla 8 responde «Parece» y pide la dirección.
- **La altura y el rumbo no se exigen igual.** La altura del celular es confiable, porque sale de la gravedad: puede fallar {{ luna.error_altura|int }}°. El rumbo sale de la brújula, que se equivoca cerca de metales: puede fallar {{ luna.error_rumbo|int }}°.
- **El camino de la Luna.** La eclíptica es el camino que sigue el Sol en el cielo durante el año. Vista desde la Tierra, la Luna nunca se aleja de él más de {{ luna.camino }}°. En la foto de ejemplo «Un árbol y la Luna» está a 5.6°. Una luz fuera de esa franja no puede ser la Luna.
- **No se descarta por verse grande.** En esa misma foto la Luna debería medir 8 píxeles y mide 59, porque sale quemada. Con nubes tampoco sale redonda. Solo se descarta si es más chica que la Luna.
- **Con el Sol arriba, ninguna luz se toma por la Luna.** Lo que se busca entonces es el Sol.

**La Luna corrige la brújula.** Si se reconoció con la regla 5, se sabe con exactitud dónde está. El sistema gira la orientación que dio el celular hasta que la luz queda en su lugar, y con esa orientación corregida vuelve a calcular los planetas y las constelaciones.

**Los planetas** se ven como puntos, igual que las estrellas. El sistema dice que vio uno solo si se cumplen dos cosas: la dirección es segura (viene de las estrellas, o ya se corrigió con la Luna) y hay un punto brillante a {{ luna.cerca_planeta|int }}° o menos de donde debía estar, que no sea una estrella del catálogo. Si no, lo marca como calculado. Urano y Neptuno nunca se dan por vistos: sin telescopio parecen una estrella débil más.

{% if rec.get("luna") %}
{% set x = rec.luna.examen %}
**Cómo se midió.** Con 60 fotos de noche de Wikimedia Commons, todas de autores distintos (`tests/fotos/luna`): 30 con la Luna, y 30 con focos y sin Luna. Con 20 se corrigió el programa; las otras {{ x.lunas + x.focos }} son el examen y solo califican. Antes de correr el programa se marcó a ojo dónde está la Luna, y acierta si la encierra ahí. Cada foto se analiza dos veces: sin saber nada más, y con la fecha y el lugar de una noche en que la Luna estaba arriba. Lo segundo es lo más difícil para un foco, porque entonces sí podría ser ella.

{{ tabla("El examen de la Luna: fotos que no se usaron para corregir el programa", ["Qué se sabe", "Encontró la Luna", "De un foco dijo «Parece»", "De un foco dijo «Es» o «Casi seguro»"], filas_luna(), clase="compacta") }}

La meta se fijó antes de medir: encontrar la Luna en 18 de 20 fotos y no decirle nunca «Es» ni «Casi seguro» a un foco. La primera parte {{ "se cumplió" if logros.E2[1][1] else "no se alcanzó" }}; la segunda, {{ "sí" if logros.E2[2][1] else "no" }}.

{{ luna_fallas() }}
{% endif %}

### El Sol

**Qué resuelve.** De día no se ven estrellas: lo que brilla es el Sol. El sistema lo encierra en un círculo, dice cómo lo supo y avisa que nunca se debe mirar directo.

**¿Era de día?** La foto guarda tres números de la cámara: el tiempo t, la abertura N y la sensibilidad ISO. De ellos sale la **exposición**, EV = log₂(N² / t · 100 / ISO), que dice cuánta luz había. No basta con ella: la Luna con zoom se toma con la misma exposición que un paisaje de día, pero el cielo sale negro. Por eso se le suma qué tan claro salió el cielo, log₂(L / 0.18), donde L es su luz, de 0 a 1, y 0.18 es el gris medio. Una calle de noche queda cerca de −2 y un día soleado, cerca de 14; desde {{ sol.de_dia|int }} se toma como de día. Si la foto perdió esos datos (WhatsApp los borra), se mira si el cielo salió claro o si a esa hora el Sol estaba arriba. Si no salió ni claro ni negro, puede ser el atardecer o la noche, y solo se acepta una luz que se parezca mucho al Sol.

**Cómo lo encuentra** (`sol.py`):

1. **Proponer.** Busca los puntos que brillan más que lo que los rodea, de cinco tamaños, con la misma diferencia de gaussianas de las estrellas. Se queda con los {{ sol.propuestas }} que más resaltan.
2. **Medir.** De cada uno saca su mancha clara: dónde está su centro y qué tan grande es.
3. **Decidir.** Una red convolucional pequeña, de {{ num(sol.parametros) }} parámetros, mira cada luz dos veces: de cerca (la luz y su orilla) y de lejos (lo que la rodea). Responde, de 0 a 1, cuánto se parece al Sol. Son tres redes, entrenadas por separado, y se promedian: como se equivocan en fotos distintas, juntas fallan menos que una sola.

La luz que más se parece pasa a estas reglas, que siguen la cuenta de las de la Luna:

{{ tabla("Las reglas para reconocer el Sol", ["", "Qué se sabe", "Qué se exige", "Qué responde"], sol.reglas, clase="compacta") }}

**Cómo aprendieron.** Con {{ num(sol.fotos) }} fotos de Wikimedia Commons, cada una de un autor distinto: {{ sol.con_sol }} con el Sol, con su lugar ya marcado, y {{ sol.sin_sol }} sin él. Estas también hacen falta, porque enseñan lo que se le parece: una nube blanca, el horizonte al atardecer o, en las {{ sol.de_noche }} de noche, un foco o la Luna. Hay aumento de datos, como en la red del paso 2.

**Desde cuánto parecido se responde.** Se decidió con **validación cruzada**: las fotos se repartieron en {{ sol.partes }} partes, se entrenó con todas menos una y se midió con esa, hasta que cada parte quedó fuera una vez. Un corte bajo encuentra más soles, pero se equivoca más. Para decir «Casi seguro» se pide mucho más parecido que para decir «Parece».

{{ tabla("Validación cruzada: qué pasa con cada corte, en fotos de día que las redes no habían visto", ["Parecido mínimo", "Soles que encuentra", "Fotos sin el Sol en que se equivoca"], filas_cortes(), clase="compacta") }}

En las {{ sol.de_noche }} fotos de noche, esos dos cortes tomarían por el Sol a {{ sol.noche_parece }} y a {{ sol.noche_mucho }} luces. Por eso primero se ve si era de día.

{% if rec.get("sol") %}
{% set x = rec.sol %}{% set uno = sol.primero %}
**Cómo se midió: dos exámenes.** Cada uno tuvo {{ x.soles + x.otras }} fotos nuevas: {{ x.soles }} con el Sol y {{ x.otras }} sin él. Se escogieron y se marcaron antes de correr el programa.

En el primero, el sistema buscaba el Sol con reglas escritas a mano, como «una mancha blanca con resplandor». Habían acertado en {{ uno.ajuste.solo_foto.reconocidos }} de las {{ uno.ajuste.soles }} fotos con las que se corrigieron, pero en el examen encontraron {{ uno.solo_foto.reconocidos }} de {{ uno.soles }}. Es **sobreajuste**: las reglas se acomodaron a las pocas fotos conocidas, y el Sol cambia mucho (blanco a mediodía, rojo entre la bruma, con rayos entre las ramas). En lugar de corregirlas mirando el examen, se cambió la forma de hacerlo: las redes. Esas fotos pasaron a las de aprender y se escogieron otras {{ x.soles + x.otras }} para el segundo examen, que se hizo una sola vez.

{{ tabla("Los dos exámenes del Sol, cada uno con fotos que el programa no había visto", ["Examen", "Encontró el Sol", "Sin el Sol, dijo «Parece»", "Sin el Sol, dijo «Es» o «Casi seguro»"], filas_sol(), clase="compacta") }}

La meta de los dos fue la misma y se fijó antes de medir: encontrarlo en 18 de 20 y, si no sale, nunca decir «Es» ni «Casi seguro». La primera parte {{ "se cumplió" if logros.E2[3][1] else "no se alcanzó" }}; la segunda, {{ "sí" if logros.E2[4][1] else "no" }}.

{{ sol_fallas() }}

Veinte fotos son pocas, y la suerte cuenta. La validación cruzada da una idea más segura, porque usó muchas más: encontró {{ sol.cruzada.encontrados }} de {{ sol.soles_de_dia }} soles, el {{ pct(sol.cruzada.encontrados / sol.soles_de_dia, 0) }}.
{% endif %}

## Paso 5 · Dibujar y evaluar

**Qué resuelve.** Mostrar sobre la foto lo que hay en ella, en su lugar exacto, y decir qué tan bueno es el cielo de la foto para observar.

**Dibujar.** Con la orientación de la cámara y su lente, cualquier dirección del cielo cae en un píxel exacto de la foto (**modelo de cámara de agujero**, el de la visión por computadora clásica): u = c<sub>x</sub> + f·X/Z, v = c<sub>y</sub> + f·Y/Z, con la distorsión del lente r·(1 + k₁·r²). Así se calculan:

- Las líneas de las constelaciones, partidas en tramos de medio grado para que se curven igual que la imagen del lente.
- Los nombres de las constelaciones y de las estrellas más brillantes.
- La Luna y los planetas, si se sabe la fecha. Un círculo lleno marca lo que se vio y uno punteado, lo que solo se calculó («debería estar aquí, pero no se ve»). Lo que estaba debajo del horizonte no se dibuja.
- El horizonte y los puntos cardinales, si se saben la fecha y el lugar.

El servidor manda todo en píxeles y el navegador solo traza. El error medio de lo dibujado se mide con los cielos simulados (columna «Error medio» de la tabla del paso 4) y con las estrellas reconocidas de cada foto real. Es el error cuadrático medio: los errores grandes pesan más que en un promedio simple.

{% if p %}<div class="pasos">{{ paso_img(5, "Paso 5: el resultado, con líneas y nombres de constelaciones y estrellas (sin fecha ni lugar no hay planetas ni horizonte)", "11cm", "16cm") }}</div>{% endif %}

**Evaluar la calidad del cielo con lógica difusa.** Solo se hace si el paso 4 reconoció las estrellas: si no, un punto de luz puede ser una nube iluminada. Se usan dos medidas de la propia foto:

1. **Alcance:** la estrella más débil que se alcanza a ver (su magnitud; más grande es más débil). Sale de comparar el brillo medido de las estrellas reconocidas con su magnitud del catálogo: m = cero − 2.5·log₁₀(brillo). Con esa regla calibrada se calcula la magnitud de las estrellas más débiles detectadas.
2. **Fondo:** el brillo del fondo del cielo (0 negro, 1 blanco), medido solo donde hay cielo.

La **lógica difusa** evita los cortes duros («más de 20 estrellas es cielo rural»): cada medida pertenece en cierto grado (de 0 a 1) a conjuntos con nombre, con forma de trapecio. Por ejemplo, un alcance de magnitud 3.0 es «bajo» en grado 0.5 y «medio» en grado 0.5.

| Medida | Conjuntos (trapecios a, b, c, d) |
|---|---|
| Alcance (magnitud) | bajo hasta 2.5–3.5 · medio 2.5–3.5 a 4.5–5.5 · alto desde 4.5–5.5 |
| Fondo (0 a 1) | oscuro hasta 0.08–0.18 · medio 0.08–0.18 a 0.30–0.45 · claro desde 0.30–0.45 |

Las reglas son: *si el fondo es claro, el cielo es urbano*; *si el alcance es bajo y el fondo medio, urbano*; *medio y medio, suburbano*; *alto y medio, rural*; *bajo y oscuro, suburbano*; *medio y oscuro, rural*; *alto y oscuro, muy oscuro*. Cada regla se activa con la fuerza de su condición (el mínimo de los grados, que es el «Y» difuso) y el índice final, de 0 (ciudad) a 1 (sin luz artificial), es el promedio de los valores de sus conclusiones (urbano {{ ia.valor.urbano }}, suburbano {{ ia.valor.suburbano }}, rural {{ ia.valor.rural }}, muy oscuro {{ ia.valor["muy oscuro"] }}) pesado por esas fuerzas: la defuzzificación de tipo Sugeno. Por último, el índice se traduce a una palabra: menos de 0.30 es urbano; menos de 0.55, suburbano; menos de 0.80, rural, y de ahí en adelante, muy oscuro.{% if p and p.calidad %} La foto de ejemplo dio un índice de {{ "%.2f"|format(p.calidad.indice) }}: cielo **{{ p.calidad.categoria }}**.{% endif %}

{{ nota("La calidad del cielo es una estimación, no una medición calibrada: depende de la cámara, del tiempo de exposición, de las nubes y de la Luna. Por eso se presenta como categoría y no como un número de magnitudes por segundo de arco cuadrado.", "Límite") }}

## Paso 6 · Explicar y recomendar

**Qué resuelve.** Decir con palabras sencillas qué se ve en la foto, qué más vale la pena buscar esta noche y por qué.

**Cómo: un sistema experto.** Es una rama de la inteligencia artificial: un programa que da consejos con las reglas que usaría una persona que sabe del tema. Tiene tres partes:

1. **Hechos.** Lo que se reconoció en la foto, qué tan oscuro era su cielo y qué habrá arriba esa noche en ese lugar. Lo último se calcula.
2. **Base de conocimientos.** Las {{ experto.reglas|length }} reglas de la tabla, {{ experto.flechas }} «flechas» y las fichas de la tabla `ficha`. Una flecha son unas estrellas que apuntan hacia otra: el cinturón de Orión apunta a Sirio.
3. **Motor de reglas.** Compara los hechos con las reglas usando la lógica difusa del paso 5. Cada regla se cumple en cierto grado, de 0 a 1.

{{ tabla("Las reglas para recomendar", ["Regla", "Si…", "Conviene (0 a 1)"], experto.reglas, clase="compacta") }}

Cada constelación conocida, cada planeta que se ve a simple vista y la Luna pasan por las reglas. Su **puntaje** es un promedio de lo que concluyen: la regla que más se cumple es la que más pesa. Se recomiendan hasta {{ experto.cuantas }}, y solo si su puntaje es de {{ experto.conviene }} o más. El «Por qué» que se lee en la pantalla es la regla que más pesó. Lo que está a menos de {{ experto.altura|int }}° de altura no se recomienda, porque lo tapan las casas.

{% if p and p.get("recomendacion") %}
**Un ejemplo real.** Con la foto de ejemplo, el sistema dice: *«{{ p.explicacion|join(" ") }}»* Para la noche del {{ p.cuando }}, desde la Ciudad de México, recomienda:

{{ tabla("Lo que recomienda con la foto de ejemplo", ["Busca", "Hacia dónde", "Por qué", "Puntaje"], p.recomendacion_filas, clase="compacta") }}

{{ nota(p.cuenta, "De dónde sale el primer puntaje") }}
{% endif %}

**La explicación no inventa.** Las frases ya están escritas. El programa elige cuáles van y las llena con lo que midió, con el catálogo o con una ficha. Cada ficha dice qué es algo, cómo encontrarlo y un dato curioso, con su fuente. No se muestra hasta que una persona la lee y la aprueba en el admin; mientras tanto se usan los datos del catálogo. Hasta ahora el equipo ha aprobado {{ fichas.aprobadas }} de {{ fichas.total }}.

**¿Por qué no ChatGPT o Gemini?** Escriben muy bien, pero no convienen aquí:

- **A veces inventan.** Aquí cada nombre y cada número debe tener de dónde salir.
- **Este sistema es también para niños.** Google no permite usar la API de Gemini en servicios que probablemente usen menores de 18 años, y ChatGPT pide 13 años cumplidos y permiso de los papás.
- **Dependería de otra empresa,** de una llave y de un pago.

{% if explicadas %}
**Cómo se midió.** Se explicaron {{ explicadas.fotos }} fotografías de desarrollo, cada una dos veces: sola, y con una fecha y un lugar de prueba. Un programa aparte (`backend/sothix/services/ia/revisar.py`) buscó cada nombre y cada número, y comprobó que saliera de la foto, del cálculo o del catálogo. Revisó {{ num(explicadas.datos) }} y encontró **{{ explicadas.sin_respaldo }} sin respaldo**. También midió qué tan fácil se leen los textos con el índice INFLESZ, que va de 0 a 100: el promedio fue {{ explicadas.facilidad.media }} y el más difícil, {{ explicadas.facilidad.minima }}. Desde 65 un texto es «bastante fácil». El paso 6 tardó {{ "%.2f"|format(explicadas.segundos.medio) }} segundos en promedio.
{% endif %}

{{ nota("El sistema sabe qué hay en el cielo, pero no si está nublado ni si un edificio lo tapa.", "Límite") }}

## Qué técnica es de qué materia

| Técnica | Materia | Dónde | Para qué |
|---|---|---|---|
| Clasificación supervisada (regresión logística, bosque aleatorio) | Aprendizaje automático | `segmentacion.py` | Separar el cielo con medidas de cada cuadrito |
| Red neuronal convolucional | Aprendizaje automático y visión | `segmentacion.py`, `sol.py` | Separar el cielo aprendiendo qué mirar; decir cuál luz es el Sol |
| Procesamiento de imágenes (diferencia de gaussianas, umbral, componentes conexas) | Visión por computadora | `deteccion.py` | Encontrar las estrellas |
| Búsqueda en espacio de hipótesis con índice (árbol KD) | Inteligencia artificial | `reconocimiento.py` | Proponer orientaciones a partir de triángulos |
| Razonamiento probabilístico (teorema de Bayes) | Inteligencia artificial | `reconocimiento.py` | Aceptar o rechazar cada orientación |
| Umbral de Otsu y ajuste de un círculo | Visión por computadora | `deteccion.py` | Encontrar la Luna y medir qué tan redonda es |
| Reglas de decisión | Inteligencia artificial | `cuerpos.py` | Decir si una luz grande es la Luna o el Sol, y cómo se supo |
| Optimización (SVD, mínimos cuadrados) | Visión por computadora | `reconocimiento.py`, `camara.py` | Calcular y afinar la orientación y el lente |
| Lógica difusa | Inteligencia artificial | `calidad.py` | Calificar la calidad del cielo |
| Sistema experto (hechos, reglas y motor difuso) | Inteligencia artificial | `recomendacion.py`, `explicacion.py` | Recomendar qué buscar y decir por qué |
