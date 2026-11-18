# Arquitectura

La arquitectura se describe con el modelo C4 {{ cita('c4model') }} (contexto en la sección 3, contenedores y componentes aquí) y con un diagrama de despliegue UML. Todos los diagramas se dibujan por código.

## Contenedores

{{ figura('c4_contenedores', 'Contenedores (nivel 2 del modelo C4)', ancho='92%') }}

La **interfaz web** (React y TypeScript) solo habla con la **API REST** (FastAPI). La API consulta Oracle, usa los modelos entrenados, ejecuta el agente y controla las sesiones. La **ingesta** se ejecuta por comando o desde el centro de control, consulta ALeRCE y guarda en Oracle. Todo lo que hace el sistema queda en una **bitácora de eventos** (tabla `system_event`), que la API transmite a la interfaz con *Server-Sent Events* (SSE): como se lee de Oracle, funciona aunque la ingesta corra en otro proceso.

## Componentes del backend

{{ figura('c4_componentes', 'Componentes del backend (nivel 3 del modelo C4)', ancho='92%') }}

## Despliegue

{{ figura('despliegue', 'Despliegue actual en la computadora de desarrollo', ancho='88%') }}

{{ nota('Existe un Docker Compose de producción (infra/docker-compose.prod.yml) con Oracle, la API y el sitio estático. No se ha desplegado; la sección 13 lista lo que falta.') }}

## Decisiones de diseño

{{ tabla('Decisiones de diseño y su justificación', ['Decisión', 'Alternativa', 'Motivo'], [
 ['FastAPI para la API', 'Django', 'Asíncrono, valida con Pydantic, genera la documentación OpenAPI sola y es el estándar para servir modelos. El administrador y el ORM de Django no aportaban aquí.'],
 ['Oracle en contenedor Docker', 'PostgreSQL', 'Requisito del proyecto; se usa un esquema propio (SOTHIX) en el contenedor existente. El controlador oracledb no necesita cliente instalado.'],
 ['SQLAlchemy 2 y Alembic', 'SQL a mano', 'Migraciones versionadas; los modelos y la base real son la fuente del diagrama entidad-relación.'],
 ['ALeRCE para ZTF y Rubin', 'Plataforma de datos de Rubin', 'API pública sin cuenta y con clasificaciones de referencia; la plataforma de Rubin exige derechos de datos.'],
 ['Red neuronal pequeña de 3 canales', 'Modelo preentrenado grande', 'Sin GPU y con imágenes de 63 × 63 píxeles: entrena en menos de un minuto y se explica con Grad-CAM.'],
 ['Selección de modelos con validación', 'Elegir el mejor en prueba', 'Elegir con la prueba sesga el resultado final; la prueba solo se usa para reportar.'],
 ['Agente con reglas, Bayes y lógica difusa', 'Una sola red neuronal', 'Cada técnica cubre un tema de IA y la decisión queda explicada.'],
 ['Ramificación y acotamiento en el plan', 'Solo estrategia voraz', 'Permite comprobar el óptimo y medir cuándo mejora a la voraz.'],
 ['Vocabulario único en YAML', 'Textos repartidos en el código', 'La API, la interfaz y este documento usan las mismas palabras.'],
 ['Sesión solo para marcar', 'Login para todo', 'Mirar sigue siendo libre; la identidad solo hace falta para registrar quién decidió.'],
 ['SSE desde la bitácora en Oracle', 'WebSockets o métricas en memoria', 'Unidireccional y simple; al leer de la base, los números son reales y sobreviven a reinicios.'],
 ['Imágenes del cielo por el servidor (SkyView)', 'Visor WebGL como única vía', 'Funciona en cualquier navegador y sin WebGL; con caché comprimida y una consulta por segundo como máximo.']]) }}
