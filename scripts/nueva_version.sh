#!/bin/bash
# Prepara una versión nueva: actualiza VERSION y agrega la sección en CHANGELOG.md.
# Uso: scripts/nueva_version.sh 1.4.0
set -euo pipefail
cd "$(dirname "$0")/.."

nueva="${1:-}"
if ! [[ "$nueva" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
  echo "Uso: make nueva-version V=X.Y.Z   (ejemplo: make nueva-version V=1.4.0)"
  exit 1
fi
actual="$(tr -d '[:space:]' < VERSION)"
if [ "$(printf '%s\n%s\n' "$actual" "$nueva" | sort -V | tail -1)" != "$nueva" ] || [ "$actual" = "$nueva" ]; then
  echo "❌ La versión nueva ($nueva) debe ser mayor que la actual ($actual)."
  exit 1
fi
if grep -q "^## \[$nueva\]" CHANGELOG.md; then
  echo "❌ CHANGELOG.md ya tiene una sección para $nueva."
  exit 1
fi

echo "$nueva" > VERSION
fecha="$(date +%Y-%m-%d)"
python3 - "$nueva" "$fecha" <<'PY'
import sys
from pathlib import Path
version, fecha = sys.argv[1], sys.argv[2]
p = Path("CHANGELOG.md")
texto = p.read_text(encoding="utf-8")
seccion = f"## [{version}] - {fecha}\n### Añadido\n- TODO: describe el cambio para la persona usuaria.\n\n"
i = texto.find("\n## [")
texto = texto[: i + 1] + seccion + texto[i + 1:] if i >= 0 else texto + "\n" + seccion
p.write_text(texto, encoding="utf-8")
PY
echo "✅ VERSION: $actual → $nueva"
echo "✅ CHANGELOG.md: sección [$nueva] creada. Reemplaza el TODO con la descripción del cambio."
