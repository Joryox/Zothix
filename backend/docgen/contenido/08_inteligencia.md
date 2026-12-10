{% set v = m.vision %}{% set c = m.curvas %}{% set r = m.rubin %}
# Inteligencia artificial y visión por computadora

Toda la inteligencia del sistema es propia: se entrenó en esta computadora, sin tarjeta gráfica, y no usa servicios de inteligencia artificial externos ni modelos de lenguaje. Vive en `backend/sothix/services/ia/`. Los resultados que se reportan aquí se leen de los archivos de métricas (`modelos/resultados/*.json`) y de la tabla `ml_model` de Oracle al generar el documento.

{{ tabla('Componentes de inteligencia, dónde están y su resultado', ['Componente', 'Técnica', 'Archivo (en services/ia/)', 'Resultado medido'], [
 ['¿Real o defecto? (ZTF)', 'Red neuronal convolucional y Grad-CAM', 'vision.py', 'AUC ' ~ ('%.3f' % v.cnn.auc_roc) ~ ' en ' ~ v.cnn.n ~ ' casos de prueba'],
 ['¿Real o defecto? (Rubin)', 'La misma red, entrenada con recortes de Rubin', 'vision_rubin.py', ('AUC ' ~ ('%.3f' % r.prueba[r.principal].auc_roc) ~ ' en ' ~ r.prueba[r.principal].n ~ ' casos de prueba') if r else 'sin entrenar'],
 ['Tipo de objeto', 'Bosque aleatorio sobre 18 variables de la curva de luz', 'curvas.py', 'F1 macro ' ~ ('%.3f' % c.principal_metricas.f1_macro) ~ ' en ' ~ c.principal_metricas.n ~ ' casos de prueba'],
 ['Rareza', 'Isolation Forest', 'curvas.py', 'AUC ' ~ ('%.3f' % c.anomalias_clases_retenidas.auc) ~ ' con clases nunca vistas'],
 ['Agente de prioridad', 'Reglas de producción, red semántica, Bayes y lógica difusa', 'agente/motor.py', d.candidatos ~ ' candidatos pendientes y ' ~ d.descartados ~ ' descartados, cada uno con su explicación'],
 ['Plan de la noche', 'Satisfacción de restricciones: voraz y ramificación y acotamiento', 'agente/planificador.py', (planes[0].n ~ ' observaciones programadas en ' ~ planes[0].obs) if planes else '—'],
 ['¿La foto es del cielo?', 'Visión clásica: lisura, color de cielo y rectas perfectas', 'es_cielo.py', '21 de 21 cielos aceptados y 13 de 15 no cielos rechazados'],
 ['Estrellas e índice de cielo oscuro', 'Visión clásica, cálculo astronómico y lógica difusa', 'tu_cielo.py', 'En una foto sintética de 40 estrellas encuentra 40 ± 2 (prueba test_detecta_estrellas_e_indice_difuso)']], clase='dic') }}

Algunos términos que se usan en este capítulo:

- **Conjunto de entrenamiento, validación y prueba.** Los datos se parten en tres grupos: con el primero aprende el modelo, con el segundo se elige el mejor modelo y con el tercero, que nunca se usó antes, se mide el resultado final.
- **Línea base.** Un método sencillo contra el que se compara el modelo, para saber si de verdad aporta algo.
- **AUC.** Mide qué tan bien separa un modelo dos grupos; 1 es perfecto y 0.5 equivale a adivinar.
- **F1 macro.** Promedio, entre todas las clases, de un número que combina cuántos aciertos tiene el modelo cuando dice una clase y cuántos casos de esa clase encuentra; 1 es perfecto.

## Datos y etiquetas

Los modelos se entrenan con {{ d.objetos_ztf }} objetos reales de ZTF y {{ rubin.objetos }} de Rubin ({{ d.detecciones }} mediciones y {{ d.recortes }} imágenes en total), descargados de ALeRCE. No existe un conjunto público con la respuesta correcta para todo lo que se necesita, así que las etiquetas se construyeron con reglas escritas:

