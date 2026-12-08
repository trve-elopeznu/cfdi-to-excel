#!/bin/bash
# Primera instalación: Command Line Tools (Git, make), Homebrew, Python, venv y pruebas.
cd "$(dirname "$0")" || exit 1
source scripts/comun.sh

titulo "Instalación de la herramienta de facturas"

# 1) Command Line Tools de Xcode (incluyen git y make)
if ! xcode-select -p >/dev/null 2>&1; then
  echo "Se necesitan las 'Herramientas de línea de comandos' de Apple."
  echo "Se abrirá una ventana: pulsa 'Instalar' y acepta la licencia."
  xcode-select --install 2>/dev/null
  echo
  echo "Cuando termine esa instalación, vuelve a abrir instalar.command."
  pausar; exit 1
fi
echo "✅ Herramientas de línea de comandos (git, make)"

# 2) Python 3.9+ (Homebrew o python.org; no el de Apple)
if ! PY="$(buscar_python estricto)"; then
  BREW=""
  for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
    [ -x "$b" ] && BREW="$b" && break
  done
  if [ -z "$BREW" ]; then
    echo
    echo "Falta Homebrew (instalador de programas). Se instalará ahora;"
    echo "te pedirá la contraseña de tu Mac (al escribirla no se ve nada, es normal)."
    read -r -p "¿Continuar? (s/n): " r
    [ "$r" = "s" ] || [ "$r" = "S" ] || { echo "Instalación cancelada."; pausar; exit 1; }
    /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)" || {
      echo "❌ No se pudo instalar Homebrew. Revisa tu conexión a internet."; pausar; exit 1; }
    for b in /opt/homebrew/bin/brew /usr/local/bin/brew; do
      [ -x "$b" ] && BREW="$b" && break
    done
  fi
  if [ "$BREW" = "/opt/homebrew/bin/brew" ] && ! grep -qs 'brew shellenv' "$HOME/.zprofile"; then
    echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> "$HOME/.zprofile"
    echo "✅ Homebrew añadido al PATH (~/.zprofile)"
  fi
  eval "$("$BREW" shellenv)"
  echo "Instalando Python con Homebrew..."
  "$BREW" install python || { echo "❌ No se pudo instalar Python."; pausar; exit 1; }
  PY="$(buscar_python estricto)" || { echo "❌ Python sigue sin encontrarse."; pausar; exit 1; }
fi
echo "✅ Python: $PY ($("$PY" --version 2>&1))"

# 3) Git: marcar los scripts como ejecutables y no reportar cambios de permisos
if [ -d .git ]; then
  git config core.fileMode false
fi
chmod +x ./*.command scripts/*.sh 2>/dev/null

# 4) Entorno virtual + dependencias + pruebas iniciales (vía make)
if ! make instalar PYTHON="$PY"; then
  echo "❌ Falló la instalación de dependencias."; pausar; exit 1
fi
echo
echo "Ejecutando pruebas iniciales..."
if make test; then
  echo "✅ Pruebas superadas"
else
  echo "⚠️  Algunas pruebas fallaron. La herramienta puede funcionar, pero avisa a soporte."
fi

# 5) config.ini
if [ ! -f config.ini ]; then
  cp config.example.ini config.ini
  echo
  echo "Se creó config.ini y se abrirá en TextEdit."
  echo "Edita carpeta_facturas, archivo_excel y rfc_propio; guarda con Cmd+S."
  open -e config.ini
fi

echo
echo "✅ Instalación terminada. Para usarla: doble clic en ejecutar.command"
pausar
