# Historial de cambios

## 6.0 · enero de 2027 · Reconocer el cielo en una fotografía
- **Un solo tema:** el sistema reconoce estrellas, constelaciones y planetas en una foto del cielo nocturno. Se quitan las supernovas (ZTF, Rubin y ALeRCE), la ingesta, «En vivo» y el panel de candidatos; siguen en la etiqueta `v5.0-entrega`.
- **Los 5 pasos** en `services/ia/`:
  1. leer la foto (`metadatos.py`);
  2. separar el cielo de techos, árboles y edificios con un modelo entrenado (`segmentacion.py`: regresión logística, bosque aleatorio y red convolucional, comparados contra una regla);
  3. encontrar las estrellas con una diferencia de gaussianas (`deteccion.py`);
  4. reconocerlas con triángulos, árbol KD, Kabsch, Bayes y mínimos cuadrados (`reconocimiento.py`, `camara.py`);
  5. dibujar y evaluar la calidad del cielo con lógica difusa (`superposicion.py`, `calidad.py`).
- **Funciona sin sensores:** reconoce «a ciegas», y si la foto trae brújula la usa como primera suposición. Si no hay estrellas suficientes lo dice y no inventa.
- **Probado con fotos reales:** una estrella muy brillante ya no se descarta por «grande», las fotos recortadas se reconocen (se ajusta también el centro del lente), un cielo totalmente negro se analiza completo, una foto nocturna clara ya no se rechaza de entrada y se aceptan las fotos de celular con HDR (JPEG con una segunda imagen adentro).
- **Mediciones honestas:** `manage.py evaluar` usa cielos simulados con respuesta conocida, fotos en espejo (ninguna se debe reconocer) y un examen con fotos que no se usaron ni para entrenar ni para corregir (`tests/fotos/examen`). Semilla fija.
- **Sin fuga de datos:** cada foto de entrenamiento tiene un grupo (su autor o, si es del equipo, su noche) y todas las de un grupo van al mismo conjunto; si no, `entrenar_segmentacion` se niega a entrenar. El modelo activo se elige con validación cruzada de 4 partes, sin mirar las fotos de prueba.
- **Revisión del equipo a la vista:** «Fotos de entrenamiento» distingue las marcas propuestas de las que ya revisó una persona, y `make guardar-marcas` pasa las correcciones a `fotos_entrenamiento/wikimedia`.
- **Un solo ORM:** Django con 9 tablas en 3 grupos (catálogo, análisis, aprendizaje). Se quitan SQLAlchemy, Alembic y las 19 tablas del motor; `scripts/limpiar_v5.sh` borra las viejas de Oracle después de un respaldo.
- **Interfaz de 5 pantallas:** Inicio, Analizar (la foto con capas, como un planetario), Planetario, Cómo funciona y Fotos de entrenamiento (con sesión, para subir fotos y corregir cuáles cuadritos son cielo).
- **Servidor en AWS:** Docker Compose con Oracle, la API y Caddy (HTTPS automático con un dominio de DuckDNS), manejado con `scripts/desplegar.sh`. Sustituye a `make celular`.
- **Despliegue ensayado desde cero** en una computadora, con los mismos scripts. El ensayo encontró y corrigió dos fallas: la imagen de Oracle ya trae la base creada y se salta la carpeta `setup`, así que los usuarios se crean ahora en `startup`, si faltan; y a una base nueva le faltaba el permiso para respaldar. La versión de Oracle queda fija (23.26.3.0) y `scripts/restaurar.sh` regresa la base a un respaldo.
- **Documentación nueva:** 1 objetivo general y 4 específicos medibles; diagramas en PlantUML (entidad-relación con pata de gallo, en 3 grupos y sin cruces); imágenes de los 5 pasos generadas con una foto real; `make coherencia` revisa además los objetivos, las frases prohibidas y el número de páginas; la entrega incluye el respaldo SQL de las 9 tablas y los modelos entrenados.

