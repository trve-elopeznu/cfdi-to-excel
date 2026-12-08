#!/bin/bash
# Doble clic en Finder: procesa las facturas y actualiza el Excel.
cd "$(dirname "$0")" || exit 1
source scripts/comun.sh

titulo "Registro de facturas CFDI → Excel   (versión $(cat VERSION 2>/dev/null))"

if [ ! -f config.ini ]; then
  cp config.example.ini config.ini
  echo
  echo "Es la primera vez que se ejecuta: se creó el archivo config.ini."
  echo "Se abrirá en TextEdit. Cambia estos valores y guarda (Cmd+S):"
  echo "  • carpeta_facturas → carpeta donde guardas los XML y PDF"
  echo "  • archivo_excel    → dónde quieres el Excel"
  echo "  • rfc_propio       → tu RFC"
  echo
  echo "Después vuelve a hacer doble clic en ejecutar.command."
  open -e config.ini
  pausar
  exit 0
fi

if ! preparar_entorno requirements.txt; then
  pausar
  exit 1
fi

ejecutar_python --config config.ini
codigo=$?
if [ $codigo -ne 0 ]; then
  echo
  echo "⚠️  El proceso terminó con un problema (código $codigo)."
  echo "    Lee el mensaje de arriba. El detalle está en la carpeta logs/."
fi
pausar
exit $codigo
