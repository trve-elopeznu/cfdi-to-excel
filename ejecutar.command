#!/bin/bash
# Doble clic en Finder: procesa las facturas y actualiza el Excel.
cd "$(dirname "$0")" || exit 1
source scripts/comun.sh

titulo "Registro de facturas CFDI → Excel   (versión $(cat VERSION 2>/dev/null))"

if ! preparar_entorno requirements.txt; then
  pausar
  exit 1
fi

if [ ! -f config.ini ]; then
  echo
  echo "Es la primera vez que se usa: vamos a configurarla."
  PYTHONPATH="src" "$VENV_PY" -m cfdi_excel.setup --config config.ini
else
  ejecutar_python --config config.ini --preguntar-carpeta
fi
codigo=$?
if [ $codigo -ne 0 ] && [ $codigo -ne 130 ]; then
  echo
  echo "⚠️  El proceso terminó con un problema (código $codigo)."
  echo "    Lee el mensaje de arriba. El detalle está en la carpeta logs/."
fi
pausar
exit $codigo
