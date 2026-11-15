"""Punto de entrada principal de la CLI de Mod_Maker."""

from __future__ import annotations
import sys
import questionary
from pathlib import Path

from rich.console import Console

from src.cli.commands import (
    cmd_create,
    cmd_extract,
    cmd_rebuild,
    cmd_install,
    cmd_uninstall,
    cmd_update,
    cmd_list,
    cmd_info,
    cmd_debug_start,
    cmd_debug_pause,
    cmd_debug_resume,
    cmd_debug_stop,
    cmd_debug_list,
    cmd_variables_set,
    cmd_variables_get,
    cmd_variables_list,
    cmd_variables_remove,
    cmd_breakpoints_add,
    cmd_breakpoints_remove,
    cmd_breakpoints_list,
)
from src.cli.helpers import print_error, print_info, print_ok
from src.cli.menu import _interactive_menu as menu_main
from src.cli.parsers import create_parser
from src.core.config import ConfigManager, clear_pycache
from src.core.logger import get_logger
from src.core.plugin_system import PluginSystem

logger = get_logger(__name__)


def main(argv: list[str] | None = None) -> int:
    """Punto de entrada principal de la CLI de Mod_Maker."""
    # Limpiar caché al iniciar
    clear_pycache()

    console = Console()

    # Mostrar logo ASCII al iniciar
    try:
        from pyfiglet import Figlet
        figlet = Figlet(font='slant')
        console.print(figlet.renderText("Mod Maker"), style="bold cyan")
        console.print("[dim]Herramienta para crear, editar y gestionar mods[/dim]\n")
    except ImportError:
        console.print("[bold cyan]Mod Maker[/bold cyan] - Herramienta para crear, editar y gestionar mods\n")

    # Obtener todos los plugins disponibles
    plugin_system = PluginSystem()
    available_games = plugin_system.list_plugins()

    if not available_games:
        print_error("No se encontraron plugins de juegos instalados.")
        return 1

    # El primer argumento debe ser el juego (ej. factorio, unity, unreal)
    if argv is None:
        argv = sys.argv[1:]

    if not argv:
        _print_header("Seleccione un juego:")
        choices = [questionary.Choice(g, value=g) for g in available_games]
        game_id = questionary.select(
            "¿Para qué juego deseas operar?",
            choices=choices,
        ).ask()
        if not game_id:
            print_info("Saliendo...")
            return 0
        argv = [game_id]

    game_id = argv[0]

    # Validar que el juego exista
    if game_id not in available_games:
        print_error(f"El juego '{game_id}' no está instalado.")
        print_info(f"Juegos disponibles: {', '.join(available_games)}")
        return 1

    # Obtener el plugin del juego seleccionado
    plugin = plugin_system.get_plugin(game_id)
    if plugin is None:
        print_error(f"No se encontró el plugin para el juego '{game_id}'.")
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
        print_error(f"Comando desconocido: {args.command}")
        return 1

    # Algunos comandos necesitan plugin_system y juego_id extra
    if args.command in ("uninstall", "update"):
        return handler(args, plugin_system, game_id)

    return handler(args, plugin)


def _print_error(msg: str) -> None:
    """Imprime un mensaje de error."""
    console = Console()
    console.print(f"[red]✗[/red] {msg}")


def _print_info(msg: str) -> None:
    """Imprime un mensaje informativo."""
    console = Console()
    console.print(f"[blue]ℹ[/blue] {msg}")


def _print_ok(msg: str) -> None:
    """Imprime un mensaje de éxito."""
    console = Console()
    console.print(f"[green]✓[/green] {msg}")


def _print_header(title: str) -> None:
    """Imprime un encabezado."""
    console = Console()
    console.print(f"\n[bold]{title}[/bold]")
    console.print("=" * len(title))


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
}
