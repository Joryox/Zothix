# SothiX

**Sistema que reconoce estrellas, constelaciones y planetas en fotografías del cielo nocturno.**

Tomas una foto del cielo de noche con el celular. El servidor separa el cielo de lo que no es cielo (techos, árboles, edificios), encuentra las estrellas, reconoce cuáles son comparando los triángulos que forman con un catálogo de 5 044 estrellas, y devuelve la foto con las constelaciones, los nombres de las estrellas, los planetas y la Luna dibujados encima, como un planetario.

Es un sistema **cliente-servidor**: el servidor (Django, Django Ninja y Oracle, en Docker, desplegado en AWS) hace todo el cálculo; el cliente (React en el navegador) envía la foto y dibuja la respuesta.

Proyecto académico del Tecnológico de Estudios Superiores de Huixquilucan para *Inteligencia artificial* y *Visión por computadora y machine learning*. La versión 5 (supernovas) está en la etiqueta `v5.0-entrega`.

## Los 5 pasos

| Paso | Qué hace | Técnica | Archivo (`backend/sothix/services/ia/`) |
|---|---|---|---|
| 1. Leer la foto | Fecha, hora, lugar y sensores del celular | EXIF; brújula, inclinación y giro | `metadatos.py` |
| 2. Separar el cielo | Cuadritos de 32 px: cielo o no cielo | Regresión logística, bosque aleatorio y red convolucional, contra una regla | `segmentacion.py` |
| 3. Encontrar las estrellas | Puntos de luz dentro del cielo | Diferencia de gaussianas, umbral 5σ, manchas y centroides | `deteccion.py` |
| 4. Reconocer las estrellas | Qué estrella es cada punto y hacia dónde apuntaba la cámara | Triángulos con árbol KD, Kabsch (SVD), Bayes y mínimos cuadrados | `reconocimiento.py`, `camara.py` |
| 5. Dibujar y evaluar | Constelaciones, estrellas, planetas, Luna y horizonte; calidad del cielo | Proyección de cámara; lógica difusa | `superposicion.py`, `astronomia.py`, `calidad.py` |

Las cifras medidas (exactitud de cada modelo, tasa de reconocimiento) están en `docs/generado/segmentacion.json` y `docs/generado/reconocimiento.json`, y en la pantalla «Cómo funciona».

## Estructura

```
backend/
  sothix/        api.py y routers/        la API (Django Ninja)
                 services/ia/             los 5 pasos, en Python puro (sin Django)
                 core/ setup/ utils/      configuración, catálogo en CSV, sesión
  sothix_web/    proyecto Django: models.py (9 tablas), migraciones, admin y comandos de manage.py
  docgen/        genera el PDF, los diagramas (PlantUML), las capturas y la comprobación de coherencia
frontend/        interfaz (React, TypeScript, Vite): Inicio, Analizar, Planetario, Cómo funciona, Fotos de entrenamiento
deploy/          Docker Compose del servidor (Oracle + API + Caddy con HTTPS) y sus Dockerfile
fotos_entrenamiento/  fotos libres de Wikimedia con sus marcas de cielo y créditos
tests/           pruebas del servidor (las de la interfaz: frontend/src/__tests__)
docs/            fuentes del documento (requisitos, casos de uso, objetivos, glosario) y despliegue.md
scripts/         operación: Oracle, despliegue en AWS, respaldos, consola SQL
```

## Puesta en marcha (computadora)

> ¿Primera vez en el equipo? Sigue [INSTALACION.md](INSTALACION.md).

Requisitos: Linux (o WSL2), Docker, [uv](https://docs.astral.sh/uv/) con Python 3.13 y Node 20+.

```
make env              # .env con contraseñas aleatorias (nunca se sube a git)
make oracle-up        # Oracle en Docker
make install          # dependencias de Python y Node
make db-init          # usuarios SOTHIX y SOTHIX_LECTOR
make migrate          # las tablas (migraciones de Django)
make catalogo         # 5 044 estrellas, 88 constelaciones, 741 líneas
make importar-fotos CARPETA=fotos_entrenamiento/wikimedia
make entrenar         # entrena y compara los modelos del paso 2
make demo             # API en :8000 e interfaz en :5173 (apagar: scripts/apagar.sh)
```

- Interfaz: http://127.0.0.1:5173 · API: http://127.0.0.1:8000/api/docs · Admin: http://127.0.0.1:8000/api/admin/
- Pruebas: `make test` · Estilo: `make lint` · Métricas: `make evaluar`
- Documento: `make docs` · Coherencia: `make coherencia` · Entrega: `make entrega`

## Servidor en AWS

Tres contenedores (`deploy/docker-compose.yml`): Oracle (sin salida a internet), la API (Django con uvicorn) y Caddy (interfaz, reenvío de `/api` y HTTPS automático). Todo se maneja desde la computadora con `scripts/desplegar.sh` (`preparar`, `subir`, `modelos`, `admin`, `estado`, `respaldo`, `tunel`). Pasos completos, desde crear la cuenta de AWS: [docs/despliegue.md](docs/despliegue.md).

## Base de datos

Oracle Database Free, servicio `FREEPDB1`, esquema `SOTHIX`. Nueve tablas en tres grupos, creadas con las migraciones de Django: catálogo (`constelacion`, `estrella`, `linea_constelacion`), análisis (`analisis`, `estrella_reconocida`, `constelacion_reconocida`) y aprendizaje (`foto_entrenamiento`, `bloque_etiquetado`, `modelo`). **Nunca se guardan las fotos de los usuarios.** Usuario de solo lectura `SOTHIX_LECTOR` para DBeaver o `make sql`.

## Licencias de los datos

Catálogo y figuras de constelaciones: [d3-celestial](https://github.com/ofrohn/d3-celestial) (BSD-3). Fotografías: Wikimedia Commons, cada una con su autor y licencia (`fotos_entrenamiento/wikimedia/CREDITOS.md`, `frontend/public/ejemplos/CREDITOS.md`). Planetas y Luna: astropy (BSD-3). No se usa código de Stellarium.
