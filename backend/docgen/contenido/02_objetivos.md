{% set v = m.vision %}{% set c = m.curvas %}
# Objetivos

## Objetivo general

Desarrollar un sistema cliente-servidor con Django, Django Ninja y una base de datos Oracle, con una interfaz en React, que analice las alertas astronómicas públicas de los telescopios ZTF y Rubin con visión por computadora, aprendizaje automático e inteligencia artificial para indicar qué objetos conviene revisar primero y a qué hora observarlos desde México, y que analice las fotos del cielo que toman los usuarios con su celular para decirles qué hay arriba y qué tan oscuro es su cielo.

## Objetivos específicos

Cada objetivo termina con el lugar donde se puede comprobar: la pantalla del sistema y el archivo del código. Las rutas de archivo son relativas a la carpeta del proyecto.

1. **Descargar y guardar los datos.** Descargar de ALeRCE alertas reales de ZTF y de Rubin con sus imágenes y su historial de brillo, guardarlas en Oracle sin duplicar objetos al repetir la descarga, y seguir trabajando con lo guardado cuando no hay internet. *Dónde se ve:* pantalla «En vivo» (botones «Ingerir de ZTF» e «Ingerir de Rubin», y «Filas en la base») y el aviso «Funcionando con datos locales»; archivos `backend/sothix/services/ingest.py`, `backend/sothix/services/rubin.py`, `backend/sothix/models/tablas.py` y `backend/sothix/services/salud.py`.

2. **Distinguir objetos reales de defectos.** Entrenar una red neuronal convolucional que mire las tres imágenes de cada alerta y estime la probabilidad de que sea un objeto real, y medirla contra modelos base con datos que nunca vio (resultado en prueba: AUC {{ '%.3f' % v.cnn.auc_roc }} en ZTF{% if m.rubin %} y {{ '%.3f' % m.rubin.prueba[m.rubin.principal].auc_roc }} en Rubin{% endif %}). *Dónde se ve:* ficha del candidato, sección «Las fotos de la alerta» (incluye «Dónde miró la red»), y «Cómo funciona», sección «Los modelos»; archivos `backend/sothix/services/ia/vision.py` y `backend/sothix/services/ia/vision_rubin.py`.

3. **Entender la curva de luz.** Clasificar el tipo de objeto a partir de cómo cambia su brillo y medir qué tan rara es esa curva (resultado en prueba: F1 macro {{ '%.3f' % c.principal_metricas.f1_macro }} del clasificador y AUC {{ '%.3f' % c.anomalias_clases_retenidas.auc }} del detector de rarezas). *Dónde se ve:* ficha del candidato, secciones «Curva de luz» y «Qué dice cada modelo»; archivo `backend/sothix/services/ia/curvas.py`.

4. **Priorizar y planear la noche.** Ordenar los candidatos con un agente que combina reglas, probabilidad (teorema de Bayes) y lógica difusa, que explique cada decisión en frases simples, y armar el plan de observación de la noche para los observatorios de San Pedro Mártir y Guillermo Haro. *Dónde se ve:* pantalla «Supernovas» (lista ordenada y sección «Plan de esta noche») y ficha del candidato, sección «En pocas palabras»; archivos `backend/sothix/services/ia/agente/motor.py`, `backend/sothix/services/ia/agente/planificador.py` y `backend/sothix/services/pipeline.py`.

5. **Responder preguntas en español.** Contestar preguntas escritas con palabras comunes usando solo los datos del propio sistema, decir de dónde sale cada dato y responder «no lo sé» cuando no está seguro. *Dónde se ve:* pantalla «Pregúntale»; archivos `backend/sothix/services/ia/agente/conversacion.py` y `backend/sothix/services/ia/agente/respuestas.py`.

6. **Analizar la foto del cielo de una persona.** Comprobar que la foto sea del cielo, calcular qué había arriba en la fecha y el lugar de la foto, contar las estrellas y estimar qué tan oscuro es ese cielo; guardar la observación solo con permiso, sin la foto y con el lugar redondeado. *Dónde se ve:* pantalla «Mira tu cielo»; archivos `backend/sothix/services/ia/es_cielo.py`, `backend/sothix/services/ia/tu_cielo.py` y `backend/sothix_web/models.py` (tabla `lab_observacion`).

7. **Servir el sistema y comprobarlo.** Publicar todo desde un servidor Django con una API documentada y un administrador de solo lectura, ofrecer una interfaz de ocho pantallas que también se abre en el celular, y verificar el sistema con pruebas automáticas ({{ pruebas.resumen[0][2] + pruebas.resumen[1][2] }} pruebas que pasan). *Dónde se ve:* `http://127.0.0.1:8000/api/docs`, `http://127.0.0.1:8000/api/admin/` y las ocho pantallas; archivos `backend/sothix/api.py`, `backend/sothix_web/settings.py`, `frontend/src/App.tsx`, `scripts/celular.sh` y la carpeta `tests/`.
