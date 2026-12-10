{% set v = m.vision %}{% set c = m.curvas %}{% set r = m.rubin %}
# Componentes de inteligencia

## Qué corresponde a cada materia

{{ tabla('Componentes por materia', ['Componente', 'Materia', 'Técnica', 'Código'], [
 ['Detector de detecciones reales', 'Visión y ML', 'Red neuronal convolucional + Grad-CAM', 'services/ia/vision.py'],
 ['Clasificador de curvas de luz', 'Visión y ML', 'Bosque aleatorio y regresión logística sobre 18 variables', 'services/ia/curvas.py'],
 ['Detector de rarezas', 'Visión y ML', 'Isolation Forest', 'services/ia/curvas.py'],
 ['Agente de prioridad', 'Inteligencia artificial', 'Reglas de producción, red semántica, Bayes, lógica difusa', 'services/ia/agente/motor.py'],
 ['Planificador de la noche', 'Inteligencia artificial', 'Satisfacción de restricciones con ramificación y acotamiento', 'services/ia/agente/planificador.py'],
 ['Agente conversacional «Pregúntale a SothiX»', 'Inteligencia artificial', 'Bayes ingenuo para la intención, reglas de producción y base de conocimiento', 'services/ia/agente/conversacion.py'],
 ['«Mira tu cielo»: ¿es cielo?', 'Visión y ML', 'Visión clásica: lisura (mediana y Sobel), color de cielo y rectas perfectas', 'services/ia/es_cielo.py'],
 ['«Mira tu cielo»: estrellas y fondo de la foto', 'Visión y ML', 'Visión clásica: fondo por bloques, umbral de 5σ con la MAD y filtros de forma', 'services/ia/tu_cielo.py'],
 ['«Mira tu cielo»: índice de cielo oscuro', 'Inteligencia artificial', 'Lógica difusa con trapecios y cálculo astronómico', 'services/ia/tu_cielo.py']]) }}

Las rutas son relativas a `backend/sothix/`.

## Materia 1 · Inteligencia artificial

El núcleo de esta materia es un **agente de priorización** que no es una red neuronal: razona con conocimiento escrito, maneja la incertidumbre con probabilidad y lógica difusa, y planifica con búsqueda. Sus técnicas siguen el programa nacional del TecNM para la asignatura SCC-1012 {{ cita('tecnm2016') }} (anexo D).

### Tipo de agente

Es un **agente basado en utilidad**: percibe (lee de Oracle lo que dijeron los modelos, la antigüedad, el brillo y el número de observaciones), decide (calcula una utilidad de 0 a 1) y actúa (guarda candidatos y arma el plan). Su entorno es parcialmente observable y la evidencia es incierta.

### Conocimiento representado

La base de conocimiento es un archivo YAML separado del código. Contiene una **red semántica** con relaciones «es-un»: cada clase pertenece a una familia y el agente razona sobre la familia.

{{ tabla('Red semántica de clases', ['Familia', 'Clases', 'Descripción', 'Interés (supuesto)'], filas_red(), clase='dic') }}

### Razonamiento con probabilidad (Bayes)

El agente parte de una probabilidad previa de {{ kb.bayes.prior_interesante }} de que un candidato valga la pena y la actualiza con dos evidencias usando el **teorema de Bayes**: lo que opina la red neuronal (corregido por la proporción de reales con que se entrenó, {{ pct(kb.bayes.prevalencia_entrenamiento_real, 0) }} al generar este documento) y la rareza de la curva (razones de verosimilitud de {{ kb.bayes.razon_verosimilitud_anomalia.bajo }}, {{ kb.bayes.razon_verosimilitud_anomalia.medio }} y {{ kb.bayes.razon_verosimilitud_anomalia.alto }} según el nivel).

### Lógica difusa

Permite decir que algo es «bastante brillante» en un grado entre 0 y 1. Hay tres conceptos con funciones trapezoidales; los de brillo y evidencia son «hombros» que se mantienen en 1 en su extremo favorable.