- **Real o falso (visión).** «Falso» es un objeto con una sola detección cuyo puntaje real/falso del telescopio es menor a 0.25. «Real» es un objeto que persiste (3 o más detecciones) o que el clasificador de recortes de ALeRCE llama asteroide con probabilidad de 0.9 o más. Los casos dudosos se excluyen.
- **Tipo de objeto (curvas).** La clase más probable del clasificador de curvas de ALeRCE, con probabilidad de al menos 0.5. El modelo del sistema aprende a reproducirla con variables más simples.

{{ advertencia('Las etiquetas son reglas, no verdad absoluta. Los resultados miden qué tan bien se reproducen esas reglas en casos nuevos, no la precisión científica real.', 'Cómo leer los resultados') }}

Las imágenes de 63 × 63 píxeles (foto nueva, foto de referencia y diferencia entre ambas) se normalizan restando la mediana y dividiendo entre el percentil 99, y durante el entrenamiento se voltean y giran. Para las curvas se calculan 18 variables, entre ellas el número de mediciones, la duración, el brillo medio, la amplitud, la pendiente, el periodo y el color g−r (`caracteristicas()` en `curvas.py`). Los datos se parten **70 % entrenamiento, 15 % validación y 15 % prueba**, por objeto, en proporciones iguales por clase y con semilla fija (7), en `services/ia/datos.py`. **El modelo principal de cada tarea se elige con validación**; la prueba solo se usa para reportar (lo protege la prueba `test_el_principal_se_elige_con_validacion`).

## Red neuronal: ¿real o defecto?

{{ tabla('Modelos de visión para ZTF', ['Modelo', 'Papel', 'AUC validación', 'Exactitud prueba', 'F1 prueba', 'AUC prueba'], filas_modelos('vision')) }}

La red (clase `Red` en `services/ia/vision.py`) recibe los tres recortes como tres canales de una imagen y tiene cuatro bloques de convolución 3 × 3 con normalización por lotes y ReLU (16, 32, 64 y 64 filtros; los tres primeros reducen la imagen a la mitad), un promedio global, Dropout de 0.3 y una sola neurona de salida. Se entrena {{ v.historial | length }} épocas en lotes de 32 con AdamW y se conserva la época con mejor AUC de validación. Las dos líneas base son la regla «puntaje del telescopio ≥ 0.5» y una regresión logística sobre el centro de 21 × 21 de la imagen de diferencia. Se eligió **{{ nombre_modelo(v.principal) }}** por su AUC de validación ({{ '%.3f' % v.validacion[v.principal] }}). En prueba ({{ v.cnn.n }} objetos) acertó en {{ v.cnn.matriz[0][0] + v.cnn.matriz[1][1] }} y se equivocó en {{ v.cnn.matriz[0][1] + v.cnn.matriz[1][0] }}: {{ v.cnn.matriz[0][1] }} falsos que creyó reales y {{ v.cnn.matriz[1][0] }} reales que creyó falsos.

{{ nota('El puntaje del telescopio sirve de referencia, no compite: se usó para definir qué es «falso», por lo que su resultado está favorecido.') }}

**Grad-CAM** es una técnica que marca en qué parte de la imagen se fijó la red para decidir. La ficha de cada candidato la muestra como «Dónde miró la red» (ruta `GET /api/v1/objetos/{oid}/gradcam.png`).

