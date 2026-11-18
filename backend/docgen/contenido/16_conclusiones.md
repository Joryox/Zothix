{% set v = m.vision %}{% set c = m.curvas %}
# Conclusiones y trabajo futuro

SothiX une las dos materias en una sola cadena: con {{ d.objetos }} objetos reales entrena modelos de visión y machine learning, los elige con validación y los mide en datos nunca vistos (red neuronal: AUC {{ '%.3f' % v.cnn.auc_roc }}; clasificador de curvas: F1 macro {{ '%.3f' % c.principal_metricas.f1_macro }}; detector de rarezas: AUC {{ '%.3f' % c.anomalias_clases_retenidas.auc }}), y sobre ellos un agente de inteligencia artificial razona con reglas, probabilidad y lógica difusa, explica sus decisiones y planifica la noche con búsqueda. La versión 2 hace que cualquiera lo entienda: cada número tiene su frase, cada parte su materia y el recorrido «Cómo piensa SothiX» responde dónde está la IA.

**Trabajo futuro.**

- Conectar con las alertas de Rubin por los mismos brokers.
- Conseguir etiquetas confirmadas (por ejemplo, espectroscopía) para medir la precisión científica real.
- Calibrar los supuestos del agente con astrónomos.
- Flujo de alertas en tiempo real y reentrenamiento programado.
- Desplegar con HTTPS y dominio.
- Sonificación de las curvas de luz.