{{ tabla('Funciones de pertenencia', ['Concepto', 'Trapecio [a, b, c, d]', 'Peso'], [['Brillo (magnitud; menor es más brillante)', kb.difusa.brillo_mag | join(', '), kb.difusa.pesos.brillo], ['Recencia (días desde la última detección)', kb.difusa.reciente_dias | join(', '), kb.difusa.pesos.reciente], ['Evidencia (número de observaciones)', kb.difusa.evidencia_detecciones | join(', '), kb.difusa.pesos.evidencia]]) }}

{{ advertencia('En la versión 1 los trapecios de brillo y evidencia bajaban a cero en su extremo, de modo que un objeto con 300 observaciones contaba como «con poca evidencia». Se detectó al traducir el razonamiento a lenguaje claro y se corrigió en la versión 2.', 'Corrección respecto a la versión 1') }}

### Reglas de producción

El agente es un **sistema basado en reglas**: hechos, base de conocimientos y mecanismo de control. El control es **encadenamiento hacia adelante**: las reglas se evalúan por prioridad y las banderas que crea una pueden disparar otra (R6 depende de R3 y R4). Que una regla pueda descartar un candidato ante nueva evidencia es razonamiento **no monótono**.

{{ tabla('Reglas del agente', ['Regla', 'Prioridad', 'Si…', 'Entonces…'], filas_reglas(), clase='dic') }}

### Explicación

Cada decisión se traduce a frases simples y conserva su traza técnica. Ejemplo real, tomado del candidato mejor clasificado al generar este documento:

{% if ejemplo %}
{{ lista_html(filas_frases() | map('first') | map('e') | list) }}
{% endif %}

### Planificador de la noche

Armar el plan es un **problema de satisfacción de restricciones con optimización**: cada candidato necesita una ranura de {{ kb.observacion.ranura_min }} minutos dentro de la noche astronómica (Sol a más de 18° bajo el horizonte), a más de {{ kb.observacion.altitud_min_deg }}° de altura, a más de {{ kb.observacion.separacion_luna_min_deg }}° de la Luna y sin compartir ranura. La visibilidad se calcula con astropy {{ cita('astropy2022') }}. Se comparan una **estrategia voraz** y una **ramificación y acotamiento** que parte de la solución voraz y poda con una cota optimista (la suma de las utilidades alcanzables, la misma idea de un heurístico admisible en A*).

{{ tabla('Plan de la noche de ejecución', ['Observatorio', 'Considerados', 'Visibles', 'Utilidad voraz', 'Utilidad óptima', 'Nodos', 'Óptimo comprobado', 'Observaciones'], filas_planes_v2()) }}

Esta noche sobra tiempo para todos los candidatos visibles, así que ambas estrategias coinciden. Para medir cuándo importa la búsqueda se resolvieron {{ estres.total }} problemas aleatorios más apretados (9 candidatos, 5 ranuras): la búsqueda superó a la voraz en {{ estres.mejoras }} casos ({{ pct(estres.mejoras / estres.total, 1) }}), con una mejora media de {{ pct(estres.ganancia_media, 1) }}.

{{ tabla('Fichas del agente y del planificador', ['Campo', 'Agente de prioridad', 'Planificador de la noche'], [
 ['Propósito', 'Ordenar candidatos y explicar por qué', 'Asignar horarios de observación'],
 ['Entrada', 'Probabilidad de ser real, rareza, clase, brillo, antigüedad y observaciones', 'Candidatos priorizados, coordenadas y observatorio'],
 ['Salida', 'Utilidad de 0 a 1, banderas, frases y traza', 'Lista de horarios con altura y separación lunar'],
 ['Técnica', 'Reglas, red semántica, Bayes y lógica difusa', 'Satisfacción de restricciones; voraz y ramificación y acotamiento'],
 ['Limitaciones', 'Usa supuestos expertos no calibrados con astrónomos', 'No considera clima ni tiempo de apuntado variable']]) }}

### Agente conversacional «Pregúntale a SothiX»

Responde preguntas en lenguaje natural **sin modelo de lenguaje**: nada sale de internet y nada se inventa. Funciona en cinco pasos, y cada uno queda en una traza que se guarda con la respuesta (tabla `chat_turn`):

