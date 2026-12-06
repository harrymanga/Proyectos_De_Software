#!/bin/bash
# run.sh — Punto de entrada único: crea .venv, instala el proyecto y ejecuta.
# Uso:
#   ./run.sh [--cli|--gui] [args de appimage-builder]
#   --cli  : ejecuta la interfaz de línea de comandos (por defecto)
#   --gui  : ejecuta el wizard GUI (PySide6)
set -euo pipefail
cd "$(dirname "$0")"

# Separar el modo de los argumentos restantes.
MODE="cli"
ARGS=()
while [ $# -gt 0 ]; do
    case "$1" in
        --cli) MODE="cli" ;;
        --gui) MODE="gui" ;;
        *) ARGS+=("$1") ;;
    esac
    shift
done

[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -e .

if [ "$MODE" = "gui" ]; then
    exec .venv/bin/appimage-builder-gui "${ARGS[@]}"
else
    exec .venv/bin/appimage-builder "${ARGS[@]}"
fi