{{ figura_ruta(raiz ~ '/modelos/resultados/vision_gradcam.png', 'Grad-CAM: arriba, la imagen de diferencia; abajo, dónde se fijó la red (más claro = más atención)') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/vision_curva_aprendizaje.png', 'Curva de aprendizaje: error de entrenamiento y AUC de validación por época', ancho='62%') }}

## La red en otro telescopio: Rubin

{% if r %}
El sistema también recibe las alertas públicas del Observatorio Rubin a través de ALeRCE. Sus recortes miden 31 × 31 píxeles a 0.2″ por píxel (los de ZTF, 63 × 63 a 1″), así que son imágenes de otro tipo. Primero se midió la red de ZTF tal cual y después se compararon varias formas de adaptarla, eligiendo con validación (`services/ia/vision_rubin.py`).

{{ tabla('Modelos de visión para Rubin (' ~ r.n ~ ' objetos: ' ~ r.reales ~ ' reales y ' ~ r.falsos ~ ' falsos)', ['Modelo', 'Papel', 'AUC validación', 'Exactitud prueba', 'F1 prueba', 'AUC prueba'], filas_modelos('vision_rubin')) }}

La red de ZTF sin reentrenar logró AUC {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_rubin }} en Rubin, contra {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_ztf }} en ZTF. Se eligió **{{ nombre_modelo(r.principal) }}** (AUC de validación {{ '%.3f' % r.validacion[r.principal] }}); en prueba ({{ r.prueba[r.principal].n }} objetos) logró AUC {{ '%.3f' % r.prueba[r.principal].auc_roc }}.

