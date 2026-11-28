"""Punto de entrada principal de la CLI de Mod_Maker."""

from __future__ import annotations

import sys

import questionary
from rich.console import Console

from src.cli.commands import (
    cmd_breakpoints_add,
    cmd_breakpoints_list,
    cmd_breakpoints_remove,
    cmd_create,
    cmd_debug_list,
    cmd_debug_pause,
    cmd_debug_resume,
    cmd_debug_start,
    cmd_debug_stop,
    cmd_extract,
    cmd_info,
    cmd_install,
    cmd_language,
    cmd_list,
    cmd_rebuild,
    cmd_uninstall,
    cmd_update,
    cmd_variables_get,
    cmd_variables_list,
    cmd_variables_remove,
    cmd_variables_set,
)
from src.cli.helpers import print_error, print_header, print_info
from src.cli.menu import _interactive_menu as menu_main
from src.cli.parsers import create_parser
from src.core.config import ConfigManager, clear_pycache
from src.core.i18n import i18n, translate
from src.core.logger import get_logger
from src.core.plugin_system import PluginSystem

logger = get_logger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada principal de la CLI de Mod_Maker."""
    clear_pycache()
    config = ConfigManager()
    language = config.get("app", "language", "es")
    i18n.set_language(language)

    console = Console()

    # Mostrar logo ASCII al iniciar
    try:
        from pyfiglet import Figlet
        figlet = Figlet(font='slant')
        console.print(figlet.renderText("Mod Maker"), style="bold cyan")
        console.print(f"[dim]{translate('cli.logo.subtitle')}[/dim]\n")
    except ImportError:
        console.print(
            f"[bold cyan]Mod Maker[/bold cyan] - {translate('cli.logo.subtitle')}\n"
        )

    # Obtener todos los plugins disponibles
    plugin_system = PluginSystem()
    available_games = plugin_system.list_plugins()

    if not available_games:
        print_error(translate("cli.no_plugins"))
        return 1

    # El primer argumento debe ser el juego (ej. factorio, unity, unreal)
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        print_header(translate("cli.select_game"))
        choices = [questionary.Choice(g, value=g) for g in available_games]
        game_id = questionary.select(
            translate("cli.which_game"),
            choices=choices,
        ).ask()
        if not game_id:
            print_info(translate("cli.exiting"))
            return 0
        argv = [game_id]

    game_id = argv[0]

    # Validar que el juego exista
    if game_id not in available_games:
        print_error(translate("cli.game_not_installed", game=game_id))
        print_info(translate("cli.games_available", games=", ".join(available_games)))
        return 1

    # Obtener el plugin del juego seleccionado
    plugin = plugin_system.get_plugin(game_id)
    if plugin is None:
        print_error(translate("cli.plugin_not_found", game=game_id))
        return 1

    # El resto de argumentos son para el parser del juego
    command_args = argv[1:]

    # Crear parser específico para el juego
    parser = create_parser(game_id)
    args = parser.parse_args(command_args)

    if not hasattr(args, "command") or args.command is None:
        return menu_main(plugin, plugin_system, game_id)

    # Ejecutar el comando
    handler = COMMAND_HANDLERS.get(args.command)
    if handler is None:
        print_error(translate("cli.unknown_command", command=args.command))
        return 1

    # Algunos comandos necesitan plugin_system y juego_id extra
    if args.command in ("uninstall", "update"):
        return handler(args, plugin_system, game_id)

    return handler(args, plugin)


COMMAND_HANDLERS = {
    "create": cmd_create,
    "extract": cmd_extract,
    "rebuild": cmd_rebuild,
    "install": cmd_install,
    "uninstall": cmd_uninstall,
    "update": cmd_update,
    "list": cmd_list,
    "info": cmd_info,
    "debug_start": cmd_debug_start,
    "debug_pause": cmd_debug_pause,
    "debug_resume": cmd_debug_resume,
    "debug_stop": cmd_debug_stop,
    "debug_list": cmd_debug_list,
    "variables_set": cmd_variables_set,
    "variables_get": cmd_variables_get,
    "variables_list": cmd_variables_list,
    "variables_remove": cmd_variables_remove,
    "breakpoints_add": cmd_breakpoints_add,
    "breakpoints_remove": cmd_breakpoints_remove,
    "breakpoints_list": cmd_breakpoints_list,
    "language": cmd_language,
}
