# SothiX · comandos principales
PY = cd backend && PATH=$$HOME/.local/bin:$$PATH uv run --no-sync
.PHONY: help env oracle-up install db-init migrate admin db-lector ingest entrenar rubin sql candidatos usuario-demo api web web-celular celular demo test lint docs entrega guia coherencia regenerar precargar-cielo respaldo docker-app docker-app-down
help: ## Lista de comandos
	@grep -E '^[a-z-]+:.*##' Makefile | sed 's/:.*##/ -/'
env: ## Crea .env con contraseñas aleatorias
	scripts/gen_env.sh
oracle-up: ## Crea/enciende Oracle en Docker y espera a que esté listo (la primera vez baja varios GB)
	scripts/oracle_up.sh
install: ## Instala dependencias (Python y Node)
	cd backend && PATH=$$HOME/.local/bin:$$PATH uv sync --python 3.13 && cd ../frontend && npm ci
db-init: ## Crea los usuarios SOTHIX y SOTHIX_LECTOR en Oracle
	scripts/db_init.sh
migrate: ## Migraciones: Alembic (tablas del motor de IA) y Django (tablas de la web y del admin)
	$(PY) alembic upgrade head
	$(PY) python manage.py migrate
admin: ## Crea tu usuario del admin de Django (http://127.0.0.1:8000/api/admin/)
	$(PY) python manage.py createsuperuser
db-lector: ## Da lectura al usuario SOTHIX_LECTOR
	scripts/db_lector.sh
ingest: ## Descarga una muestra real de ALeRCE/ZTF (repetible)
	$(PY) python -m sothix.cli ingest --falsos 200 --solo-falsos
	$(PY) python -m sothix.cli ingest --solo-curvas --por-clase-lc 45
entrenar: ## Entrena visión y curvas de luz y guarda métricas
	$(PY) python -m sothix.services.ia.vision
	$(PY) python -m sothix.services.ia.curvas
sql: ## Consola SQL*Plus de solo lectura (las consultas guiadas: scripts/sql.sh scripts/sql/navegacion.sql)
	scripts/sql.sh
rubin: ## Alertas públicas de Rubin vía ALeRCE (repetible) y su red de visión reentrenada
	$(PY) python -m sothix.cli rubin
	$(PY) python -m sothix.services.ia.vision_rubin
precargar-cielo: ## Baja una vez la imagen del cielo de cada candidato (para funcionar sin internet)
	$(PY) python -m sothix.cli precargar-cielo
respaldo: ## Respaldo del esquema SOTHIX con Data Pump en ../Respaldos_Oracle
	scripts/respaldo.sh
usuario-demo: ## Crea la cuenta de demostración para marcar candidatos
	$(PY) python -m sothix.cli usuario-demo
candidatos: ## Agente: prioriza candidatos y arma el plan de la noche
	$(PY) python -m sothix.cli candidatos
api: ## API Django en http://127.0.0.1:8000/api/docs (admin: /api/admin/)
	$(PY) uvicorn sothix_web.asgi:application --lifespan off --host 127.0.0.1 --port 8000
web: ## Interfaz en http://127.0.0.1:5173
	cd frontend && npm run dev
web-celular: ## Interfaz por HTTPS en tu red local para el celular (brújula, giroscopio y GPS); abre la dirección «Network»
	cd frontend && npm run dev:celular
celular: ## SothiX en tu celular por un enlace https temporal (túnel de Cloudflare) con QR
	scripts/celular.sh
demo: ## Todo listo para presentar (API en segundo plano + interfaz)
	scripts/demo.sh
test: ## Pruebas de backend y frontend
	$(PY) pytest -q && cd frontend && npm test
lint: ## ruff, mypy y ESLint
	$(PY) ruff check sothix ../tests && cd frontend && npm run lint
docs: ## Regenera diagramas, diccionario y el PDF de la documentación
	$(PY) python -m docgen
entrega: ## Arma Entrega_SothiX/ (PDF, diagramas, base, modelos, código)
	$(PY) python -m docgen --entrega
coherencia: ## Comprueba que base, código, diagramas y documentación coinciden
	cd backend && PYTHONPATH=. .venv/bin/python -m docgen.coherencia
regenerar: ## Pruebas + diagramas + PDF + guía + entrega + coherencia
	scripts/regenerar.sh
guia: ## Guía personal y hoja de comandos en PDF (guia_personal/, fuera de la entrega)
	$(PY) python -m docgen --guia
docker-app: ## API (Django) e interfaz (nginx) en Docker contra tu Oracle: http://127.0.0.1:8080 (solo Linux)
	docker compose -f infra/docker-compose.app.yml up -d --build
docker-app-down: ## Apaga los contenedores de la API y la interfaz (Oracle sigue encendido)
	docker compose -f infra/docker-compose.app.yml stop
