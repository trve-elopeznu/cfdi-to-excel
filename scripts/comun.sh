#!/bin/bash
# Funciones compartidas por los scripts .command y el Makefile.
# Uso: source scripts/comun.sh  (desde la raíz del repositorio)

export PYTHONUTF8=1
export PYTHONIOENCODING=utf-8
export LC_CTYPE="${LC_CTYPE:-UTF-8}"

# Finder no carga ~/.zprofile: añadimos las rutas de Homebrew a mano.
for _d in /opt/homebrew/bin /usr/local/bin; do
  if [ -d "$_d" ]; then
    case ":$PATH:" in *":$_d:"*) ;; *) PATH="$_d:$PATH" ;; esac
  fi
done
export PATH

VENV_DIR="venv"
VENV_PY="$VENV_DIR/bin/python"

pausar() {
  echo
  read -r -p "Presiona Enter para cerrar..." _
}

titulo() {
  echo
  echo "=================================================="
  echo "  $1"
  echo "=================================================="
}

python_ok() {
  "$1" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' >/dev/null 2>&1
}

# Busca Python 3.9+ priorizando Homebrew y python.org.
# Con "estricto" no acepta el Python de Apple (/usr/bin/python3).
buscar_python() {
  local modo="$1" c
  for c in /opt/homebrew/bin/python3 /usr/local/bin/python3 \
           /Library/Frameworks/Python.framework/Versions/Current/bin/python3 \
           "$(command -v python3 2>/dev/null)"; do
    [ -n "$c" ] && [ -x "$c" ] || continue
    [ "$c" = "/usr/bin/python3" ] && continue
    if python_ok "$c"; then echo "$c"; return 0; fi
  done
  if [ "$modo" != "estricto" ] && xcode-select -p >/dev/null 2>&1 \
     && [ -x /usr/bin/python3 ] && python_ok /usr/bin/python3; then
    echo /usr/bin/python3
    return 0
  fi
  return 1
}

_hash() { cat "$@" 2>/dev/null | shasum -a 256 | awk '{print $1}'; }

# Crea venv/ si no existe (o si se rompió tras actualizar Python) e instala
# dependencias solo cuando cambian los archivos de requisitos indicados.
preparar_entorno() {
  local requisitos=("${@:-requirements.txt}") py actual guardado marca
  if [ ! -x "$VENV_PY" ] || ! python_ok "$VENV_PY"; then
    if ! py="$(buscar_python)"; then
      echo "❌ No se encontró Python 3.9 o superior."
      echo "   Ejecuta primero instalar.command (instala Python con Homebrew)."
      return 1
    fi
    echo "Creando entorno virtual con $py ..."
    rm -rf "$VENV_DIR"
    "$py" -m venv "$VENV_DIR" || { echo "❌ No se pudo crear el entorno virtual."; return 1; }
  fi
  marca="$VENV_DIR/.requisitos-$(echo "${requisitos[*]}" | tr ' /' '__').sha256"
  actual="$(_hash "${requisitos[@]}")"
  guardado="$(cat "$marca" 2>/dev/null)"
  if [ "$actual" != "$guardado" ]; then
    echo "Instalando dependencias (${requisitos[*]})..."
    "$VENV_PY" -m pip install --disable-pip-version-check -q --upgrade pip >/dev/null 2>&1
    local args=()
    for r in "${requisitos[@]}"; do args+=(-r "$r"); done
    if ! "$VENV_PY" -m pip install --disable-pip-version-check -q "${args[@]}"; then
      echo "❌ No se pudieron instalar las dependencias. ¿Hay conexión a internet?"
      return 1
    fi
    echo "$actual" > "$marca"
  fi
  return 0
}

ejecutar_python() {
  PYTHONPATH="src" "$VENV_PY" -m cfdi_excel "$@"
}