1. **Normaliza** la pregunta (minúsculas, sin acentos ni palabras vacías).
2. **Clasifica la intención** con un clasificador **Bayes ingenuo multinomial** con suavizado de Laplace, entrenado con frases de ejemplo de nueve intenciones (plan de la noche, por qué es raro, explicar un concepto, urgentes, prioritarios, cuántos, métricas, dónde está la IA y saludo).
3. **Reglas de producción** ajustan la decisión y extraen entidades: si se menciona un objeto (ZTF…), se explica ese objeto; «este objeto» se resuelve con el contexto de la conversación; un observatorio junto con «esta noche» lleva al plan.
4. **Consulta** la base y los modelos (candidatos, razonamiento del agente, plan, métricas, vocabulario) y **cita la fuente** de cada dato.
5. Si la probabilidad de la intención es menor que {{ conv.umbral }}, responde **«no lo sé»**.

{{ tabla('Evaluación del clasificador de intenciones (frases de prueba nunca usadas para entrenar)', ['Método', 'Exactitud', 'Casos'], [['Línea base: palabras clave', pct(conv.exactitud_palabras_clave, 1), conv.casos], ['Bayes ingenuo (elegido)', pct(conv.exactitud_bayes, 1), conv.casos]]) }}

{% if conv.errores %}
{{ nota('Errores en la prueba: ' ~ (conv.errores | map(attribute='frase') | join('; ')) ~ '. Se dejan a la vista para mostrar dónde falla.', 'Dónde falla') }}

{% endif %}

## Materia 2 · Visión por computadora y machine learning

### Datos y etiquetas

Los datos son {{ d.objetos_ztf }} objetos reales de ZTF y {{ rubin.objetos }} de Rubin ({{ d.detecciones }} mediciones y {{ d.recortes }} imágenes en total), descargados de ALeRCE {{ cita('forster2021') }}. No existe un conjunto público de verdad absoluta que cubra todo lo necesario, así que las etiquetas se construyeron con reglas explícitas:

- **Real o falso (visión).** «Falso» es un objeto con una sola detección cuyo puntaje real/falso del telescopio es menor a 0.25. «Real» es un objeto que persiste (3 o más detecciones) o que el clasificador de recortes de ALeRCE llama asteroide con probabilidad de 0.9 o más. Los casos ambiguos se excluyen.
- **Tipo de objeto (curvas).** La clase más probable del clasificador de curvas de ALeRCE {{ cita('sanchez2021') }} con probabilidad de al menos 0.5. El modelo de SothiX aprende a reproducirla con variables más simples.

{{ advertencia('Las etiquetas son reglas, no verdad absoluta. Los resultados miden qué tan bien se reproducen esas reglas en casos nuevos, no la precisión científica real.', 'Lectura correcta de las métricas') }}

### Preparación y evaluación

Las imágenes de 63 × 63 píxeles (foto nueva, foto de referencia y diferencia) se normalizan restando la mediana y dividiendo entre el percentil 99, y durante el entrenamiento se voltean y giran. Para las curvas se calculan 18 variables: número de mediciones, duración, brillo medio, desviación, amplitud, asimetría, curtosis, desviación absoluta mediana, pendiente, razón de von Neumann, fracción de subidas, posición del máximo, variabilidad frente al ruido, periodo y potencia de Lomb-Scargle, color g−r, número de filtros y error mediano. Los datos se parten **70 % entrenamiento, 15 % validación y 15 % prueba**, por objeto, estratificados y con semilla fija (7). **El modelo principal de cada tarea se elige con validación**; la prueba solo se usa para reportar.

### Visión: ¿real o defecto?

{{ tabla('Modelos de visión', ['Modelo', 'Papel', 'AUC validación', 'Exactitud prueba', 'F1 prueba', 'AUC prueba'], filas_modelos('vision')) }}

La red (`Red` en `services/ia/vision.py`) recibe los tres recortes como tres canales y tiene cuatro bloques de convolución 3 × 3 con normalización por lotes y ReLU (16, 32, 64 y 64 filtros; los tres primeros reducen a la mitad con *max pooling* 2 × 2), un promedio global, Dropout de 0.3 y una sola neurona de salida. Se entrena {{ v.historial | length }} épocas en lotes de 32 con AdamW (tasa 0.002, decaimiento de pesos 0.001) y entropía cruzada binaria ponderada por la proporción de clases, y se conserva la época con mejor AUC de validación. Las dos líneas base son la regla «puntaje del telescopio ≥ 0.5» y una regresión logística sobre el centro de 21 × 21 de la imagen de diferencia. Se eligió **{{ nombre_modelo(v.principal) }}** por su AUC de validación ({{ '%.3f' % v.validacion[v.principal] }}). En prueba ({{ v.cnn.n }} objetos) acertó en {{ v.cnn.matriz[0][0] + v.cnn.matriz[1][1] }} y se equivocó en {{ v.cnn.matriz[0][1] + v.cnn.matriz[1][0] }}: {{ v.cnn.matriz[0][1] }} falsos que creyó reales y {{ v.cnn.matriz[1][0] }} reales que creyó falsos.

