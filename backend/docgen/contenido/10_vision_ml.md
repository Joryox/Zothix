# 10. Visión por computadora y machine learning (materia 2)

Esta parte corresponde a la materia *Visión por computadora y machine learning*. Hay tres modelos con propósito distinto: una red convolucional que decide si una detección es real a partir de sus imágenes, un bosque aleatorio que clasifica la curva de luz y un detector de anomalías. Cada uno se compara contra modelos base simples, se mide en un conjunto de prueba separado y se reporta también dónde falla.

## 10.1 Datos y su licencia

Los datos son públicos y reales: {{ d.objetos }} objetos de ZTF con {{ d.detecciones }} detecciones y {{ d.recortes }} recortes, obtenidos por la API de ALeRCE {{ cita('forster2021') }} el 17 de noviembre de 2026. Cada conjunto se cita con su origen y condición en la Tabla del capítulo 3. No se redistribuyen: se guarda solo una muestra en la base local.

**Qué es una etiqueta aquí.** No existe un conjunto público de verdad de campo que cubra todo lo que se necesita, por lo que las etiquetas se construyeron con reglas explícitas y se dice cuáles son:

- *Real/falso (visión).* «Falso» es un objeto reciente con **una sola detección** y puntaje real/falso del survey menor a 0.25. «Real» es un objeto que **persiste** (3 o más detecciones) o que el broker clasifica como asteroide con probabilidad de 0.9 o más. Son **etiquetas débiles**: el objetivo es aprender a reconocer estos casos, no declarar la verdad absoluta. Los casos ambiguos (una detección con puntaje alto) se descartan del entrenamiento.
- *Clase de curva de luz.* La clase más probable del clasificador de curvas de luz de ALeRCE {{ cita('sanchez2021') }} con probabilidad de al menos 0.5. El modelo de SothiX es por tanto un **estudiante** de ese clasificador; se mide qué tanto lo reproduce con variables más simples.

## 10.2 Preparación

Los recortes de 63 × 63 píxeles (ciencia, plantilla y diferencia) se normalizan restando la mediana y dividiendo entre el percentil 99 del valor absoluto, y se recortan a [-1, 1], lo que vuelve comparables imágenes de noches distintas. Durante el entrenamiento se aplican volteos y giros de 90°. La partición es del **70 % entrenamiento, 15 % validación y 15 % prueba, estratificada y por objeto**, con semilla fija (7), de modo que un mismo objeto nunca aparece en dos particiones. Para las curvas de luz se calculan 18 variables: número de detecciones, duración, magnitud media, desviación, amplitud, asimetría, curtosis, desviación absoluta mediana, pendiente, razón de von Neumann, fracción de subidas, posición del pico, variabilidad respecto del ruido, periodo y potencia del periodograma de Lomb-Scargle, color g−r, número de bandas y error mediano.

{% set v = m.vision %}
## 10.3 Visión: real contra falso

{{ tabla('Muestra y particiones de la tarea de visión', ['Concepto', 'Cantidad'], [['Objetos etiquetados', v.n], ['Reales', v.reales], ['Falsos', v.falsos], ['Entrenamiento', v.por_particion.train], ['Validación', v.por_particion.val], ['Prueba', v.por_particion.test]], 'Tabla dataset_split de Oracle y vision_metricas.json.') }}

La **red convolucional** (CNN) tiene cuatro bloques de convolución, normalización por lotes y reducción, seguidos de un promedio global y una capa lineal con una sola salida; entra con tres canales (ciencia, plantilla, diferencia). Se entrena con AdamW, pérdida de entropía cruzada binaria con peso para el desbalance y se conserva la época con mejor AUC de validación. Se compara con dos modelos base: una **regla** que usa el propio puntaje real/falso del survey (≥ 0.5 es real) y una **regresión logística** sobre los píxeles centrales de la imagen de diferencia.

