# SothiX · Space Object Detection

Sistema **cliente-servidor** de inteligencia artificial (cliente: React en el navegador; servidor: Django con Django Ninja; base de datos: Oracle en Docker) que recibe alertas astronómicas públicas (ZTF y Rubin vía ALeRCE), separa las reales de las falsas, clasifica las curvas de luz, detecta comportamientos atípicos y propone a una persona qué objetos revisar primero y cuándo observarlos desde México. **Un candidato no es un descubrimiento**: el sistema nunca reporta a catálogos oficiales.

**Objetivo social: ciencia ciudadana en México.** En «Mira tu cielo» cualquier persona sube una foto del cielo tomada con su celular; SothiX lee cuándo y dónde se tomó, calcula qué hay arriba y mide con visión por computadora qué tan oscuro está ese cielo. Con su permiso guarda la observación (nunca la foto, y el lugar redondeado a ~1 km) para un registro ciudadano de la contaminación lumínica.

**Se vale por sí mismo.** Los modelos, el agente y los datos viven en la computadora (Oracle en Docker); no usa APIs de IA ni servidores en la nube. Si ALeRCE o SkyView no responden, sigue funcionando con lo guardado y lo avisa en pantalla.

Proyecto académico del Tecnológico de Estudios Superiores de Huixquilucan para *Inteligencia artificial* y *Visión por computadora y machine learning*.

## Qué incluye

| Parte | Tecnología | Dónde |
|---|---|---|
| Ingesta de datos reales | Python, httpx, ALeRCE | `backend/sothix/services/ingest.py`, `services/rubin.py` |
| Base de datos | **Oracle** en Docker, SQLAlchemy 2, Alembic | `backend/sothix/models/tablas.py`, `backend/alembic/` |
| Visión por computadora | PyTorch (CNN) + Grad-CAM | `backend/sothix/services/ia/vision.py` |
| Machine learning | scikit-learn (bosque aleatorio, Isolation Forest) | `backend/sothix/services/ia/curvas.py` |
| Agente de IA | reglas, Bayes, lógica difusa, búsqueda | `backend/sothix/services/ia/agente/` |
| Servidor y API | **Django** + Django Ninja, admin de Django | `backend/sothix_web/`, `backend/sothix/api.py`, `backend/sothix/routers/` |
| «Mira tu cielo» | Pillow (EXIF), brújula/giroscopio/GPS del celular, astropy sin red, visión propia, filtro «¿es cielo?», lógica difusa | `backend/sothix/services/ia/tu_cielo.py`, `services/ia/es_cielo.py`, `frontend/src/pages/TuCielo.tsx`, `frontend/src/sensores.ts` |
| Autosuficiencia | detección de fuentes caídas, respaldo con recortes locales, réplica de alertas | `backend/sothix/core/fuentes.py`, `services/salud.py`, `services/cielo.py`, `services/vivo.py` |
| Interfaz (cliente) | React, TypeScript, Vite; se instala en el celular. Ocho pantallas: `/` portada, `/tu-cielo`, `/panel` (con el plan de esta noche), `/candidato/:id`, `/preguntale`, `/como-funciona`, `/explorador`, `/vivo` | `frontend/` |
| Vocabulario claro | YAML único para API, interfaz y documento | `backend/sothix/setup/vocabulario.yaml` |
| Sesión y revisión humana | scrypt, cookie httpOnly, límite de intentos | `backend/sothix/core/seguridad.py`, `utils/auth.py` |
| Documentación | Markdown + WeasyPrint | `backend/docgen/`, `docs/` |

## Estructura

