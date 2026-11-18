{% set v = m.vision %}{% set c = m.curvas %}
# Conclusiones y trabajo futuro

SothiX une las dos materias en una sola cadena: con {{ d.objetos }} objetos reales entrena modelos de visión y machine learning, los elige con validación y los mide en datos nunca vistos (red neuronal: AUC {{ '%.3f' % v.cnn.auc_roc }}; clasificador de curvas: F1 macro {{ '%.3f' % c.principal_metricas.f1_macro }}; detector de rarezas: AUC {{ '%.3f' % c.anomalias_clases_retenidas.auc }}), y sobre ellos un agente de inteligencia artificial razona con reglas, probabilidad y lógica difusa, explica sus decisiones y planifica la noche con búsqueda. La versión 2 hizo que cualquiera lo entienda. La versión 3 corrigió los errores encontrados (el recorrido ya no toma el control del scroll; el mapa ya no depende de servidores caídos) y agregó un centro de control que muestra en vivo, con datos reales, lo que el sistema consume y hace; un explorador del cielo; una galería de agujeros negros reales conectada con lo que SothiX clasifica, y un agente conversacional que responde con fuentes y dice «no lo sé».

**Trabajo futuro.**

- Conectar con las alertas de Rubin por los mismos brokers.
- Conseguir etiquetas confirmadas (por ejemplo, espectroscopía) para medir la precisión científica real.
- Calibrar los supuestos del agente con astrónomos.
- Flujo de alertas en tiempo real y reentrenamiento programado.
- Desplegar con HTTPS y dominio.
- Conectar Rubin por el TAP de ALeRCE (costo estimado en la sección 3) y, con autorización, la API de aproximaciones cercanas de JPL.