{{ tabla('Métricas de visión en el conjunto de prueba', ['Modelo', 'Exactitud', 'Precisión', 'Recall', 'F1', 'AUC ROC', 'AUC PR'], [['Regla con puntaje del survey (base)'] + [('%.3f' % v.base_rb[k]) for k in ['exactitud', 'precision', 'recall', 'f1', 'auc_roc', 'auc_pr']], ['Regresión logística sobre píxeles (base)'] + [('%.3f' % v.base_logistica[k]) for k in ['exactitud', 'precision', 'recall', 'f1', 'auc_roc', 'auc_pr']], ['CNN de tres canales'] + [('%.3f' % v.cnn[k]) for k in ['exactitud', 'precision', 'recall', 'f1', 'auc_roc', 'auc_pr']]], 'Medición propia (docgen lee modelos/resultados/vision_metricas.json).', 'La prueba tiene ' ~ v.cnn.n ~ ' objetos: las diferencias pequeñas no son concluyentes. La regla del survey participó en la definición de «falso», por lo que su resultado está favorecido.') }}

{{ tabla('Matriz de confusión de la CNN (prueba)', ['', 'Predicho falso', 'Predicho real'], [['Realmente falso', v.cnn.matriz[0][0], v.cnn.matriz[0][1]], ['Realmente real', v.cnn.matriz[1][0], v.cnn.matriz[1][1]]], 'Medición propia.') }}

{% if v.cnn.auc_roc > v.base_logistica.auc_roc %}La red supera a la regresión logística en AUC ({{ '%.3f' % v.cnn.auc_roc }} contra {{ '%.3f' % v.base_logistica.auc_roc }}), lo que indica que aprende patrones de forma de la imagen que los píxeles aislados no capturan.{% else %}La red no supera a la regresión logística en AUC; el resultado se reporta tal cual.{% endif %} {% if v.cnn.auc_roc >= v.base_rb.auc_roc %}También iguala o supera a la regla del survey ({{ '%.3f' % v.base_rb.auc_roc }}), aunque esa regla estuvo involucrada en las etiquetas.{% else %}Queda por debajo de la regla del survey ({{ '%.3f' % v.base_rb.auc_roc }}), que además participó en las etiquetas.{% endif %}

**Dónde falla.** En la prueba, la CNN se equivocó en {{ v.errores_prueba | length }} de {{ v.cnn.n }} objetos.{% if v.errores_prueba %} Los errores fueron: {% for e in v.errores_prueba %}{{ e.object_id }} (era {{ e.etiqueta }}, p real = {{ '%.2f' % e.p_real }}){% if not loop.last %}; {% endif %}{% endfor %}.{% endif %}

