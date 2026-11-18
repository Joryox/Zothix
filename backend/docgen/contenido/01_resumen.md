{% set v = m.vision %}{% set c = m.curvas %}
# Resumen ejecutivo

**SothiX** es un sistema web que revisa alertas astronómicas públicas y le dice a una persona cuáles objetos del cielo conviene mirar primero y a qué hora observarlos desde México. Responde a un problema actual: desde febrero de 2026 el Observatorio Vera C. Rubin emite cientos de miles de alertas por noche {{ cita('slac2026') }}, muchas más de las que alguien puede revisar.

**Qué hace.** Toma alertas reales del telescopio ZTF y del Observatorio Rubin a través del servicio ALeRCE {{ cita('forster2021') }}, descarta los defectos de cámara, entiende cómo cambia el brillo de cada objeto, mide qué tan raro es y ordena los candidatos con un agente de inteligencia artificial que explica cada decisión. Al final propone un plan para la noche en dos observatorios mexicanos.

{{ tabla('Resultados principales, medidos en datos que los modelos nunca vieron', ['Componente', 'Materia', 'Resultado'], [
 ['Red neuronal real/falso (' ~ v.cnn.n ~ ' casos de prueba)', 'Visión y ML', 'AUC ' ~ ('%.3f' % v.cnn.auc_roc) ~ ' · exactitud ' ~ pct(v.cnn.exactitud, 0) ~ ' (línea base: AUC ' ~ ('%.3f' % v.base_logistica.auc_roc) ~ ')'],
 ['Clasificador de curvas de luz (' ~ c.principal_metricas.n ~ ' casos)', 'Visión y ML', 'F1 macro ' ~ ('%.3f' % c.principal_metricas.f1_macro) ~ ' (adivinar la clase más común: ' ~ ('%.3f' % c.mayoritaria.f1_macro) ~ ')'],
 ['Detector de rarezas', 'Visión y ML', 'AUC ' ~ ('%.3f' % c.anomalias_clases_retenidas.auc) ~ ' con clases nunca vistas (azar: 0.5)'],
 ['Red para Rubin (' ~ m.rubin.prueba[m.rubin.principal].n ~ ' casos de prueba)', 'Visión y ML', 'AUC ' ~ ('%.3f' % m.rubin.prueba[m.rubin.principal].auc_roc) ~ ' (la red de ZTF sin reentrenar: ' ~ ('%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_rubin) ~ ')'] if m.rubin else ['Red para Rubin', 'Visión y ML', 'sin entrenar'],
 ['Agente de prioridad', 'Inteligencia artificial', d.candidatos ~ ' candidatos ordenados y ' ~ d.descartados ~ ' descartados con su explicación'],
 ['Planificador de la noche', 'Inteligencia artificial', planes[0].n ~ ' observaciones programadas en ' ~ planes[0].obs if planes else '—'],
 ['Agente conversacional «Pregúntale a SothiX»', 'Inteligencia artificial', 'Intención correcta en ' ~ pct(conv.exactitud_bayes, 0) ~ ' de ' ~ conv.casos ~ ' frases de prueba (palabras clave: ' ~ pct(conv.exactitud_palabras_clave, 0) ~ ')'],
 ['Datos', '—', d.objetos ~ ' objetos reales (' ~ d.objetos_ztf ~ ' de ZTF y ' ~ rubin.objetos ~ ' de Rubin), ' ~ d.detecciones ~ ' mediciones y ' ~ d.recortes ~ ' imágenes en Oracle']]) }}

**Dónde está cada materia.** La materia de *Visión por computadora y machine learning* aporta los modelos que ven y aprenden de los datos: la red neuronal que mira las imágenes, el clasificador de curvas de luz y el detector de rarezas. La materia de *Inteligencia artificial* aporta el agente que razona con reglas, probabilidad y lógica difusa, y el planificador que busca el mejor horario. La interfaz marca cada parte con su materia y la página «Cómo piensa SothiX» muestra el recorrido completo de una alerta real. La versión 3 suma un centro de control en vivo con datos reales, un explorador del cielo con «el cielo de esta noche», una galería de agujeros negros reales y una conversación en lenguaje natural que cita sus fuentes. La versión 3.1 conecta las alertas públicas de Rubin y mide cuánto falla la red de ZTF en otro telescopio antes de reentrenarla.

{{ clave('El sistema funciona de punta a punta en una computadora personal sin tarjeta gráfica, con una base de datos Oracle en Docker y ' ~ (pruebas.resumen[0][2] + pruebas.resumen[1][2]) ~ ' pruebas automáticas en verde. Un candidato es una sugerencia para revisión humana: SothiX nunca reporta descubrimientos a catálogos oficiales.') }}
