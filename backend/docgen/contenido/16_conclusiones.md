{% set v = m.vision %}{% set c = m.curvas %}
# Conclusiones y trabajo futuro

SothiX une las dos materias en una sola cadena: con {{ d.objetos }} objetos reales entrena modelos de visión y machine learning, los elige con validación y los mide en datos nunca vistos (red neuronal: AUC {{ '%.3f' % v.cnn.auc_roc }}; clasificador de curvas: F1 macro {{ '%.3f' % c.principal_metricas.f1_macro }}; detector de rarezas: AUC {{ '%.3f' % c.anomalias_clases_retenidas.auc }}), y sobre ellos un agente de inteligencia artificial razona con reglas, probabilidad y lógica difusa, explica sus decisiones y planifica la noche con búsqueda. La versión 2 hizo que cualquiera lo entienda. La versión 3 corrigió los errores encontrados (el recorrido ya no toma el control del scroll; las imágenes del cielo ya no dependen de servidores caídos) y agregó un centro de control que muestra en vivo, con datos reales, lo que el sistema consume y hace; un explorador del cielo y un agente conversacional que responde con fuentes y dice «no lo sé». La versión 3.1 conectó las alertas públicas de Rubin y dejó una lección medible: un modelo entrenado con un telescopio no se lleva tal cual a otro (red de ZTF en Rubin: AUC {{ '%.3f' % m.rubin.cambio_de_dominio.auc_red_ztf_en_rubin if m.rubin else '—' }}; reentrenada: {{ '%.3f' % m.rubin.prueba[m.rubin.principal].auc_roc if m.rubin else '—' }}).

La versión 4 le dio al sistema un propósito social y lo hizo independiente. Con «Mira tu cielo», cualquier estudiante puede aplicar las dos materias a una foto de su propio cielo: visión por computadora propia para contar estrellas y medir el fondo, lógica difusa para estimar qué tan oscuro es y cálculo astronómico para saber qué había arriba, todo sin internet, y desde el celular la brújula, el giroscopio y el GPS dicen hacia dónde apuntaba; con su permiso, cada observación suma a un registro ciudadano de la contaminación lumínica, sin guardar fotos ni ubicaciones exactas. La capa web pasó a Django sin tocar el motor de IA ni la interfaz, y el sistema sigue funcionando cuando falla una fuente externa. En el camino se corrigió un error real: la Luna de «el cielo de esta noche» salía casi 180° fuera de lugar porque sus coordenadas se convertían al sistema baricéntrico (ICRS) en lugar del geocéntrico (GCRS), y los datos de rotación terrestre ya no caducan a los 30 días.

La versión 5.0 enfocó el sistema: menos páginas y más claras, un backend por capas donde la inteligencia no depende de la web, y un filtro de visión clásica que evita contar «estrellas» en algo que no es el cielo.

**Trabajo futuro.**

- Mapa público de las observaciones ciudadanas y comparación con mediciones calibradas del brillo del cielo.
- Cámara en vivo con las constelaciones dibujadas encima, como un planetario de bolsillo, y una aplicación nativa (APK) para el celular.
- Identificar las estrellas de cada foto resolviendo la placa con índices locales, sin internet.
- Clasificar curvas de luz de Rubin cuando ALeRCE publique etiquetas de curvas para ese survey.
- Conseguir etiquetas confirmadas (por ejemplo, espectroscopía) para medir la precisión científica real.
- Calibrar los supuestos del agente con astrónomos.
- Flujo de alertas en tiempo real y reentrenamiento programado.
- Desplegar con HTTPS y dominio.
- Con autorización de un dato de contacto, la API de aproximaciones cercanas de JPL.