{{ nota('El puntaje del telescopio sirve de referencia, no compite: se usó para definir qué es «falso», por lo que su resultado está favorecido.') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/vision_gradcam.png', 'Grad-CAM: arriba, la imagen de diferencia; abajo, dónde se fijó la red (más claro = más atención)') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/vision_curva_aprendizaje.png', 'Curva de aprendizaje: error de entrenamiento y AUC de validación por época', ancho='62%') }}

### Rubin: ¿sirve la red de ZTF en otro telescopio?

{% if r %}
Desde la versión 3.1, SothiX también recibe las alertas públicas del Observatorio Rubin vía ALeRCE {{ cita('rubin_politica_datos') }} {{ cita('alerce_cliente_multisurvey') }}. Sus recortes miden 31 × 31 píxeles a 0.2″ por píxel (ZTF: 63 × 63 a 1″): es otro **dominio**. Primero se midió la red de ZTF tal cual y después se compararon tres formas de adaptarse, eligiendo con validación.

{{ tabla('Modelos de visión para Rubin (' ~ r.n ~ ' objetos: ' ~ r.reales ~ ' reales y ' ~ r.falsos ~ ' falsos)', ['Modelo', 'Papel', 'AUC validación', 'Exactitud prueba', 'F1 prueba', 'AUC prueba'], filas_modelos('vision_rubin')) }}

La red de ZTF sin reentrenar logró AUC {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_rubin }} en Rubin, contra {{ '%.3f' % r.cambio_de_dominio.auc_red_ztf_en_ztf }} en ZTF. Se eligió **{{ nombre_modelo(r.principal) }}** (AUC de validación {{ '%.3f' % r.validacion[r.principal] }}); en prueba ({{ r.prueba[r.principal].n }} objetos) logró AUC {{ '%.3f' % r.prueba[r.principal].auc_roc }}.

{{ nota('En los datos publicados, ninguna alerta de Rubin se dispara con una detección de confiabilidad menor a 0.5: en los ' ~ rubin.unica_n ~ ' objetos de una sola detección la mínima es ' ~ rubin.unica_min ~ ', y de las ' ~ rubin.ultima_n ~ ' detecciones más recientes de cada objeto, ' ~ rubin.ultima_bajo ~ ' están por debajo. Las detecciones anteriores del historial sí pueden ser más bajas (' ~ rubin.todas_bajo ~ ' de ' ~ rubin.todas_n ~ '). Los datos no dicen si el filtro lo aplica Rubin o el broker. Por eso la etiqueta «falso» de ZTF (una detección con puntaje menor a 0.25) no existe en Rubin; aquí «falso» es una detección única que el clasificador de recortes de ALeRCE para Rubin llama artefacto con probabilidad de 0.9 o más, y «real» es un asteroide o un objeto con 3 o más detecciones que ALeRCE no llama artefacto. El modelo es un segundo filtro, y la confiabilidad de Rubin compite de forma justa porque no interviene en la etiqueta.', 'Qué es «falso» en Rubin') }}

{{ figura_ruta(raiz ~ '/modelos/resultados/rubin_comparacion.png', 'AUC en prueba con recortes de Rubin', ancho='66%') }}

El clasificador de curvas y el detector de rarezas se entrenaron con ZTF y **no se aplican a Rubin** hasta validarlos: ALeRCE aún no publica etiquetas de curvas para Rubin, y aplicarlos sin medir sería inventar.
{% endif %}

### Curvas de luz: ¿qué tipo de objeto es?

{{ tabla('Modelos de curvas de luz', ['Modelo', 'Papel', 'F1 validación', 'Exactitud prueba', 'F1 prueba', '—'], filas_modelos('curvas')) }}

