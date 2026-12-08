#!/bin/bash
# Verifica que una rama esté lista para merge a main:
#   - si cambió código o scripts, VERSION debe ser mayor que la de main
#   - CHANGELOG.md tiene la sección de la versión, sin TODO
#   - los .command y scripts/*.sh tienen permiso de ejecución en Git
# Uso: scripts/verificar_version.sh [rama_base]   (por defecto origin/main)
set -uo pipefail
cd "$(dirname "$0")/.."

base="${1:-origin/main}"
errores=0
falla() { echo "❌ $1"; errores=$((errores + 1)); }

if ! git rev-parse --verify -q "$base" >/dev/null; then
  git fetch -q origin main 2>/dev/null || true
fi
if ! git rev-parse --verify -q "$base" >/dev/null; then
  echo "⚠️  No se encontró $base; se omite la comparación de versión."
  base=""
fi

version="$(tr -d '[:space:]' < VERSION)"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || falla "VERSION no tiene formato X.Y.Z: '$version'"

if [ -n "$base" ]; then
  # Commits de la rama + cambios sin commit + archivos nuevos sin seguimiento
  cambios="$(git diff --name-only "$(git merge-base "$base" HEAD)"; git ls-files --others --exclude-standard)"
  relevantes="$(echo "$cambios" | grep -E '^(src/|scripts/|requirements.*\.txt$|.*\.command$|Makefile$|config\.example\.ini$)' || true)"
  version_base="$(git show "$base:VERSION" 2>/dev/null | tr -d '[:space:]')"
  if [ -n "$relevantes" ]; then
    if [ "$version" = "$version_base" ] || \
       [ "$(printf '%s\n%s\n' "$version_base" "$version" | sort -V | tail -1)" != "$version" ]; then
      falla "Cambió código/scripts pero VERSION ($version) no es mayor que la de $base ($version_base). Usa: make nueva-version V=X.Y.Z"
    fi
  fi
fi

if ! grep -q "^## \[$version\]" CHANGELOG.md; then
  falla "CHANGELOG.md no tiene la sección '## [$version]'."
else
  seccion="$(awk -v v="## [$version]" 'index($0, v)==1 {f=1; next} /^## \[/ {f=0} f' CHANGELOG.md)"
  echo "$seccion" | grep -q "TODO" && falla "La sección [$version] de CHANGELOG.md todavía tiene un TODO."
fi

while read -r modo _ _ archivo; do
  [ "$modo" = "100755" ] || falla "$archivo no es ejecutable en Git. Usa: git update-index --chmod=+x \"$archivo\""
done < <(git ls-files -s -- '*.command' 'scripts/*.sh')
while read -r archivo; do
  [ -n "$archivo" ] && falla "$archivo es nuevo y no está en Git. Usa: git add \"$archivo\" && git update-index --chmod=+x \"$archivo\""
done < <(git ls-files --others --exclude-standard -- '*.command' 'scripts/*.sh')

if [ "$errores" -gt 0 ]; then
  echo "Verificación fallida ($errores problema(s))."
  exit 1
fi
echo "✅ Versión $version lista (CHANGELOG y permisos correctos)."