{{ figura_ruta(raiz ~ '/modelos/resultados/vision_gradcam.png', 'Explicación Grad-CAM de la CNN', 'Elaboración propia; técnica de ' ~ cita('selvaraju2017') ~ '.', 'Arriba, la imagen de diferencia; abajo, la zona donde la red se fija (más claro = más atención). Se muestran aciertos y errores de la prueba.') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/vision_curva_aprendizaje.png', 'Curva de aprendizaje de la CNN', 'Elaboración propia.', 'Pérdida de entrenamiento y AUC de validación por época.', '70%') }}

**Ficha del modelo vision_cnn.** *Propósito:* decidir si una detección es real. *Entrada:* tres recortes de 63 × 63. *Salida:* probabilidad de ser real. *Datos:* {{ v.n }} objetos con etiquetas débiles. *Limitaciones:* etiquetas construidas con reglas; los «falsos» son recientes y de una sola detección, lo que puede enseñar a la red rasgos de época además de rasgos de forma; muestra pequeña de prueba. *Uso previsto:* ordenar candidatos para revisión humana, no certificar objetos.

{% set c = m.curvas %}
## 10.4 Machine learning: curvas de luz

{{ tabla('Muestra por clase en la tarea de curvas de luz', ['Clase', 'Objetos'], c.por_clase.items() | list, 'Tabla dataset_split de Oracle.', 'Se conservan las clases con al menos 10 objetos. Entrenamiento: ' ~ c.por_particion.train ~ '; validación: ' ~ c.por_particion.val ~ '; prueba: ' ~ c.por_particion.test ~ '.') }}

El **bosque aleatorio** (400 árboles, peso balanceado por clase) se compara con dos líneas base: predecir siempre la clase más frecuente y una regresión logística con variables estandarizadas.

{{ tabla('Métricas de curvas de luz en el conjunto de prueba', ['Modelo', 'Exactitud', 'F1 macro'], [['Clase mayoritaria (base)', '%.3f' % c.base_mayoritaria.exactitud, '%.3f' % c.base_mayoritaria.f1_macro], ['Regresión logística (base)', '%.3f' % c.base_logistica.exactitud, '%.3f' % c.base_logistica.f1_macro], ['Bosque aleatorio', '%.3f' % c.random_forest.exactitud, '%.3f' % c.random_forest.f1_macro]], 'Medición propia (curvas_metricas.json).', 'El F1 macro promedia el F1 de cada clase sin ponderar por tamaño; penaliza ignorar las clases raras.') }}

{{ tabla('Resultados por clase del bosque aleatorio (prueba)', ['Clase', 'Precisión', 'Recall', 'F1', 'Soporte'], por_clase(c.random_forest.matriz, c.random_forest.clases), 'Calculado de la matriz de confusión.', 'Una clase con soporte pequeño produce métricas muy inestables.') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/curvas_matriz_confusion.png', 'Matriz de confusión del bosque aleatorio', 'Elaboración propia.', 'Filas: clase asignada por el broker; columnas: clase predicha.', '80%') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/curvas_importancia.png', 'Importancia de variables por permutación', 'Elaboración propia.', 'Caída del F1 al barajar cada variable en el conjunto de prueba; las barras de error son la desviación entre 15 repeticiones.', '80%') }}

{% if c.random_forest.f1_macro > c.base_logistica.f1_macro %}El bosque aleatorio supera a la regresión logística en F1 macro ({{ '%.3f' % c.random_forest.f1_macro }} contra {{ '%.3f' % c.base_logistica.f1_macro }}).{% else %}El bosque aleatorio no supera a la regresión logística en F1 macro ({{ '%.3f' % c.random_forest.f1_macro }} contra {{ '%.3f' % c.base_logistica.f1_macro }}).{% endif %} La variable más importante fue **{{ c.importancia[0].variable }}**, seguida de **{{ c.importancia[1].variable }}** y **{{ c.importancia[2].variable }}**.

**Ficha del modelo curvas_random_forest.** *Propósito:* sugerir la familia astronómica de un objeto a partir de su curva de luz. *Entrada:* 18 variables. *Salida:* clase y probabilidad. *Datos:* {{ c.n }} objetos con 20 o más detecciones. *Limitaciones:* reproduce las clases de otro clasificador, no una verdad de campo; clases con poco soporte; objetos con curvas cortas no se clasifican.

## 10.5 Detección de anomalías

Se usa un **Isolation Forest**: un bosque de árboles que aísla con pocos cortes los puntos poco comunes. Sin verdad de campo para «raro», se evalúa con el protocolo de **clases retenidas**: se entrena solo con los objetos de las clases «normales» y se mide si puntúa más alto a las clases que nunca vio.

{% if c.anomalias_clases_retenidas is defined %}
{{ tabla('Evaluación del detector de anomalías', ['Concepto', 'Valor'], [['Clases retenidas (tratadas como raras)', c.anomalias_clases_retenidas.clases_retenidas | join(', ')], ['Objetos raros', c.anomalias_clases_retenidas.n_raros], ['Objetos normales', c.anomalias_clases_retenidas.n_normales], ['AUC ROC (0.5 = azar)', '%.3f' % c.anomalias_clases_retenidas.auc]], 'Medición propia.', 'Es un indicador indirecto: «raro» significa aquí «de una clase nunca vista», no «descubrimiento».') }}
{% else %}El detector no pudo evaluarse con clases retenidas porque la muestra no tuvo suficientes clases.
{% endif %}

## 10.6 Errores y límites generales

Los modelos pueden fallar con objetos poco brillantes, con pocas detecciones o con familias poco representadas. Las métricas de este capítulo describen únicamente la muestra y las etiquetas descritas; no deben leerse como el desempeño del sistema sobre todo el cielo ni sobre alertas de Rubin.