{{ nota('En los datos publicados, ninguna alerta de Rubin se dispara con una detección de confiabilidad menor a 0.5: en los ' ~ rubin.unica_n ~ ' objetos de una sola detección la mínima es ' ~ rubin.unica_min ~ ', y de las ' ~ rubin.ultima_n ~ ' detecciones más recientes de cada objeto, ' ~ rubin.ultima_bajo ~ ' están por debajo. Por eso la etiqueta «falso» de ZTF no existe en Rubin; aquí «falso» es una detección única que el clasificador de recortes de ALeRCE para Rubin llama artefacto con probabilidad de 0.9 o más, y «real» es un asteroide o un objeto con 3 o más detecciones que ALeRCE no llama artefacto.', 'Qué es «falso» en Rubin') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/rubin_comparacion.png', 'AUC en prueba con recortes de Rubin', ancho='66%') }}

El clasificador de curvas y el detector de rarezas se entrenaron con ZTF y **no se aplican a Rubin**: ALeRCE aún no publica etiquetas de curvas para Rubin, y aplicarlos sin medir sería inventar.
{% endif %}

## Curvas de luz: ¿qué tipo de objeto es?

Una **curva de luz** es la lista de mediciones del brillo de un objeto a lo largo del tiempo. Su forma dice mucho del tipo de objeto: una supernova sube y baja una sola vez, una estrella variable sube y baja con un ritmo.

{{ tabla('Modelos de curvas de luz', ['Modelo', 'Papel', 'F1 validación', 'Exactitud prueba', 'F1 prueba', '—'], filas_modelos('curvas')) }}

En validación ganó **{{ nombre_modelo(c.principal) }}** (F1 macro {{ '%.3f' % c.validacion[c.principal] }} contra {{ '%.3f' % c.validacion.curvas_logistica }} de la regresión logística), y por eso es el principal.{% if c.logistica.f1_macro > c.random_forest.f1_macro and c.principal == 'curvas_random_forest' %} En la prueba la regresión logística quedó por encima ({{ '%.3f' % c.logistica.f1_macro }} contra {{ '%.3f' % c.random_forest.f1_macro }}), pero con {{ c.principal_metricas.n }} objetos de prueba esa diferencia es inestable; cambiar de modelo por ese resultado sería elegir con la prueba, justo lo que se evita.{% endif %}

{{ tabla('Resultados por clase del modelo principal (prueba)', ['Clase', 'Precisión', 'Recall', 'F1', 'Casos'], filas_por_clase()) }}

{{ figura_ruta(raiz ~ '/modelos/resultados/curvas_importancia.png', 'Importancia de variables: cuánto cae el F1 al revolver cada una', ancho='72%') }}

La variable más importante fue **{{ c.importancia[0].variable }}**, seguida de **{{ c.importancia[1].variable }}** y **{{ c.importancia[2].variable }}**.

## Detector de rarezas

Un **Isolation Forest** separa los datos con cortes al azar; los casos poco comunes quedan aislados con pocos cortes. Como no hay una respuesta correcta de qué es «raro», se evalúa con **clases retenidas**: se entrena solo con las clases normales y se mide si da un puntaje más alto a las que nunca vio ({{ c.anomalias_clases_retenidas.clases_retenidas | map('clase_es_f') | join(' y ') }}). Resultado: AUC {{ '%.3f' % c.anomalias_clases_retenidas.auc }}, donde 0.5 sería adivinar.

{{ tabla('Fichas de los modelos', ['Campo', 'Red neuronal', 'Clasificador de curvas', 'Detector de rarezas'], [
 ['Propósito', 'Decidir si una detección es real', 'Sugerir el tipo de objeto', 'Medir qué tan rara es la curva'],
 ['Entrada', 'Tres imágenes de 63 × 63', '18 variables de la curva', '18 variables de la curva'],
 ['Salida', 'Probabilidad de ser real', 'Clase y probabilidad', 'Rareza de 0 a 1'],
 ['Datos', v.n ~ ' objetos (' ~ v.reales ~ ' reales, ' ~ v.falsos ~ ' falsos)', c.n ~ ' objetos con 20 o más mediciones', c.n ~ ' objetos'],
 ['Resultado en prueba', 'AUC ' ~ ('%.3f' % v.cnn.auc_roc), 'F1 macro ' ~ ('%.3f' % c.principal_metricas.f1_macro), 'AUC ' ~ ('%.3f' % c.anomalias_clases_retenidas.auc) ~ ' (clases retenidas)'],
 ['Limitaciones', 'Etiquetas por reglas (débiles); los falsos tienen una sola detección', 'Reproduce a otro clasificador; pocas clases', 'Indicador indirecto de rareza'],
 ['Uso previsto', 'Ordenar para revisión humana', 'Orientar al revisor', 'Señalar casos poco comunes']], clase='dic') }}

## Agente de prioridad

El agente no es una red neuronal: razona con conocimiento escrito, maneja la incertidumbre con probabilidad y lógica difusa, y deja escrito por qué decidió. Está en `services/ia/agente/motor.py` (función `evaluar()`) y lo llama `generar_candidatos()` de `services/pipeline.py` con el comando `make candidatos`.

Es un **agente basado en utilidad**: percibe (lee de Oracle lo que dijeron los modelos, la antigüedad, el brillo y el número de observaciones), decide (calcula una utilidad de 0 a 1) y actúa (guarda los candidatos y arma el plan).

**Conocimiento.** La base de conocimiento es un archivo separado del código (`services/ia/agente/base_conocimiento.yaml`). Contiene una **red semántica**: cada clase pertenece a una familia («es un») y el agente razona sobre la familia.

{{ tabla('Red semántica de clases', ['Familia', 'Clases', 'Descripción', 'Interés (supuesto)'], filas_red(), clase='dic') }}

**Probabilidad (Bayes).** El agente parte de una probabilidad previa de {{ kb.bayes.prior_interesante }} de que un candidato valga la pena y la actualiza con dos evidencias usando el **teorema de Bayes**, que dice cómo cambiar una probabilidad cuando llega información nueva: lo que opina la red neuronal (corregido por la proporción de reales con que se entrenó, {{ pct(kb.bayes.prevalencia_entrenamiento_real, 0) }}) y la rareza de la curva (razones de verosimilitud de {{ kb.bayes.razon_verosimilitud_anomalia.bajo }}, {{ kb.bayes.razon_verosimilitud_anomalia.medio }} y {{ kb.bayes.razon_verosimilitud_anomalia.alto }} según el nivel).

**Lógica difusa.** Permite decir que algo es «bastante brillante» en un grado entre 0 y 1, en lugar de solo sí o no. Hay tres conceptos, cada uno con una función en forma de trapecio (`trapecio()` en `motor.py`):

{{ tabla('Funciones de pertenencia', ['Concepto', 'Trapecio [a, b, c, d]', 'Peso'], [['Brillo (magnitud; menor es más brillante)', kb.difusa.brillo_mag | join(', '), kb.difusa.pesos.brillo], ['Recencia (días desde la última detección)', kb.difusa.reciente_dias | join(', '), kb.difusa.pesos.reciente], ['Evidencia (número de observaciones)', kb.difusa.evidencia_detecciones | join(', '), kb.difusa.pesos.evidencia]]) }}

**Reglas de producción.** Son reglas «si… entonces…». Se evalúan por prioridad y las marcas que deja una pueden disparar otra (encadenamiento hacia adelante). Una regla puede descartar un candidato.

{{ tabla('Reglas del agente', ['Regla', 'Prioridad', 'Si…', 'Entonces…'], filas_reglas(), clase='dic') }}

**Explicación.** Cada decisión se traduce a frases simples y conserva su traza técnica; la ficha del candidato las muestra en «En pocas palabras» y en «Ver detalle técnico». Ejemplo real, tomado del candidato mejor clasificado al generar este documento:

{% if ejemplo %}
{{ lista_html(filas_frases() | map('first') | map('e') | list) }}
{% endif %}

## Planificador de la noche

Armar el plan es un **problema de satisfacción de restricciones**: hay que repartir horarios cumpliendo reglas. Cada candidato necesita una ranura de {{ kb.observacion.ranura_min }} minutos dentro de la noche astronómica (Sol a más de 18° bajo el horizonte), a más de {{ kb.observacion.altitud_min_deg }}° de altura, a más de {{ kb.observacion.separacion_luna_min_deg }}° de la Luna y sin compartir ranura. La visibilidad se calcula con la biblioteca astropy. Se comparan una **estrategia voraz** (toma siempre el mejor candidato que cabe) y una **ramificación y acotamiento** (revisa combinaciones y descarta las que no pueden mejorar la mejor encontrada). El código está en `services/ia/agente/planificador.py` y el plan se guarda con `crear_plan()` de `services/pipeline.py`.

{{ tabla('Plan de la noche guardado en la base', ['Observatorio', 'Considerados', 'Visibles', 'Utilidad voraz', 'Utilidad óptima', 'Nodos', 'Óptimo comprobado', 'Observaciones'], filas_planes_v2()) }}

Cuando sobra tiempo para todos los candidatos visibles, ambas estrategias coinciden. Para medir cuándo importa la búsqueda se resolvieron {{ estres.total }} problemas al azar más apretados (9 candidatos, 5 ranuras): la búsqueda superó a la voraz en {{ estres.mejoras }} casos ({{ pct(estres.mejoras / estres.total, 1) }}), con una mejora media de {{ pct(estres.ganancia_media, 1) }}.


## «Mira tu cielo»

La persona da **una foto del cielo tomada con su celular** (JPEG, PNG o WebP de hasta 5 MB) y, si la foto no los trae, la fecha, la hora y un lugar de una lista. Todo se calcula en la computadora, sin internet, en `analizar()` de `services/ia/tu_cielo.py`: primero el filtro «¿es cielo?» y después tres pasos. La pantalla muestra solo el resultado: una línea de resumen y tres bloques («Momento», «Arriba» y «Tu cielo»).

### Antes de todo: ¿la foto es del cielo?

El detector de estrellas encuentra puntos brillantes en cualquier imagen, así que antes hay que comprobar que la foto sea del cielo. `analizar()` llama a `preparar()` (endereza la foto y la reduce a 1024 px) y a `revisar()` de `services/ia/es_cielo.py`, un filtro sin red neuronal que mide dos cosas:

1. **Cielo arriba** (`cielo_arriba()`, debe ser al menos 0.60). En una miniatura de 256 px, la fracción de la mitad superior que es lisa, de color de cielo (oscuro, gris, azulado o anaranjado) y unida al borde de arriba. Un cuarto, una calle o una cara llenan esa mitad de objetos y texturas.
2. **Rectas perfectas** (`rectas_perfectas()`, deben ser a lo más 0.01). La fracción de bordes que es exactamente horizontal o vertical en tramos de 15 px o más. En una captura de pantalla el borde de un botón es una fila de píxeles idénticos; en una foto real el ruido de la cámara lo impide.

Si no pasa las dos, se lanza `NoEsCielo` y la API responde con el código 422 y `no_es_cielo`, las razones y las medidas: no se cuentan estrellas, no se pide fecha ni lugar y no se guarda nada.

{{ tabla('Calibración del filtro con 36 fotos: 21 cielos reales, 11 fotos que no son cielo y 4 capturas de pantalla del sistema (detalle en tests/fotos/CALIBRACION.md)', ['', 'Dice «es cielo»', 'Dice «no es cielo»'], [['Es cielo (21)', '21', '0'], ['No es cielo (15)', '2 (retrato_estudio y monitores_escritorio)', '13 (las 4 capturas y 9 de 11 fotos)']]) }}

Todas las fotos reales dan 0 en «rectas»; las 4 capturas de pantalla dan entre 0.065 y 0.109. En «cielo arriba» el margen es corto: el cielo más bajo da 0.63 (Luna entre nubes) y el no cielo más alto que se rechaza, 0.57 (un gato sobre un sofá azul oscuro).

{{ advertencia('Si la mitad de arriba es lisa y de color de cielo, el filtro no distingue: un fondo de estudio oscuro (retrato_estudio) o una pared lisa sobre unos monitores (monitores_escritorio) pasan como cielo; las dos fallas quedan como pruebas marcadas «xfail» (falla esperada). Tampoco detecta la foto que un celular le toma a una pantalla, porque esa foto no tiene bordes de píxeles idénticos.', 'Límites del filtro') }}

### Los tres pasos del análisis

**1. ¿Dónde y cuándo?** Se leen los **metadatos EXIF**, los datos que el celular guarda dentro de la foto (`leer_metadatos()`): fecha y hora con su zona horaria (si falta la zona, se supone la de la Ciudad de México), latitud, longitud y altitud del GPS, el rumbo de la brújula y la distancia focal, de la que se estima el campo de visión. Si falta la fecha o el lugar, como en las fotos reenviadas por WhatsApp, la API responde 422 con la lista de lo que falta y la pantalla lo pide. La lista de lugares está en `backend/sothix/setup/lugares.yaml`. Con el botón «Tomar foto con la cámara», el navegador mide el rumbo y la inclinación de la cámara con la brújula y el giroscopio del celular (`rumboCamara()` en `frontend/src/sensores.ts`) y los envía con el GPS y la hora.

**2. ¿Qué hay arriba?** Con astropy, sin internet, se calcula la altura del Sol y, con ella, la fase: de día, crepúsculo o noche astronómica (Sol a más de 18° bajo el horizonte). También la Luna (altura, dirección, parte iluminada y constelación en la que está) y los siete planetas, de Mercurio a Neptuno, con las posiciones que trae astropy (`_planetas()`). De cada planeta se calculan, como en un planetario: su brillo (la magnitud, con las fórmulas del Astronomical Almanac en `_magnitud()`), su distancia a la Tierra, su tamaño aparente, qué parte de su disco ilumina el Sol y, en Saturno, cuánto se abren sus anillos (`_fisica()`, con el triángulo Sol–Tierra–planeta). Junto con la Luna, también a qué hora salen, culminan y se ocultan en las 24 horas siguientes a la foto (`_proximos_eventos()`: se mide la altura cada 10 minutos y se busca dónde cruza el horizonte). Un planeta «se ve» si el Sol está al menos 6° bajo el horizonte y el planeta a 5° o más de altura y a más de 10° del Sol; además se dice si alcanza a simple vista (Mercurio a Saturno), con binoculares (Urano) o con telescopio (Neptuno). Para las constelaciones, el cielo visible se divide en cuadros de 2° × 2° y astropy dice en cuál cae cada cuadro, con los límites oficiales de las 88 constelaciones (`_constelaciones()`). Sumando los cuadros se sabe cuánto cielo ocupa cada una, y una constelación grande, como Piscis, no se pierde. Los nombres en español salen del atlas `frontend/public/datos/cielo_base.json`, con los del zodiaco en su forma común (Piscis, Tauro, Escorpio). Por último, los objetos del sistema que estaban arriba: los candidatos no descartados y los agujeros negros M87* y Sagitario A* (`backend/sothix/setup/agujeros_negros.yaml`). Todo esto lo junta `calcular_cielo()`.

**¿Qué cae en tu foto?** Si el celular dio el rumbo y la inclinación, la cámara se trata como una cámara simple que mira hacia ese rumbo y esa altura con el horizonte derecho. Su cuadro mide, en el lado largo, el ángulo que da el lente y, en el corto, lo que corresponde a la forma de la foto, vertical u horizontal (`campo_de_foto()`). Un punto del cielo cae en la foto si, visto desde la cámara, queda dentro de ese cuadro (`en_campo()`). Así se marcan las constelaciones que ocupan al menos el 1 % de la foto, los planetas, la Luna, el Sol y los objetos. Si solo se conoce el rumbo (por ejemplo, el que guarda la cámara en el EXIF), se compara el azimut con la mitad del campo.

**3. ¿Qué tan oscuro está tu cielo?** La visión por computadora es clásica, sin red neuronal (`mirar_foto()`): la foto pasa a gris; el fondo se estima por bloques de 32 × 32 px y se resta; el ruido se mide de forma que unas cuantas estrellas brillantes no lo alteren, y cuenta todo píxel que lo supera cinco veces. Esos píxeles se agrupan en manchas. Una estrella es una mancha pequeña, no alargada y con a lo más dos picos: se descartan las grandes (Luna, focos, ventanas), las alargadas (cables, edificios, aviones) y las de muchos picos (nubes iluminadas). También se mide el brillo del fondo, de 0 a 1. Después, la **lógica difusa** convierte el número de estrellas y el brillo del fondo en grados de 0 a 1 con la misma función `trapecio()` del agente, los combina en un **índice de cielo oscuro** y lo traduce a una categoría: urbano, suburbano, rural o muy oscuro (`indice_oscuridad()`). Por último compara lo que ve la foto con la fase calculada: un fondo claro en plena noche indica luz artificial, Luna o nubes, y así se dice.

La respuesta incluye la foto reducida con las estrellas marcadas en círculos. La foto vive solo en memoria durante la petición y nunca se guarda (capítulo 12).

{{ advertencia('«Mira tu cielo» no identifica cada estrella de la foto: para eso habría que comparar la foto con catálogos grandes de estrellas. Lo que muestra es qué hay en esa zona del cielo según la fecha, el lugar, el rumbo y la inclinación del celular; la Luna y los planetas se calculan, no se reconocen en la imagen. El índice de cielo oscuro es relativo: depende de la exposición automática de cada celular y no sustituye a un medidor calibrado.', 'Límites, dichos en pantalla') }}

## «Cómo funciona»: una alerta real, paso a paso

La pantalla «Cómo funciona» muestra el recorrido de una alerta real por todo el sistema (ruta `GET /api/v1/recorrido`, archivo `backend/sothix/routers/recorrido.py`). Este es el recorrido del candidato mejor clasificado al generar el documento{% if recorrido %} (clasificado como {{ recorrido.clase.es | lower }}){% endif %}:

{% if recorrido %}
{{ tabla('Recorrido de una alerta real', ['Paso', 'Área', 'Qué pasa'], filas_recorrido(), clase='ids') }}
{% endif %}
