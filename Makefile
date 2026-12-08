SHELL := /bin/bash
.DEFAULT_GOAL := ayuda
PYTHON ?=
CONFIG ?= config.ini
COMUN := source scripts/comun.sh

.PHONY: ayuda instalar venv test ejecutar config version limpiar

ayuda: ## Muestra esta ayuda
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-10s %s\n", $$1, $$2}'

venv: ## Crea venv/ e instala solo dependencias de ejecución
	@$(COMUN) && preparar_entorno requirements.txt

instalar: ## Crea venv/ e instala dependencias de ejecución y de pruebas
	@$(COMUN) && \
	if [ -n "$(PYTHON)" ] && [ ! -x "$$VENV_PY" ]; then "$(PYTHON)" -m venv "$$VENV_DIR"; fi && \
	preparar_entorno requirements-dev.txt requirements.txt

test: instalar ## Ejecuta las pruebas (pytest)
	@venv/bin/python -m pytest

ejecutar: venv ## Procesa las facturas con config.ini
	@$(COMUN) && ejecutar_python --config "$(CONFIG)" --no-abrir

config: ## Crea config.ini a partir del ejemplo (si no existe)
	@[ -f config.ini ] && echo "config.ini ya existe" || (cp config.example.ini config.ini && echo "config.ini creado")

version: ## Muestra la versión
	@cat VERSION

limpiar: ## Borra venv/ y cachés (no toca config.ini, backups ni logs)
	rm -rf venv .pytest_cache
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
