# 2. Introducción

{{ logo_sothix() }}

*SothiX (Space Object Detection) es el sistema descrito en este documento. Su logotipo aparece aquí por ser la página interior de presentación; la portada conserva los logotipos institucionales.*

## 2.1 Propósito

Este documento describe el diseño, la construcción, las pruebas y el uso de SothiX, un sistema que recibe alertas astronómicas públicas, separa las reales de las falsas, clasifica las curvas de luz, detecta comportamientos atípicos y propone a una persona qué objetos mirar primero y en qué momento de la noche pueden observarse desde México. Se redactó para dos materias del mismo profesor: *Inteligencia artificial* y *Visión por computadora y machine learning*. El capítulo 11 relaciona cada tema de las dos materias con el lugar exacto del sistema donde se aplica, y los capítulos 9 y 10 explican por separado la parte que corresponde a cada una.

## 2.2 Alcance

El sistema cubre desde la descarga de una muestra de alertas hasta el plan de observación de una noche. Incluye una base de datos Oracle, tres modelos entrenados con sus líneas base, un agente que razona con reglas, probabilidad y lógica difusa, una API documentada y una interfaz web responsiva en modo claro y oscuro. **No** reporta nada a catálogos oficiales como el Transient Name Server o el Minor Planet Center: un candidato es una sugerencia para revisión humana, no un descubrimiento. Tampoco está desplegado en internet; el capítulo 16 deja lista la guía y la lista de lo que haría falta.

## 2.3 Problema

El Observatorio Vera C. Rubin emite alertas públicas desde el 24 de febrero de 2026, con unas 800 000 la primera noche y hasta 7 millones por noche a futuro {{ cita('slac2026') }}. Esas alertas se distribuyen mediante *brokers* (servicios intermediarios) como ALeRCE, AMPEL, ANTARES, Fink, Lasair, Pitt-Google y Babamul. Ninguna persona puede revisarlas todas. Además, una parte importante de lo que se detecta no es un objeto real, sino defectos de cámara o rayas de satélites, un problema de investigación activo {{ cita('streakmind2026') }}. Cuando la revisión se automatiza bien, también se pueden encontrar objetos en imágenes de archivo: en 2024 el algoritmo THOR halló unos 27 500 asteroides nuevos en imágenes antiguas {{ cita('smithsonian2024') }}.

## 2.4 Justificación

Los datos de Rubin llegan por los mismos brokers que ya distribuyen las alertas del *Zwicky Transient Facility* (ZTF) {{ cita('bellm2019') }}. Por eso SothiX se construyó sobre ALeRCE y ZTF: su API es pública, no exige cuenta y entrega curvas de luz y recortes de imagen reales; el sistema funcionaría con los datos de Rubin cambiando el origen de la ingesta {{ cita('forster2021') }}. Elegir ZTF permitió trabajar con datos que ya existen, con licencia clara y con un volumen manejable en una computadora personal sin tarjeta gráfica. El proyecto es útil para el alumno porque une dos materias en una sola cadena completa de ciencia de datos: datos reales, modelos con comparación honesta y un agente que decide con explicación.

## 2.5 Objetivos

*Estos objetivos son una propuesta de redacción pendiente de aprobación del alumno.*

**Objetivo general.** Construir un sistema de inteligencia artificial que reciba alertas astronómicas públicas, estime cuáles son reales y raras, y recomiende a una persona qué observar primero y cuándo desde un observatorio mexicano.

**Objetivos específicos.**

1. Ingerir de forma repetible una muestra real de alertas de ZTF vía ALeRCE y guardarla en una base Oracle normalizada.
2. Entrenar un modelo de visión que separe detecciones reales de falsas y compararlo con dos modelos base.
3. Entrenar un clasificador de curvas de luz y un detector de anomalías, con métricas medidas en datos de prueba.
4. Diseñar un agente que priorice con reglas, razonamiento bayesiano y lógica difusa, y que explique cada decisión.
5. Calcular con búsqueda y restricciones un plan de observación nocturno para observatorios de México.
6. Ofrecer una interfaz web accesible y una API documentada, y verificar todo con pruebas automáticas.

## 2.6 Definiciones, siglas y referencias

Los términos técnicos se explican la primera vez que aparecen y se reúnen en el glosario del capítulo 17. Las fuentes se citan en formato APA 7 y cada una se abrió y comprobó mediante un guion automático (capítulo 17); solo se citan las que respondieron y contenían los datos esperados. Se mencionan las prácticas de la norma ISO/IEC/IEEE 29148 para redactar requisitos y el modelo C4 {{ cita('c4model') }} para la arquitectura, como guías de estilo; **no se afirma que el proyecto cumpla la norma**.
