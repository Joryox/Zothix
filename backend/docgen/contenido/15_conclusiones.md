{% set v = m.vision %}{% set c = m.curvas %}
# Conclusiones

SothiX cumple su objetivo general: es un sistema cliente-servidor con Django y Oracle que toma alertas reales de ZTF y Rubin, las analiza con inteligencia propia y le dice a una persona qué revisar primero y cuándo observarlo desde México. Con {{ d.objetos }} objetos reales, los modelos se eligieron con validación y se midieron con datos que nunca vieron: la red neuronal logra AUC {{ '%.3f' % v.cnn.auc_roc }}, el clasificador de curvas F1 macro {{ '%.3f' % c.principal_metricas.f1_macro }} y el detector de rarezas AUC {{ '%.3f' % c.anomalias_clases_retenidas.auc }}. Sobre ellos, el agente ordena los candidatos con reglas, probabilidad y lógica difusa, explica cada decisión y arma el plan de la noche.

Aprendimos que un modelo entrenado con un telescopio no sirve tal cual en otro: la red de ZTF aplicada a Rubin logra AUC {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_rubin if m.rubin else '—' }}, y reentrenada con datos de Rubin, {{ '%.3f' % m.rubin.prueba[m.rubin.principal].auc_roc if m.rubin else '—' }}. También aprendimos a decir lo que no sabemos: las etiquetas son reglas, el filtro «¿es cielo?» tiene dos fallas conocidas que quedan como pruebas, y el índice de cielo oscuro es una estimación.

«Mira tu cielo» lleva la misma tecnología a cualquier persona con un celular: visión por computadora para contar estrellas, cálculo astronómico para saber qué había arriba y lógica difusa para estimar qué tan oscuro es el cielo, sin internet y sin guardar la foto.

Cada objetivo se puede comprobar en una pantalla y en un archivo (capítulo 2), cada requisito tiene su archivo y su prueba (anexo B), y `make coherencia` revisa que este documento, el código y la base digan lo mismo.

**Trabajo futuro.**

- Mapa público de las observaciones ciudadanas y comparación con mediciones calibradas del brillo del cielo.
- Identificar las estrellas de cada foto comparándola con catálogos guardados en la computadora.
- Clasificar curvas de luz de Rubin cuando ALeRCE publique etiquetas para ese telescopio.
- Conseguir etiquetas confirmadas para medir la precisión científica real.
- Calibrar los supuestos del agente con astrónomos.
- Descarga y reentrenamiento programados, y publicación en un servidor con HTTPS y dominio.
