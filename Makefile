# SothiX · comandos principales (make help los lista)
PY = cd backend && PATH=$$HOME/.local/bin:$$PATH uv run --no-sync
MANAGE = $(PY) python manage.py
.PHONY: help env oracle-up install db-init migrate catalogo fichas guardar-fichas usuario-demo admin db-lector api web web-celular demo \
        test lint entrenar evaluar importar-fotos exportar-fotos guardar-marcas respaldo sql docs guia entrega coherencia regenerar \
        desplegar respaldo-servidor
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
migrate: ## Crea o actualiza las tablas en Oracle (migraciones de Django)
	$(MANAGE) migrate
catalogo: ## Carga a Oracle las 5 044 estrellas, 88 constelaciones y 741 líneas (se puede repetir)
	$(MANAGE) cargar_catalogo
fichas: ## Carga a Oracle las fichas que explican cada cosa del cielo (se puede repetir)
	$(MANAGE) cargar_fichas
guardar-fichas: ## Pasa a backend/sothix/setup/fichas.yaml (que va a git) las fichas que aprobó el equipo en el admin
	$(MANAGE) exportar_fichas
usuario-demo: ## Crea la cuenta de demostración (DEMO_USER y DEMO_PASSWORD de .env)
	$(MANAGE) usuario_demo
admin: ## Crea tu usuario del admin de Django (http://127.0.0.1:8000/api/admin/)
	$(MANAGE) createsuperuser
db-lector: ## Da lectura al usuario SOTHIX_LECTOR sobre las tablas
	scripts/db_lector.sh
api: ## API Django en http://127.0.0.1:8000/api/docs (admin: /api/admin/)
	$(PY) uvicorn sothix_web.asgi:application --lifespan off --host 127.0.0.1 --port 8000
web: ## Interfaz en http://127.0.0.1:5173
	cd frontend && npm run dev
web-celular: ## Interfaz por HTTPS en tu red local para probar el celular (brújula y GPS)
	cd frontend && npm run dev:celular
demo: ## API en segundo plano + interfaz (apagar: scripts/apagar.sh)
	scripts/demo.sh
test: ## Pruebas de backend y frontend
	$(PY) pytest -q && cd ../frontend && npm test
lint: ## ruff y ESLint
	$(PY) ruff check sothix sothix_web docgen ../tests && cd ../frontend && npm run lint
entrenar: ## Entrena y compara los modelos que separan el cielo; activa el mejor
	$(MANAGE) entrenar_segmentacion
evaluar: ## Mide el reconocimiento y las explicaciones (cielos simulados y fotos reales) y guarda las métricas del documento
	$(MANAGE) evaluar && python manage.py evaluar_explicacion
importar-fotos: ## Importa fotos de entrenamiento: make importar-fotos CARPETA=fotos_entrenamiento/wikimedia
	$(MANAGE) importar_fotos $(abspath $(CARPETA))
exportar-fotos: ## Exporta las fotos de entrenamiento y sus marcas: make exportar-fotos CARPETA=../dataset_exportado
	$(MANAGE) exportar_fotos $(abspath $(CARPETA))
guardar-marcas: ## Pasa a fotos_entrenamiento/wikimedia/fotos.json (que va a git) las marcas que corrigió el equipo
	$(MANAGE) exportar_fotos $(abspath fotos_entrenamiento/wikimedia) --solo-marcas
respaldo: ## Respaldo del esquema SOTHIX con Data Pump en ../Respaldos_Oracle
	scripts/respaldo.sh
sql: ## Consola SQL*Plus de solo lectura
	scripts/sql.sh
docs: ## Regenera diagramas, diccionario y el PDF de la documentación
	$(PY) python -m docgen
guia: ## Hojas de apoyo del equipo en PDF (guia_personal/, fuera de la entrega y de git)
	$(PY) python -m docgen --guia
entrega: ## Arma Entrega_SothiX/ (PDF, diagramas, código)
	$(PY) python -m docgen --entrega
coherencia: ## Comprueba que base, código, diagramas y documentación coinciden
	cd backend && PYTHONPATH=. .venv/bin/python -m docgen.coherencia
regenerar: ## Pruebas + diagramas + PDF + guía + entrega + coherencia
	scripts/regenerar.sh
desplegar: ## Sube la última versión al servidor de AWS (más acciones: scripts/desplegar.sh ayuda)
	scripts/desplegar.sh
respaldo-servidor: ## Respaldo de la base del servidor de AWS, copiado a ../Respaldos_Oracle
	scripts/desplegar.sh respaldo