En validación ganó **{{ nombre_modelo(c.principal) }}** (F1 macro {{ '%.3f' % c.validacion[c.principal] }} contra {{ '%.3f' % c.validacion.curvas_logistica }} de la regresión logística), y por eso es el principal.{% if c.logistica.f1_macro > c.random_forest.f1_macro and c.principal == 'curvas_random_forest' %} En la prueba la regresión logística quedó por encima ({{ '%.3f' % c.logistica.f1_macro }} contra {{ '%.3f' % c.random_forest.f1_macro }}), pero con {{ c.principal_metricas.n }} objetos de prueba esa diferencia es inestable; cambiar el modelo por ese resultado sería elegir con la prueba, justo lo que se evita.{% endif %}

{{ tabla('Resultados por clase del modelo principal (prueba)', ['Clase', 'Precisión', 'Recall', 'F1', 'Casos'], filas_por_clase()) }}

{{ figura_ruta(raiz ~ '/modelos/resultados/curvas_importancia.png', 'Importancia de variables: cuánto cae el F1 al revolver cada una', ancho='72%') }}

La variable más importante fue **{{ c.importancia[0].variable }}**, seguida de **{{ c.importancia[1].variable }}** y **{{ c.importancia[2].variable }}**.

### Detector de rarezas

Un **Isolation Forest** aísla con pocos cortes los puntos poco comunes. Como no hay verdad absoluta de «raro», se evalúa con **clases retenidas**: se entrena solo con las clases normales y se mide si puntúa más alto a las que nunca vio ({{ c.anomalias_clases_retenidas.clases_retenidas | map('clase_es_f') | join(' y ') }}). Resultado: AUC {{ '%.3f' % c.anomalias_clases_retenidas.auc }}, donde 0.5 sería el azar.

### Fichas de los modelos

{{ tabla('Fichas de los modelos de visión y machine learning', ['Campo', 'Red neuronal', 'Clasificador de curvas', 'Detector de rarezas'], [
 ['Propósito', 'Decidir si una detección es real', 'Sugerir el tipo de objeto', 'Medir qué tan rara es la curva'],
 ['Entrada', 'Tres imágenes de 63 × 63', '18 variables de la curva', '18 variables de la curva'],
 ['Salida', 'Probabilidad de ser real', 'Clase y probabilidad', 'Rareza de 0 a 1'],
 ['Datos', v.n ~ ' objetos (' ~ v.reales ~ ' reales, ' ~ v.falsos ~ ' falsos)', c.n ~ ' objetos con 20 o más mediciones', c.n ~ ' objetos'],
 ['Resultado en prueba', 'AUC ' ~ ('%.3f' % v.cnn.auc_roc), 'F1 macro ' ~ ('%.3f' % c.principal_metricas.f1_macro), 'AUC ' ~ ('%.3f' % c.anomalias_clases_retenidas.auc) ~ ' (clases retenidas)'],
 ['Limitaciones', 'Etiquetas por reglas; los falsos son recientes', 'Reproduce a otro clasificador; pocas clases', 'Indicador indirecto de rareza'],
 ['Uso previsto', 'Ordenar para revisión humana', 'Orientar al revisor', 'Señalar casos atípicos']], clase='dic') }}

## «Mira tu cielo»: las dos materias con la foto del usuario

Es la entrada que el usuario da a la IA y a la visión por computadora: **una foto del cielo tomada con su celular** (JPEG, PNG o WebP de hasta 5 MB) y, si la foto no los trae, la fecha, la hora y un lugar de una lista local. Todo se calcula en la computadora, sin internet, en `analizar()` de `services/ia/tu_cielo.py`: primero el filtro «¿es cielo?» y después tres pasos. La interfaz muestra solo el resultado: una línea de resumen y tres bloques («Momento», «Arriba» y «Tu cielo»).

### Antes de todo: ¿la foto es del cielo?

Una captura de pantalla de la propia aplicación daba «374 estrellas»: el detector encuentra puntos brillantes en cualquier imagen. Por eso `analizar()` llama primero a `preparar()` (endereza la foto y la reduce a 1024 px) y a `revisar(rgb)` de `services/ia/es_cielo.py`, un filtro de visión clásica sin red neuronal que mide dos cosas fáciles de explicar:

