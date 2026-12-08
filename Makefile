SHELL := /bin/bash
.DEFAULT_GOAL := ayuda
PYTHON ?=
CONFIG ?= config.ini
COMUN := source scripts/comun.sh

.PHONY: ayuda setup instalar venv test ejecutar config version nueva-version verificar limpiar

ayuda: ## Muestra esta ayuda
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

setup: instalar ## Instala y pide carpeta de facturas (origen), carpeta de Excel (destino) y RFC → config.ini
	@chmod +x ./*.command scripts/*.sh 2>/dev/null; [ -d .git ] && git config core.fileMode false; \
	$(COMUN) && PYTHONPATH=src "$$VENV_PY" -m cfdi_excel.setup --config "$(CONFIG)" \
	  $(if $(CARPETA),--carpeta "$(CARPETA)") $(if $(RFC),--rfc "$(RFC)") $(if $(CARPETA_EXCEL),--carpeta-excel "$(CARPETA_EXCEL)") \
	  $(if $(PROCESAR),--procesar "$(PROCESAR)")

venv: ## Crea venv/ e instala solo dependencias de ejecución
	@$(COMUN) && preparar_entorno requirements.txt

instalar: ## Crea venv/ e instala dependencias de ejecución y de pruebas
	@$(COMUN) && \
	if [ -n "$(PYTHON)" ] && [ ! -x "$$VENV_PY" ]; then "$(PYTHON)" -m venv "$$VENV_DIR"; fi && \
	preparar_entorno requirements-dev.txt requirements.txt

test: instalar ## Ejecuta las pruebas (pytest)
	@venv/bin/python -m pytest

ejecutar: venv ## Procesa las facturas (CARPETA=... opcional; por defecto la última usada)
	@$(COMUN) && ejecutar_python --config "$(CONFIG)" --no-abrir $(if $(CARPETA),--carpeta "$(CARPETA)")

config: ## Crea config.ini a partir del ejemplo (si no existe)
	@[ -f config.ini ] && echo "config.ini ya existe" || (cp config.example.ini config.ini && echo "config.ini creado")

version: ## Muestra la versión
	@cat VERSION

nueva-version: ## Sube la versión y crea la sección del CHANGELOG (V=X.Y.Z)
	@scripts/nueva_version.sh "$(V)"

verificar: test ## Pruebas + VERSION/CHANGELOG/permisos listos para PR
	@scripts/verificar_version.sh

limpiar: ## Borra venv/ y cachés (no toca config.ini, backups ni logs)
	rm -rf venv .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