## 5.0 · 10-dic-2026
- **Backend por capas**: `api.py` solo monta 11 routers (`routers/`), con `schemas/` y `utils/`; el motor queda en `services/` y toda la IA en `services/ia/`, sobre `core/`, `models/` y `setup/`. `services/` no importa Django ni Ninja.
- **Interfaz enfocada**: se quitan cuatro páginas (reto «¿Humano o IA?», glosario, galería de agujeros negros y mapa del cielo) y sus rutas de la API (`/reto`, `/galeria`, `/cielo/estado`). Se unen el plan en Supernovas («Plan de esta noche») y los modelos en «Cómo funciona» (`/como-funciona`; `/como-piensa` redirige). Modo presentación de seis pasos.
- **Se quita «Pregúntale»**: pantalla, rutas (`/preguntar`, `/conversaciones`), agente conversacional y tabla `chat_turn` (migración reversible `0008`). El sistema queda con siete pantallas y 19 tablas del motor.
- **«Mira tu cielo» muestra solo el resultado**: una línea de resumen y tres bloques (Momento, Arriba, Tu cielo).
- **«Mira tu cielo» más preciso**: los siete planetas y la Luna con su dirección, altura y constelación; las constelaciones se ubican por su área real (cuadros de 2° con los límites oficiales de astropy), ya no por un solo punto; el celular envía también la inclinación (`altura`) y lo que cae «en tu foto» sale de proyectar el cuadro de la cámara. Las del zodiaco con su nombre común (Piscis, Tauro, Escorpio). Cada planeta trae sus datos como en un planetario: brillo, distancia, tamaño, parte iluminada, anillos de Saturno y cuándo sale, culmina y se oculta (también la Luna).
- **Filtro «¿es cielo?»** (RF-37): visión clásica (cielo arriba y rectas perfectas) calibrada con fotos reales; si la imagen no es del cielo, 422 `no_es_cielo` sin pedir fecha ni guardar nada.
- **`make celular`**: enlace https temporal (túnel de Cloudflare) con QR; `make web-celular` también muestra QR. PWA instalable.
- Arreglo: `POST /candidatos/regenerar` ya no choca con la ficha (ruta `{int:cid}`).
- Sin la carpeta de especificaciones: el trabajo por frentes queda en los requisitos, las pruebas y las ramas de git.
- Documentación: diagramas de secuencia con los archivos reales y comprobación automática de sus rutas.

## 4.0 · 10-dic-2026
- **Django**: la capa web pasa de FastAPI a Django 5.2 + Django Ninja (mismas rutas y mismo JSON). Admin de Django de solo lectura en `/api/admin/`.
- **«Mira tu cielo»** (ciencia ciudadana): foto del cielo → EXIF → cielo calculado sin internet → estrellas detectadas e índice de cielo oscuro con lógica difusa. Se guarda la observación con consentimiento, nunca la foto.
- **Autosuficiencia**: modo sin red, imagen del cielo con respaldo al recorte local, réplica de alertas guardadas, `/api/v1/salud/detalle` y aviso de «datos locales». `make precargar-cielo` y `make respaldo`.
- **Interfaz más sencilla**: portada nueva con una sola acción («📷 Mira tu cielo»); la barra baja de 7 entradas a 3 (Mira tu cielo, Supernovas, Pregúntale) y el resto queda en «Más» en tres grupos. El panel pasa a `/panel`. Botón de cámara en celulares; guía de bienvenida y modo presentación empiezan por «Mira tu cielo».
- **Brújula, giroscopio y GPS del celular** en «Mira tu cielo» (RF-36): al tomar la foto con la cámara se envían el rumbo (matriz de rotación con alfa, beta y gama), la ubicación y la hora; se marcan las constelaciones y objetos en esa dirección. `make web-celular` sirve la interfaz por HTTPS en la red local.
- Arreglo: posición de la Luna (GCRS en lugar de ICRS).
- Especificaciones por frente en `specs/`; requisitos RF-30 a RF-35.

## 3.1 · 18-nov-2026
- Alertas de Rubin vía ALeRCE, red de visión reentrenada para Rubin, guía personal con navegación del código.

## 3.0
- Centro de control en vivo (SSE), explorador del cielo, galería de agujeros negros, «Pregúntale a SothiX» sin modelo de lenguaje.

## 2.0
- Interfaz en lenguaje claro, «Cómo piensa SothiX», sesión y revisión humana.

## 1.0
- Ingesta de ZTF, 15 tablas en Oracle, red convolucional, bosque aleatorio, Isolation Forest, agente y planificador.
