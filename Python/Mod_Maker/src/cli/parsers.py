"""Parsers de argumentos de línea de comandos para Mod_Maker CLI.

Contiene las funciones para crear los parsers de cada comando
(create, extract, rebuild, install, uninstall, update, list, info,
debug, variables, breakpoints).
"""
from __future__ import annotations

import argparse

from src.core.i18n import translate


def _add_common_output_arg(parser: argparse.ArgumentParser) -> None:
    """Agrega argumentos comunes de salida a un parser."""
    parser.add_argument(
        "--output", "-o", type=str, help=translate("cli.parser.output_help")
    )


def _create_create_parser(subparsers) -> None:
    """Crea el parser para el comando 'create'."""
    p = subparsers.add_parser(
        "create", help=translate("cli.parser.create_help")
    )
    p.add_argument("--name", required=True, help=translate("cli.parser.name_help"))
    p.add_argument(
        "--version", default="1.0.0", help=translate("cli.parser.version_help")
    )
    p.add_argument("--author", default="", help=translate("cli.parser.author_help"))
    p.add_argument(
        "--description", default="", help=translate("cli.parser.description_help")
    )
    p.add_argument(
        "--factorio-version",
        default="2.0",
        help=translate("cli.parser.factorio_version_help"),
    )
    p.add_argument("--output", default=None, help=translate("cli.parser.output_help"))


def _create_extract_parser(subparsers) -> None:
    """Crea el parser para el comando 'extract'."""
    p = subparsers.add_parser(
        "extract", help=translate("cli.parser.extract_help")
    )
    p.add_argument("mod", help=translate("cli.parser.mod_help"))
    p.add_argument("output", nargs="?", default=None, help=translate("cli.parser.output_help"))


def _create_rebuild_parser(subparsers) -> None:
    """Crea el parser para el comando 'rebuild'."""
    p = subparsers.add_parser(
        "rebuild", help=translate("cli.parser.rebuild_help")
    )
    p.add_argument("folder", help=translate("cli.parser.folder_help"))
    p.add_argument("output", nargs="?", default=None, help=translate("cli.parser.zip_output_help"))


def _create_install_parser(subparsers) -> None:
    """Crea el parser para el comando 'install'."""
    p = subparsers.add_parser(
        "install", help=translate("cli.parser.install_help")
    )
    p.add_argument("mod", help=translate("cli.parser.mod_help"))


def _create_uninstall_parser(subparsers) -> None:
    """Crea el parser para el comando 'uninstall'."""
    p = subparsers.add_parser(
        "uninstall", help=translate("cli.parser.uninstall_help")
    )
    p.add_argument(
        "name", nargs="?", default=None, help=translate("cli.parser.uninstall_name_help")
    )
    p.add_argument(
        "--keep-backup",
        action="store_true",
        help=translate("cli.parser.output_help"),
    )


def _create_update_parser(subparsers) -> None:
    """Crea el parser para el comando 'update'."""
    p = subparsers.add_parser(
        "update", help=translate("cli.parser.update_help")
    )
    p.add_argument(
        "name", nargs="?", default=None, help=translate("cli.parser.update_name_help")
    )
    p.add_argument(
        "--keep-backup",
        action="store_true",
        help=translate("cli.parser.output_help"),
    )


def _create_list_parser(subparsers) -> None:
    """Crea el parser para el comando 'list'."""
    subparsers.add_parser("list", help=translate("cli.parser.list_help"))


def _create_info_parser(subparsers) -> None:
    """Crea el parser para el comando 'info'."""
    p = subparsers.add_parser(
        "info", help=translate("cli.parser.info_help")
    )
    p.add_argument("mod", help=translate("cli.parser.mod_info_help"))

def _create_language_parser(subparsers) -> None:
    """Crea el parser para el comando 'language'."""
    p = subparsers.add_parser(
        "language", help=translate("cli.language.help")
    )
    p.add_argument(
        "lang",
        nargs="?",
        default=None,
        help="Código de idioma (ej. es, en)",
    )

# ============================================================================
# Debug subcommands
# ============================================================================

def _create_debug_start_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "start", help=translate("cli.parser.debug_start_help")
    )
    p.add_argument("mod", help=translate("cli.parser.debug_mod_help"))


def _create_debug_pause_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "pause", help=translate("cli.parser.debug_pause_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))


def _create_debug_resume_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "resume", help=translate("cli.parser.debug_resume_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))


def _create_debug_stop_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "stop", help=translate("cli.parser.debug_stop_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))


def _create_debug_list_parser(subparsers) -> None:
    subparsers.add_parser(
        "list", help=translate("cli.parser.debug_list_help")
    )


def _build_debug_parser(subparsers) -> None:
    debug_parser = subparsers.add_parser(
        "debug", help=translate("cli.parser.debug_help")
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
        "set", help=translate("cli.parser.variables_set_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))
    p.add_argument("nombre", help=translate("cli.parser.var_name_help"))
    p.add_argument("valor", help=translate("cli.parser.var_value_help"))


def _create_variables_get_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "get", help=translate("cli.parser.variables_get_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))
    p.add_argument("nombre", help=translate("cli.parser.var_name_help"))


def _create_variables_list_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "list", help=translate("cli.parser.variables_list_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))


def _create_variables_remove_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "remove", help=translate("cli.parser.variables_remove_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))
    p.add_argument("nombre", help=translate("cli.parser.var_name_help"))


def _build_variables_parser(subparsers) -> None:
    vars_parser = subparsers.add_parser(
        "variables", help=translate("cli.parser.variables_help")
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
        "add", help=translate("cli.parser.breakpoints_add_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))
    p.add_argument("file", help=translate("cli.parser.file_help"))
    p.add_argument("line", type=int, help=translate("cli.parser.line_help"))


def _create_breakpoints_remove_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "remove", help=translate("cli.parser.breakpoints_remove_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))
    p.add_argument("line", type=int, help=translate("cli.parser.line_help"))


def _create_breakpoints_list_parser(subparsers) -> None:
    p = subparsers.add_parser(
        "list", help=translate("cli.parser.breakpoints_list_help")
    )
    p.add_argument("session_id", help=translate("cli.parser.session_id_help"))


def _build_breakpoints_parser(subparsers) -> None:
    bp_parser = subparsers.add_parser(
        "breakpoints", help=translate("cli.parser.breakpoints_help")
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
        description=translate("cli.parser.description", game=juego_id)
    )
    subparsers = parser.add_subparsers(
        dest="command", help=translate("cli.parser.commands_help")
    )

    _create_create_parser(subparsers)
    _create_extract_parser(subparsers)
    _create_rebuild_parser(subparsers)
    _create_install_parser(subparsers)
    _create_uninstall_parser(subparsers)
    _create_update_parser(subparsers)
    _create_list_parser(subparsers)
    _create_info_parser(subparsers)
    _create_language_parser(subparsers)
    _build_debug_parser(subparsers)
    _build_breakpoints_parser(subparsers)

    return parser