1. **Cielo arriba** (debe ser al menos 0.60). En una miniatura de 256 px, la fracción de la mitad superior que es lisa (la mediana borra estrellas y cables; el filtro de Sobel mide el cambio de brillo), de color de cielo (oscuro, gris, azulado, o anaranjado tenue de alumbrado o vivo de atardecer) y unida al borde de arriba. Un cuarto, una calle, un plato o una cara llenan esa mitad de objetos y texturas.
2. **Rectas perfectas** (deben ser a lo más 0.01). Entre los bordes fuertes, la fracción que es exactamente horizontal o vertical en tramos de 15 px o más. En una captura el borde de un botón es una fila de píxeles idénticos; en una foto real el ruido de la cámara lo impide.

Si no pasa las dos, se lanza `NoEsCielo` y la API responde 422 con `no_es_cielo`, las razones y las medidas: no se cuentan estrellas, no se pide fecha ni lugar y no se guarda nada. Tarda unos 70 a 125 ms con la foto de 1024 px.

{{ tabla('Calibración del filtro con 36 fotos: 21 cielos reales de Wikimedia Commons, 11 fotos que no son cielo y 4 capturas de la app (detalle en tests/fotos/CALIBRACION.md)', ['', 'Dice «es cielo»', 'Dice «no es cielo»'], [['Es cielo (21)', '21', '0'], ['No es cielo (15)', '2 (retrato_estudio y monitores_escritorio)', '13 (las 4 capturas y 9 de 11 fotos)']]) }}

Todas las fotos reales dan 0 en «rectas», y las 24 capturas de la versión 5.0 en `docs/generado/capturas` se rechazan todas, con valores entre 0.025 y 0.249: al menos 2.5 veces el umbral. En «cielo arriba» el margen es corto: el cielo más bajo da 0.63 (Luna entre nubes) y el no cielo más alto que se rechaza, 0.57 (un gato sobre un sofá azul oscuro).

{{ advertencia('Si la mitad de arriba es lisa y de color de cielo, el filtro no distingue: un fondo de estudio oscuro (retrato_estudio) o una pared lisa sobre unos monitores (monitores_escritorio) pasan como cielo; las dos fallas quedan como pruebas marcadas xfail. Tampoco detecta la foto que un celular le toma a una pantalla que muestra la app, porque esa foto no tiene bordes de píxeles idénticos.', 'Límites del filtro') }}

**1. ¿Dónde y cuándo?** Se leen los metadatos EXIF que guarda el celular: fecha y hora con su zona horaria (si falta la zona, se supone la de la Ciudad de México), latitud, longitud y altitud del GPS, el rumbo de la brújula y la distancia focal equivalente, de la que se estima el campo de visión. Si falta la fecha o el lugar, como en las fotos reenviadas por WhatsApp, que pierden sus metadatos, la API responde 422 con la lista de lo que falta y la interfaz lo pide. La lista de lugares es local (`setup/lugares.yaml`): ciudades de México, el TESH en Huixquilucan y los observatorios de San Pedro Mártir y Guillermo Haro. Como casi ninguna foto trae el rumbo, con el botón de cámara el navegador lo mide: los tres ángulos de la brújula y el giroscopio forman la matriz de rotación R = Rz(α)·Rx(β)·Ry(γ), que da el rumbo y la altura de la cámara de atrás (`rumboCamara`, `frontend/src/sensores.ts`); se envían con el GPS y la hora y mandan sobre el EXIF.

**2. ¿Qué hay arriba?** Con astropy {{ cita('astropy2022') }} y los datos de rotación terrestre que trae el paquete, se calcula la altura del Sol y, con ella, la fase: de día (Sol sobre el horizonte), crepúsculo (entre 0° y −18°) o noche astronómica (más de 18° bajo el horizonte). También la altura, la dirección y la fracción iluminada de la Luna, las constelaciones sobre el horizonte y los objetos de SothiX que estaban arriba: los candidatos no descartados y los agujeros negros M87* y Sagitario A* (`setup/agujeros_negros.yaml`). Si se conoce el rumbo (de la foto o del celular), se marcan los que caen dentro del campo de la cámara («en tu dirección»).

