#!/usr/bin/env bash
# Lanzador sin fricción para DiskManager (§56 de AI_SOFTWARE_ENGINEERING_SYSTEM.md)
# Crea .venv, instala dependencias Python y paquetes del sistema, luego ejecuta la app.

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

VENV_DIR=".venv"
REQUIREMENTS="requirements.txt"
SYSTEM_PACKAGES="system-packages.txt"

log() {
    printf "[DiskManager] %s\n" "$*"
}

detect_package_manager() {
    if command -v pacman >/dev/null 2>&1; then
        echo "pacman"
    elif command -v apt-get >/dev/null 2>&1; then
        echo "apt"
    elif command -v dnf >/dev/null 2>&1; then
        echo "dnf"
    elif command -v yum >/dev/null 2>&1; then
        echo "yum"
    elif command -v zypper >/dev/null 2>&1; then
        echo "zypper"
    else
        echo "unknown"
    fi
}

install_system_packages() {
    local pm="$1"
    if [[ ! -f "$SYSTEM_PACKAGES" ]]; then
        return 0
    fi

    mapfile -t pkgs < <(grep -v '^\s*#' "$SYSTEM_PACKAGES" | grep -v '^\s*$' || true)
    if [[ ${#pkgs[@]} -eq 0 ]]; then
        return 0
    fi

    log "Instalando paquetes del sistema con $pm: ${pkgs[*]}"

    case "$pm" in
        pacman)
            echo "${pkgs[@]}"
            sudo pacman -Sy --needed --noconfirm "${pkgs[@]}"
            ;;
        apt)
            sudo apt-get update
            sudo apt-get install -y "${pkgs[@]}"
            ;;
        dnf)
            sudo dnf install -y "${pkgs[@]}"
            ;;
        yum)
            sudo yum install -y "${pkgs[@]}"
            ;;
        zypper)
            sudo zypper install -y "${pkgs[@]}"
            ;;
        unknown)
            log "ADVERTENCIA: no se detectó gestor de paquetes soportado."
            log "Instale manualmente los paquetes listados en $SYSTEM_PACKAGES y vuelva a ejecutar."
            return 1
            ;;
    esac
}

main() {
    # Detectar Python
    if ! command -v python3 >/dev/null 2>&1; then
        log "ERROR: python3 no está instalado."
        exit 1
    fi

    # Crear entorno virtual si no existe
    if [[ ! -d "$VENV_DIR" ]]; then
        log "Creando entorno virtual en $VENV_DIR..."
        python3 -m venv "$VENV_DIR"
    fi

    # Activar entorno virtual
    # shellcheck source=/dev/null
    source "$VENV_DIR/bin/activate"

    # Actualizar pip
    log "Actualizando pip..."
    python3 -m pip install --upgrade pip >/dev/null 2>&1 || true

    # Instalar dependencias Python
    if [[ -f "$REQUIREMENTS" ]]; then
        log "Instalando dependencias Python..."
        python3 -m pip install -r "$REQUIREMENTS"
    fi

    # Instalar paquetes del sistema si se proporcionan
    if [[ -f "$SYSTEM_PACKAGES" ]]; then
        pm=$(detect_package_manager)
        if ! install_system_packages "$pm"; then
            log "Continuando aunque faltan paquetes del sistema..."
        fi
    fi

    # Ejecutar la aplicación
    log "Iniciando DiskManager..."
    python3 -m src.main
}

main "$@"