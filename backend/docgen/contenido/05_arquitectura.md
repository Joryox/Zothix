# 5. Arquitectura

La arquitectura se describe con el modelo C4 {{ cita('c4model') }}: contexto (capítulo 3), contenedores y componentes, más dos diagramas UML (despliegue y componentes por flujo). Los diagramas están dibujados por código, no a mano.

## 5.1 Contenedores

{{ figura('c4_contenedores', 'Contenedores del sistema (nivel 2 del modelo C4)', 'Elaboración propia con el modelo C4.', 'Oracle corre en un contenedor Docker; la API, los modelos y la ingesta corren con Python en la computadora.') }}

La **interfaz web** (React y TypeScript) solo habla con la **API REST** (FastAPI). La API consulta Oracle, invoca los modelos entrenados y llama al agente. La **ingesta** es independiente: se ejecuta por comando, consulta ALeRCE y guarda en Oracle. Los modelos leen y escriben en la misma base.

## 5.2 Componentes del backend

{{ figura('c4_componentes', 'Componentes del backend (nivel 3 del modelo C4)', 'Elaboración propia con el modelo C4.') }}

## 5.3 Despliegue

{{ figura('despliegue', 'Diagrama de despliegue UML', 'Elaboración propia con notación UML.', 'Para producción existe infra/docker-compose.prod.yml; no está desplegado.') }}

## 5.4 Decisiones de diseño justificadas

{{ tabla('Decisiones de diseño', ['Decisión', 'Alternativa considerada', 'Por qué se eligió'], [['FastAPI como marco de la API', 'Django', 'Es asíncrono, valida las entradas con Pydantic, genera la documentación OpenAPI sola y es el estándar para servir modelos de IA. El administrador y el ORM de Django no aportaban aquí.'], ['Oracle en contenedor Docker', 'PostgreSQL', 'Lo pidió el alumno y ya existía el contenedor oracle23c; se creó un esquema propio SOTHIX sin tocar los demás. El controlador oracledb funciona en modo delgado, sin instalar el cliente de Oracle.'], ['SQLAlchemy 2 y Alembic', 'SQL escrito a mano', 'Las migraciones versionadas y los modelos son la fuente única del esquema; el diagrama entidad-relación se lee de la base real.'], ['ALeRCE y ZTF como fuente', 'Datos de Rubin directos', 'API pública sin cuenta y datos etiquetados; Rubin distribuye por los mismos brokers.'], ['CNN pequeña de 3 canales', 'Modelo preentrenado grande', 'Sin GPU, 63 × 63 píxeles y pocos datos: una red pequeña entrena en menos de un minuto y se puede explicar con Grad-CAM.'], ['Bosque aleatorio sobre variables de la curva', 'Red recurrente', 'Pocos datos y necesidad de explicar: la importancia de variables es interpretable.'], ['Búsqueda con ramificación y acotamiento', 'Solo estrategia voraz', 'Permite demostrar el óptimo y medir cuánto mejora a la voraz.'], ['Reglas, Bayes y lógica difusa juntas', 'Solo una red neuronal', 'Cada técnica cubre una parte del temario de IA y la decisión queda explicable con traza.']], 'Elaboración propia.') }}
