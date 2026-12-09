# Introducción

## Propósito del documento

Este documento describe qué hace SothiX, cómo está construido, cómo se verificó y cómo se instala y usa. Está dirigido al profesor de las materias *Inteligencia artificial* y *Visión por computadora y machine learning*, y a quien quiera operar o continuar el sistema. La sección 8 separa lo que corresponde a cada materia y el anexo D relaciona cada tema con el lugar del sistema donde se aplica.

## Alcance

SothiX cubre desde la descarga de una muestra de alertas hasta el plan de observación de una noche: base de datos Oracle, tres modelos entrenados con sus líneas base, un agente de priorización, un planificador, una API documentada con Django y una interfaz web en modo claro y oscuro. Desde la versión 4 incluye además «Mira tu cielo», que analiza fotos del cielo tomadas por los usuarios, y funciona sin internet con los datos guardados. No incluye el envío de reportes a catálogos oficiales (Transient Name Server, Minor Planet Center) ni el despliegue en internet; la sección 13 deja lista la guía para hacerlo.

## Problema

Un telescopio moderno fotografía el cielo cada noche y compara cada foto con una anterior. Cada cambio genera una **alerta**: una estrella que brilla más, algo que aparece, algo que se mueve. El Observatorio Rubin emitió unas 800 000 alertas su primera noche y prevé hasta 7 millones por noche {{ cita('slac2026') }}. Esas alertas llegan por *brokers*, servicios intermediarios como ALeRCE, AMPEL, ANTARES, Fink, Lasair, Pitt-Google y Babamul. Además, muchas detecciones no son objetos reales sino defectos de cámara o rayas de satélites, un problema de investigación activo {{ cita('streakmind2026') }}. Revisar todo a mano es imposible; revisarlo bien con software permite incluso descubrir objetos en imágenes antiguas, como los 27 500 asteroides que encontró el algoritmo THOR en 2024 {{ cita('smithsonian2024') }}.

## Justificación

Las alertas de Rubin se distribuyen por los mismos brokers que ya publican las del telescopio ZTF {{ cita('bellm2019') }}. SothiX se construyó sobre ALeRCE y ZTF porque su API es pública, no pide cuenta y entrega curvas de luz e imágenes reales con clasificaciones de referencia {{ cita('forster2021') }}. En la versión 3.1 se conectó también Rubin, y quedó claro que no bastaba con cambiar el origen: hubo que convertir sus flujos, redefinir qué es «falso» y reentrenar la red (sección 8). El volumen de los datos permite entrenar y evaluar en una computadora personal.

## Objetivo social: ciencia ciudadana en México

El cielo oscuro se está perdiendo: más del 80 % de la población mundial vive bajo cielos con contaminación lumínica y la Vía Láctea ya no es visible para más de un tercio de la humanidad {{ cita('falchi2016') }}. Programas de ciencia ciudadana como Globe at Night invitan a cualquier persona a medir el brillo de su cielo y enviar la observación para conocer el problema {{ cita('globeatnight') }}.

SothiX lleva esa idea a escuelas y clubes de astronomía de México con **«Mira tu cielo»**: un estudiante toma una foto del cielo con su celular (que también aporta su brújula y su GPS) y el sistema le explica qué había arriba de él en ese momento (Sol, Luna, constelaciones y objetos que SothiX sigue) y qué tan oscuro es su cielo. Si la persona lo autoriza, la observación se guarda **sin la foto** y con el lugar redondeado a cerca de 1 km, y con muchas de ellas se forma un registro de la calidad del cielo nocturno. Todo funciona sin internet, en español, en una computadora sin tarjeta gráfica y con explicaciones de cada paso, lo que importa en escuelas sin conexión confiable. Contribuye al Objetivo de Desarrollo Sostenible 4, educación de calidad {{ cita('ods4') }}: la astronomía es una puerta de entrada a la ciencia, y aquí el estudiante aprende con datos de su propio cielo.

El beneficio original se mantiene: frente a los millones de alertas por noche que prevé Rubin {{ cita('slac2026') }}, SothiX ayuda a decidir cuáles revisar primero.

## Objetivos

**Objetivo general.** Desarrollar SothiX, un sistema web que analiza alertas astronómicas públicas de los surveys ZTF y Rubin con visión por computadora, machine learning e inteligencia artificial, para identificar los objetos reales y poco comunes y proponer a una persona cuáles revisar primero y en qué horario observarlos desde un observatorio mexicano, y que permite a estudiantes y clubes de astronomía analizar fotos de su propio cielo para formar, con su consentimiento, un registro ciudadano de la calidad del cielo nocturno.

**Objetivos específicos.**

1. Obtener y almacenar, en una base de datos Oracle normalizada hasta tercera forma normal, una muestra real de alertas de ZTF y del Observatorio Rubin a través del broker ALeRCE, con sus recortes de imagen y curvas de luz.
2. Entrenar una red neuronal convolucional que distinga detecciones reales de falsas en los recortes de imagen, compararla con dos modelos base mediante exactitud, F1 y AUC en un conjunto de prueba independiente, y medir y corregir su desempeño en otro telescopio (Rubin).
3. Entrenar un clasificador de curvas de luz y un detector de anomalías, y evaluarlos con métricas en datos de prueba: el clasificador frente a un modelo base y el detector frente al azar.
4. Implementar un agente inteligente que priorice los candidatos con reglas, razonamiento bayesiano y lógica difusa, que explique cada decisión y que responda preguntas en lenguaje natural citando sus fuentes.
5. Generar un plan de observación nocturno mediante búsqueda con restricciones (altura, Luna y horario) para observatorios de México.
6. Ofrecer una interfaz web responsiva, servida por una API en Django sobre Oracle, que explique los resultados en lenguaje claro y muestre en vivo lo que el sistema hace, y verificar el sistema con pruebas automáticas.
7. Analizar fotos del cielo de los usuarios con metadatos, cálculo astronómico, visión por computadora y lógica difusa, y guardar la observación solo con consentimiento, sin la foto y con la ubicación redondeada.
8. Garantizar que el sistema siga funcionando sin conexión a internet ni a servicios externos, con los datos y modelos guardados localmente.

## Convenciones y referencias

Para los requisitos se siguen como guía las prácticas de ISO/IEC/IEEE 29148 y para la arquitectura, el modelo C4 {{ cita('c4model') }}. Los términos técnicos se explican la primera vez que aparecen y se reúnen en el glosario (anexo A). Las fuentes se citan en formato APA 7 y cada una se comprobó automáticamente al generar este documento (anexo B). En el texto se dice *sistema* para referirse a SothiX completo.
