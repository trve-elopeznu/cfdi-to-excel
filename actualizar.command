#!/bin/bash
# Doble clic en Finder: descarga la última versión (git pull) y actualiza dependencias.
cd "$(dirname "$0")" || exit 1
source scripts/comun.sh
export GIT_TERMINAL_PROMPT=0

titulo "Actualizar la herramienta de facturas"

if ! command -v git >/dev/null 2>&1 || ! xcode-select -p >/dev/null 2>&1; then
  echo "❌ Git no está instalado. Ejecuta instalar.command primero."
  pausar; exit 1
fi
if [ ! -d .git ]; then
  echo "❌ Esta carpeta no se descargó con Git, no se puede actualizar automáticamente."
  echo "   Pide a soporte que la vuelva a instalar con 'git clone'."
  pausar; exit 1
fi

git config core.fileMode false
anterior="$(cat VERSION 2>/dev/null || echo desconocida)"
echo "Versión instalada: $anterior"
echo "Buscando actualizaciones..."

if ! salida="$(git fetch --quiet 2>&1)"; then
  echo
  echo "❌ No se pudo conectar con el repositorio."
  echo "   • Revisa tu conexión a internet y vuelve a intentarlo."
  echo "   • Si el mensaje habla de 'Authentication' o 'Permission denied',"
  echo "     tu token o llave SSH expiró: contacta a soporte."
  echo
  echo "Detalle técnico: $salida"
  echo "No se cambió nada."
  pausar; exit 1
fi

if ! git rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1; then
  echo "❌ La rama actual no tiene una rama remota configurada. Contacta a soporte."
  pausar; exit 1
fi

if [ "$(git rev-parse HEAD)" = "$(git rev-parse '@{u}')" ]; then
  echo "✅ Ya tienes la versión más reciente ($anterior)."
  preparar_entorno requirements.txt
  pausar; exit 0
fi

cambios="$(git status --porcelain --untracked-files=no)"
if [ -n "$cambios" ]; then
  echo
  echo "⚠️  Hay archivos del programa modificados en esta Mac:"
  echo "$cambios" | sed 's/^/     /'
  echo
  echo "Para no borrar esos cambios, NO se actualizó nada."
  echo "Tu config.ini, tus facturas y tus Excel NO están en esta lista y no corren riesgo."
  echo
  echo "Qué hacer:"
  echo "  • Si no modificaste esos archivos a propósito, abre Terminal y ejecuta:"
  echo "       cd \"$(pwd)\""
  echo "       git stash"
  echo "    y vuelve a abrir actualizar.command (los cambios quedan guardados en 'git stash list')."
  echo "  • Si no estás seguro, contacta a soporte antes de continuar."
  pausar; exit 1
fi

if ! git merge --ff-only --quiet '@{u}'; then
  echo
  echo "❌ No se pudo aplicar la actualización automáticamente (historial distinto)."
  echo "   No se borró nada. Contacta a soporte."
  pausar; exit 1
fi

nueva="$(cat VERSION 2>/dev/null || echo desconocida)"
echo
echo "✅ Actualizado: $anterior → $nueva"
echo
echo "Novedades:"
awk '/^## /{n++} n==1' CHANGELOG.md 2>/dev/null | head -20 | sed 's/^/   /'
echo
chmod +x ./*.command 2>/dev/null
if preparar_entorno requirements.txt; then
  ejecutar_python --version
fi
pausar