```
backend/
  sothix/       api.py + routers/ + schemas/ + utils/   la API (lo único que habla HTTP)
                services/  y  services/ia/              el motor sin Django: ingesta, pipeline, en vivo; visión, curvas, agente, «Mira tu cielo»
                core/  models/  setup/                  configuración y base; tablas (SQLAlchemy); catálogos YAML
  sothix_web/   proyecto Django (settings, urls, asgi, middleware, admin, lab_observacion) y manage.py
  alembic/      migraciones del motor        docgen/  documentación generada
frontend/       interfaz web (React)
modelos/        modelos entrenados (artefactos/, fuera de git) y sus métricas y figuras (resultados/)
tests/          pruebas del backend (las del frontend: frontend/src/__tests__)
docs/           fuentes de la documentación y material generado
infra/          Docker Compose de desarrollo y de producción
scripts/        operación: usuarios Oracle, demostración, apagado y túnel de make celular
Entrega_SothiX/ (se genera) documentación en PDF y paquete de entrega: make docs y make entrega
guia_personal/ (se genera, privada) guía de estudio y guía de comandos: make guia
```

## Puesta en marcha

> **¿Eres del equipo y es tu primera vez?** Sigue la guía paso a paso: [INSTALACION.md](INSTALACION.md) (Linux, Windows con WSL, Mac y trabajo en equipo con git).

Requisitos: Linux, Docker, [uv](https://docs.astral.sh/uv/) con Python 3.13, Node 20+ y el contenedor Oracle `oracle23c` (imagen `container-registry.oracle.com/database/free`).

```
make env          # crea .env con contraseñas aleatorias (nunca se sube a git)
make install      # dependencias de Python y Node
make oracle-up    # crea/enciende Oracle en Docker y espera a que esté listo
make db-init      # crea los usuarios SOTHIX y SOTHIX_LECTOR en Oracle
make migrate      # crea las tablas (Alembic para el motor de IA, Django para la web)
make admin        # tu usuario del admin de Django
make db-lector    # permisos de solo lectura
make ingest       # descarga una muestra real (tarda; respeta los límites de ALeRCE)
make entrenar     # entrena visión y curvas de luz
make candidatos   # el agente prioriza y arma el plan de la noche
make usuario-demo # cuenta para marcar candidatos (contraseña en .env)
make demo         # API en :8000 e interfaz en :5173
make web-celular  # opcional: interfaz por HTTPS en tu red local (con QR) para usar «Mira tu cielo» desde el celular
make celular      # opcional: enlace https temporal (túnel de Cloudflare) con QR; solo sale /api/v1; Ctrl+C lo apaga
```

- Interfaz: http://127.0.0.1:5173 (portada; el panel está en `/panel`) · API: http://127.0.0.1:8000/api/docs · Admin: http://127.0.0.1:8000/api/admin/
- Sin internet: `make precargar-cielo` (una vez, con red) guarda las imágenes del cielo; `SOTHIX_SIN_RED=1` en `.env` simula estar desconectado.
- Respaldo de Oracle: `make respaldo`
- Todo en Docker (Linux): `make docker-app` levanta la API (Django) y la interfaz (nginx) en contenedores contra tu Oracle → http://127.0.0.1:8080. Se apagan con `make docker-app-down`.
- Apagar: `scripts/apagar.sh`
- Pruebas: `make test` · Análisis estático: `make lint`
- Documentación: `make docs` (PDF) · `make entrega` · `make guia`

## Base de datos

Oracle, servicio `FREEPDB1`, esquema `SOTHIX`. Las tablas del motor de IA las crea Alembic; las de la web (`auth_*`, `django_*`, `lab_observacion`) las crea Django. Usuario de solo lectura `SOTHIX_LECTOR` para DBeaver (conexión de tipo Oracle, host `127.0.0.1`, puerto `1521`, *Service name* `FREEPDB1`) o SQL\*Plus. Las contraseñas están en `.env`.

## Configuración

Todas las variables están documentadas en `.env.example`. No hay secretos en el repositorio.

## Despliegue

Hay un `infra/docker-compose.prod.yml` listo, **sin desplegar**. Ver `docs/despliegue.md`.

## Licencia de los datos

Los datos provienen de la API pública de ALeRCE sobre ZTF; se citan sus condiciones en la documentación. No se redistribuyen.