**3. ¿Qué tan oscuro está tu cielo?** La visión por computadora es propia y clásica, sin red neuronal (`mirar_foto`): la foto, ya reducida a 1024 px de lado largo, pasa a gris; el fondo se estima por bloques de 32 × 32 px (mediana de cada bloque, filtro de mediana 3 × 3 entre bloques, interpolación y suavizado) y se resta. El ruido se mide con la MAD (σ ≈ 1.4826 · MAD, que unas cuantas estrellas brillantes no inflan) y cuenta todo píxel que supera 5σ. Esos píxeles se agrupan en manchas y en cada una se buscan máximos locales (filtro de máximo de 5 × 5). Una estrella es una mancha pequeña, no alargada y con a lo más dos picos: se descartan las grandes (Luna, focos, ventanas), las alargadas (cables, edificios, aviones) y las de muchos picos (nubes iluminadas). Cada estrella guarda su posición, su brillo y su relación señal-ruido. También se mide el brillo del fondo, de 0 a 1. Después, la **lógica difusa** convierte el número de estrellas y el brillo del fondo en grados de pertenencia con funciones trapezoidales (la misma función `trapecio` del agente), los combina en un **índice de cielo oscuro** de 0 a 1 y lo traduce a una categoría: urbano, suburbano, rural o muy oscuro. Por último, contrasta lo que ve la foto con la fase calculada: un fondo claro con el Sol arriba concuerda; un fondo claro en plena noche astronómica indica luz artificial, Luna o nubes, y así se dice.

La respuesta incluye la foto reducida con las estrellas detectadas marcadas en círculos y la explicación de cada grado difuso. La foto vive solo en memoria durante la petición y nunca se guarda (sección 12).

{{ tabla('Técnicas de «Mira tu cielo» y su lugar en las materias', ['Paso', 'Técnica', 'Materia y tema'], [
 ['¿Es cielo?', 'Lisura con mediana y Sobel, color de cielo, zona unida al borde y rectas perfectas', 'Visión y ML: procesamiento clásico de imágenes'],
 ['Metadatos', 'Lectura de EXIF y estimación del campo de visión', 'Visión y ML: adquisición y formato de imágenes'],
 ['Orientación de la cámara', 'Matriz de rotación con los ángulos de la brújula y el giroscopio', 'Visión y ML: geometría de la cámara'],
 ['Astronomía', 'Coordenadas horizontales del Sol, la Luna, las constelaciones y los objetos con astropy', 'IA: conocimiento del dominio para el agente'],
 ['Estrellas y fondo', 'Resta del fondo, umbral robusto y máximos locales', 'Visión y ML: procesamiento clásico de imágenes (IA 4.3, visión artificial)'],
 ['Índice de cielo oscuro', 'Funciones de pertenencia trapezoidales y reglas', 'IA 4.4: lógica difusa'],
 ['Coincidencia', 'Contraste entre la evidencia de la foto y la fase calculada', 'IA: razonamiento con evidencia']], clase='dic') }}

{{ advertencia('«Mira tu cielo» no identifica cada estrella de la foto: para eso habría que resolver la placa con catálogos e índices grandes, como hace Astrometry.net ' ~ cita('lang2010') ~ '. Lo que muestra es qué hay en esa zona del cielo según la fecha, el lugar y el rumbo; los cuásares y agujeros negros están en esa dirección aunque la cámara de un celular no pueda verlos. El índice de cielo oscuro es relativo: depende de la exposición automática de cada celular y no sustituye a un fotómetro calibrado.', 'Límites, dichos en pantalla') }}

## Cómo funciona: una alerta real, paso a paso

La página «Cómo funciona» muestra el recorrido de una alerta real por todo el sistema. Este es el recorrido del candidato mejor clasificado al generar el documento{% if recorrido %} (clasificado como {{ recorrido.clase.es | lower }}){% endif %}:

{% if recorrido %}
{{ tabla('Recorrido de una alerta real', ['Paso', 'Materia', 'Qué pasa'], filas_recorrido(), clase='ids') }}
{% endif %}

{% if 'como-funciona' in compuestas %}{{ figura_ruta(compuestas['como-funciona'], '«Cómo funciona» en modo oscuro, modo claro y celular') }}{% endif %}
