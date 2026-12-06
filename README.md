# SothiX · Space Object Detection

**Versión 2.0.** Sistema de inteligencia artificial que recibe alertas astronómicas públicas (ZTF vía ALeRCE), separa las reales de las falsas, clasifica las curvas de luz, detecta comportamientos atípicos y propone a una persona qué objetos revisar primero y cuándo observarlos desde México. **Un candidato no es un descubrimiento**: el sistema nunca reporta a catálogos oficiales.

Proyecto académico del Tecnológico de Estudios Superiores de Huixquilucan para *Inteligencia artificial* y *Visión por computadora y machine learning*.

## Qué incluye

| Parte | Tecnología | Dónde |
|---|---|---|
| Ingesta de datos reales | Python, httpx, ALeRCE | `backend/sothix/ingest.py` |
| Base de datos | **Oracle** en Docker, SQLAlchemy 2, Alembic | `backend/sothix/models.py`, `backend/alembic/` |
| Visión por computadora | PyTorch (CNN) + Grad-CAM | `backend/sothix/vision.py` |
| Machine learning | scikit-learn (bosque aleatorio, Isolation Forest) | `backend/sothix/curvas.py` |
| Agente de IA | reglas, Bayes, lógica difusa, búsqueda | `backend/sothix/agente/` |
| API | FastAPI | `backend/sothix/api.py` |
| Interfaz | React, TypeScript, Vite (panel, ficha explicada, «Cómo piensa SothiX», mapa del cielo, reto, glosario) | `frontend/` |
| Vocabulario claro | YAML único para API, interfaz y documento | `backend/sothix/vocabulario.yaml` |
| Sesión y revisión humana | scrypt, cookie httpOnly, límite de intentos | `backend/sothix/seguridad.py` |
| Documentación | Markdown + WeasyPrint | `backend/docgen/`, `docs/` |

## Estructura

```
backend/        código Python (sothix/), migraciones (alembic/), generador de documentos (docgen/)
frontend/       interfaz web
modelos/        resultados de entrenamiento (figuras y métricas)
tests/          pruebas del backend (las del frontend: frontend/src/__tests__)
docs/           fuentes de la documentación y material generado
infra/          Docker Compose de desarrollo y de producción
scripts/        operación: usuarios Oracle, demostración, apagado
```

## Puesta en marcha

> **¿Eres del equipo y es tu primera vez?** Sigue la guía paso a paso: [INSTALACION.md](INSTALACION.md) (Linux, Windows con WSL, Mac y trabajo en equipo con git).

Requisitos: Linux, Docker, [uv](https://docs.astral.sh/uv/) con Python 3.13, Node 20+ y el contenedor Oracle `oracle23c` (imagen `container-registry.oracle.com/database/free`).

```
make env          # crea .env con contraseñas aleatorias (nunca se sube a git)
make install      # dependencias de Python y Node
make oracle-up    # crea/enciende Oracle en Docker y espera a que esté listo
make db-init      # crea los usuarios SOTHIX y SOTHIX_LECTOR en Oracle
make migrate      # crea las tablas
make db-lector    # permisos de solo lectura
make ingest       # descarga una muestra real (tarda; respeta los límites de ALeRCE)
make entrenar     # entrena visión y curvas de luz
make candidatos   # el agente prioriza y arma el plan de la noche
make usuario-demo # cuenta para marcar candidatos (contraseña en .env)
make demo         # API en :8000 e interfaz en :5173
```

- Interfaz: http://127.0.0.1:5173 · API: http://127.0.0.1:8000/api/docs
- Apagar: `scripts/apagar.sh`
- Pruebas: `make test` · Análisis estático: `make lint`
- Documentación: `make docs` (PDF) · `make entrega` · `make guia`

## Base de datos

Oracle, servicio `FREEPDB1`, esquema `SOTHIX`. Usuario de solo lectura `SOTHIX_LECTOR` para DBeaver (conexión de tipo Oracle, host `127.0.0.1`, puerto `1521`, *Service name* `FREEPDB1`) o SQL\*Plus. Las contraseñas están en `.env`.

## Configuración

Todas las variables están documentadas en `.env.example`. No hay secretos en el repositorio.

## Despliegue

Hay un `infra/docker-compose.prod.yml` listo, **sin desplegar**. Ver `docs/despliegue.md`.

## Licencia de los datos

Los datos provienen de la API pública de ALeRCE sobre ZTF; se citan sus condiciones en la documentación. No se redistribuyen.
