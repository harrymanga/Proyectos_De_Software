"""Parsers de argumentos de línea de comandos para Mod_Maker CLI.

Contiene las funciones para crear los parsers de cada comando
(create, extract, rebuild, install, uninstall, update, list, info,
debug, variables, breakpoints).
"""

from __future__ import annotations

import argparse


def _add_common_output_arg(parser: argparse.ArgumentParser) -> None:
    """Agrega argumentos comunes de salida a un parser."""
    parser.add_argument(
        "--output", "-o", type=str, help="Carpeta de salida para el archivo generado"
    )


def _create_create_parser(subparsers) -> None:
    """Crea el parser para el comando 'create'."""
    p = subparsers.add_parser(
        "create", help="Crear un mod nuevo"
    )
    p.add_argument("--name", required=True, help="Nombre del mod")
    p.add_argument("--version", default="1.0.0", help="Versión del mod")
    p.add_argument("--author", default="", help="Autor del mod")
    p.add_argument("--description", default="", help="Descripción del mod")
    p.add_argument("--factorio-version", default="2.0", help="Versión de Factorio")
    p.add_argument("--output", default=None, help="Carpeta de salida")


def _create_extract_parser(subparsers) -> None:
    """Crea el parser para el comando 'extract'."""
    p = subparsers.add_parser(
        "extract", help="Extraer un mod a una carpeta"
    )
    p.add_argument("mod", help="Archivo .zip del mod a extraer")
    p.add_argument("output", nargs="?", default=None, help="Carpeta de destino")


def _create_rebuild_parser(subparsers) -> None:
    """Crea el parser para el comando 'rebuild'."""
    p = subparsers.add_parser(
        "rebuild", help="Reconstruir un mod desde una carpeta"
    )
    p.add_argument("folder", help="Carpeta del mod a reconstruir")
    p.add_argument("output", nargs="?", default=None, help="Archivo ZIP de salida")


def _create_install_parser(subparsers) -> None:
    """Crea el parser para el comando 'install'."""
    p = subparsers.add_parser(
        "install", help="Instalar un mod en la carpeta de mods del juego"
    )
    p.add_argument("mod", help="Archivo .zip del mod a instalar")


def _create_uninstall_parser(subparsers) -> None:
    """Crea el parser para el comando 'uninstall'."""
    p = subparsers.add_parser(
        "uninstall", help="Desinstalar un mod de la carpeta de mods del juego"
    )
    p.add_argument(
        "name", nargs="?", default=None, help="Nombre del mod a desinstalar"
    )
    p.add_argument(
        "--keep-backup",
        action="store_true",
        help="Conservar copia de seguridad (.bak) antes de eliminar",
    )


def _create_update_parser(subparsers) -> None:
    """Crea el parser para el comando 'update'."""
    p = subparsers.add_parser(
        "update", help="Actualizar un mod desde el portal de Factorio"
    )
    p.add_argument(
        "name", nargs="?", default=None, help="Nombre del mod a actualizar"
    )
    p.add_argument(
        "--keep-backup",
        action="store_true",
        help="Conservar copia de seguridad (.bak) antes de actualizar",
    )


def _create_list_parser(subparsers) -> None:
    """Crea el parser para el comando 'list'."""
    subparsers.add_parser("list", help="Listar mods instalados")


def _create_info_parser(subparsers) -> None:
    """Crea el parser para el comando 'info'."""
    p = subparsers.add_parser(
        "info", help="Mostrar información de un mod"
    )
    p.add_argument("mod", help="Archivo .zip del mod")


# ============================================================================
# Debug subcommands
# ============================================================================

def _create_debug_start_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "start", help="Iniciar una sesión de depuración"
    )
    p.add_argument("mod", help="Archivo .zip o carpeta del mod a depurar")


def _create_debug_pause_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "pause", help="Pausar una sesión de depuración"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")


def _create_debug_resume_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "resume", help="Reanudar una sesión de depuración"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")


def _create_debug_stop_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "stop", help="Detener una sesión de depuración"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")


def _create_debug_list_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "list", help="Listar sesiones de depuración activas"
    )


def _build_debug_parser(subparsers) -> None:
    debug_parser = subparsers.add_parser(
        "debug", help="Depuración de mods"
    )
    debug_subparsers = debug_parser.add_subparsers(dest="debug_command")
    _create_debug_start_parser(debug_subparsers)
    _create_debug_pause_parser(debug_subparsers)
    _create_debug_resume_parser(debug_subparsers)
    _create_debug_stop_parser(debug_subparsers)
    _create_debug_list_parser(debug_subparsers)


# ============================================================================
# Variables subcommands
# ============================================================================

def _create_variables_set_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "set", help="Establecer una variable en una sesión de depuración"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")
    p.add_argument("nombre", help="Nombre de la variable")
    p.add_argument("valor", help="Valor de la variable")


def _create_variables_get_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "get", help="Obtener una variable en una sesión de depuración"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")
    p.add_argument("nombre", help="Nombre de la variable")


def _create_variables_list_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "list", help="Listar variables de una sesión de depuración"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")


def _create_variables_remove_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "remove", help="Eliminar una variable de una sesión de depuración"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")
    p.add_argument("nombre", help="Nombre de la variable")


def _build_variables_parser(subparsers) -> None:
    vars_parser = subparsers.add_parser(
        "variables", help="Gestión de variables de depuración"
    )
    vars_subparsers = vars_parser.add_subparsers(dest="variables_command")
    _create_variables_set_parser(vars_subparsers)
    _create_variables_get_parser(vars_subparsers)
    _create_variables_list_parser(vars_subparsers)
    _create_variables_remove_parser(vars_subparsers)


# ============================================================================
# Breakpoints subcommands
# ============================================================================

def _create_breakpoints_add_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "add", help="Agregar un punto de interrupción"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")
    p.add_argument("file", help="Archivo .lua")
    p.add_argument("line", type=int, help="Número de línea")


def _create_breakpoints_remove_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "remove", help="Eliminar un punto de interrupción"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")
    p.add_argument("line", type=int, help="Número de línea")


def _create_breakpoints_list_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "list", help="Listar puntos de interrupción de una sesión"
    )
    p.add_argument("session_id", help="ID de la sesión de depuración")


def _build_breakpoints_parser(subparsers) -> None:
    bp_parser = subparsers.add_parser(
        "breakpoints", help="Gestión de puntos de interrupción"
    )
    bp_subparsers = bp_parser.add_subparsers(dest="breakpoints_command")
    _create_breakpoints_add_parser(bp_subparsers)
    _create_breakpoints_remove_parser(bp_subparsers)
    _create_breakpoints_list_parser(bp_subparsers)


# ============================================================================
# Main parser
# ============================================================================

def create_parser(juego_id: str) -> argparse.ArgumentParser:
    """Crear el analizador de argumentos de línea de comandos para un juego."""
    parser = argparse.ArgumentParser(
        description=f"Mod_Maker - Herramienta para {juego_id}"
    )
    subparsers = parser.add_subparsers(dest="command", help="Comandos disponibles")

    _create_create_parser(subparsers)
    _create_extract_parser(subparsers)
    _create_rebuild_parser(subparsers)
    _create_install_parser(subparsers)
    _create_uninstall_parser(subparsers)
    _create_update_parser(subparsers)
    _create_list_parser(subparsers)
    _create_info_parser(subparsers)
    _build_debug_parser(subparsers)
    _build_variables_parser(subparsers)
    _build_breakpoints_parser(subparsers)

    return parser
