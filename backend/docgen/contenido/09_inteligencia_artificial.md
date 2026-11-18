# 9. Inteligencia artificial (materia 1)

Esta parte corresponde a la materia *Inteligencia artificial*. El núcleo es un **agente de priorización** que no es una red neuronal: razona con conocimiento representado de forma explícita, maneja incertidumbre con probabilidad y lógica difusa, y planifica con búsqueda. Sus decisiones se pueden leer. Las técnicas siguen los temas del programa nacional del Tecnológico Nacional de México para la asignatura (clave SCC-1012) {{ cita('tecnm2016') }}; el capítulo 11 las ubica una por una en el código.

## 9.1 Tipo de agente

Es un **agente basado en utilidad** (tema 1.7 del temario): percibe (lee de Oracle las predicciones de los modelos, la antigüedad, el brillo y el número de detecciones de cada objeto), decide (calcula una utilidad numérica) y actúa (guarda candidatos y arma el plan). Su entorno es parcialmente observable, porque no sabe si un objeto es verdaderamente interesante, y estocástico, porque la evidencia es incierta.

## 9.2 Conocimiento representado

La base de conocimiento vive en un archivo YAML (`backend/sothix/agente/base_conocimiento.yaml`), separado del código. Contiene una **red semántica** con relaciones «es-un» (tema 2.4): cada clase del broker pertenece a una familia, y el agente razona sobre la familia.

{{ tabla('Red semántica de clases (relación «es-un»)', ['Familia', 'Clases que contiene', 'Descripción', 'Interés relativo (supuesto)'], filas_red(), 'Archivo base_conocimiento.yaml.', 'El interés relativo es un supuesto experto y se puede editar sin tocar el código.') }}

## 9.3 Razonamiento probabilístico

Para estimar qué tan probable es que un candidato valga la pena, el agente aplica el **teorema de Bayes** (temas 2.8 y 2.9): parte de una probabilidad previa de {{ kb.bayes.prior_interesante }} y la multiplica, en forma de momios, por una razón de verosimilitud de cada evidencia. La de la visión es el momio que da la red de que la detección sea real, corregido por la proporción de reales con que se entrenó ({{ pct(kb.bayes.prevalencia_entrenamiento_real, 0) }} al ejecutar este documento). La de la anomalía toma valores supuestos de {{ kb.bayes.razon_verosimilitud_anomalia.bajo }}, {{ kb.bayes.razon_verosimilitud_anomalia.medio }} y {{ kb.bayes.razon_verosimilitud_anomalia.alto }} según el nivel. El resultado es una probabilidad posterior.

## 9.4 Lógica difusa

La lógica difusa (tema 4.4) permite decir que un objeto es «bastante brillante» en un grado entre 0 y 1. El agente usa funciones de pertenencia trapezoidales para tres ideas: brillo (más brillante, mejor), recencia (más reciente, mejor) y evidencia (más detecciones, mejor). Sus parámetros están en la base de conocimiento y se combinan con pesos.

{{ tabla('Funciones de pertenencia trapezoidales', ['Concepto', 'Trapecio [a, b, c, d]', 'Peso'], [['Brillo (magnitud)', kb.difusa.brillo_mag | join(', '), kb.difusa.pesos.brillo], ['Recencia (días desde la última detección)', kb.difusa.reciente_dias | join(', '), kb.difusa.pesos.reciente], ['Evidencia (número de detecciones)', kb.difusa.evidencia_detecciones | join(', '), kb.difusa.pesos.evidencia]], 'Archivo base_conocimiento.yaml.', 'Fuera de [a, d] la pertenencia es 0; entre b y c es 1; entre ambos extremos crece o decrece en línea recta.') }}

## 9.5 Reglas de producción

