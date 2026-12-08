#!/bin/bash
# Doble clic en Finder: cambia la carpeta de facturas, la carpeta de los Excel o el RFC.
cd "$(dirname "$0")" || exit 1
source scripts/comun.sh

titulo "Configurar la herramienta de facturas   (versión $(cat VERSION 2>/dev/null))"
echo "Presiona Enter en cada pregunta para conservar el valor actual."

if ! preparar_entorno requirements.txt; then
  pausar
  exit 1
fi

PYTHONPATH="src" "$VENV_PY" -m cfdi_excel.setup --config config.ini
codigo=$?
pausar
exit $codigo