El agente es un **sistema basado en reglas** (tema 3): hechos, base de conocimientos y mecanismo de control. El control es **encadenamiento hacia adelante**: se evalúan las reglas por prioridad y, cuando una produce una bandera, otras reglas pueden dispararse con ella (por ejemplo, la regla R6 depende de las banderas que crean R3 y R4). Una regla puede descartar un candidato, lo que muestra razonamiento **no monótono** (tema 2.7): nueva evidencia puede cambiar una conclusión anterior.

{{ tabla('Reglas de producción del agente', ['Regla', 'Prioridad', 'Condición (si)', 'Acción (entonces)'], filas_reglas(), 'Archivo base_conocimiento.yaml.') }}

## 9.6 Utilidad y explicación

La utilidad de un candidato combina el posterior bayesiano, el interés de su familia, la pertenencia difusa ponderada y los bonos de las reglas. Cada paso queda registrado en una **traza** que la interfaz muestra, lo que corresponde a la explicación de un sistema experto (tema 4.6).
{% if ejemplo %}

{{ tabla('Traza de razonamiento del candidato mejor clasificado (' ~ ejemplo.oid ~ ')', ['Paso'], filas_traza(), 'Tabla candidate de Oracle, columna reasoning.', 'Prioridad ' ~ ('%.3f' % ejemplo.prioridad) ~ '; probabilidad de ser real ' ~ ('%.2f' % ejemplo.p_real) ~ '.') }}
{% endif %}

## 9.7 Planificación como búsqueda con restricciones

Armar el plan de observación es un **problema de satisfacción de restricciones con optimización** (temas 1.8, 3.2 y 3.3). Cada candidato necesita una ranura de {{ kb.observacion.ranura_min }} minutos dentro de la noche astronómica (Sol a más de 18° bajo el horizonte), con altura mínima de {{ kb.observacion.altitud_min_deg }}°, al menos {{ kb.observacion.separacion_luna_min_deg }}° de separación de la Luna y una sola observación por ranura. La visibilidad se calcula con astropy {{ cita('astropy2022') }}. El agente compara dos búsquedas:

- una **estrategia voraz**, que asigna a cada candidato, de mayor a menor utilidad, su primera ranura libre;
- una **ramificación y acotamiento**, una búsqueda en profundidad con poda que usa como cota optimista la suma de las utilidades pendientes (la misma idea de un heurístico admisible en A*), y que demuestra el óptimo cuando termina sin agotar su límite de {{ kb.observacion.limite_nodos }} nodos.

{{ tabla('Resultados del planificador para la noche de ejecución', ['Observatorio', 'Noche', 'Candidatos considerados', 'Visibles', 'Utilidad voraz', 'Utilidad óptima', 'Nodos', 'Óptimo comprobado', 'Elementos del plan'], filas_planes(), 'Tabla observation_plan de Oracle.', 'La noche es la del momento en que se generó el plan.') }}

En la noche real casi no hay competencia por el tiempo (hay más ranuras que candidatos visibles), por lo que la voraz ya alcanza el óptimo y la búsqueda lo demuestra en muy pocos nodos. Para medir cuándo importa la búsqueda se hizo un **experimento de estrés** con {{ estres.total }} problemas aleatorios de 9 candidatos y 5 ranuras con visibilidad parcial: la ramificación y acotamiento encontró un plan mejor que el voraz en {{ estres.mejoras }} de {{ estres.total }} casos ({{ pct(estres.mejoras / estres.total, 1) }}), con una mejora media de {{ pct(estres.ganancia_media, 1) }} de utilidad en esos casos. La prueba `test_voraz_nunca_supera_al_optimo` verifica con 20 casos aleatorios que el plan óptimo nunca es peor que el voraz y que dos candidatos jamás comparten ranura.

## 9.8 Uso opcional de modelos de lenguaje

SothiX **no usa** ningún modelo de lenguaje. Se dejó fuera a propósito: el núcleo es explicable con reglas, probabilidad y búsqueda, y un modelo de lenguaje podría agregarse después solo para redactar resúmenes, nunca para decidir.
