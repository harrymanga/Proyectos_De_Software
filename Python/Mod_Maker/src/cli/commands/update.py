"""Comando update - Actualizar un mod desde el portal de mods del juego."""

from __future__ import annotations

import argparse

from src.cli.helpers import print_error, print_info


def cmd_update(args: argparse.Namespace, plugin_system, game_id: str) -> int:
    """Actualizar un mod desde el portal de mods del juego."""
    plugin = plugin_system.get_plugin(game_id)

    if not plugin:
        print_error(f"No se encontró el plugin para el juego '{game_id}'.")
        print_info(f"Juegos disponibles: {', '.join(plugin_system.list_plugins())}")
        return 1

    # Delegar al comando específico del juego si existe (ej. Factorio)
    if game_id == "factorio":
        from src.cli.factorio_group.commands.update import cmd_update as factorio_cmd_update
        return factorio_cmd_update(args, plugin_system, game_id)

    # Verificar que el plugin soporte actualización de mods
    if not hasattr(plugin, "get_metadata") or not hasattr(plugin, "list_installed_mods"):
        print_error(f"El juego '{plugin.game_id}' no soporta actualización de mods desde la CLI.")
        return 1

    mods_folder = plugin.get_mods_folder()
    if not mods_folder:
        print_error("No se pudo determinar la carpeta de mods.")
        return 1

    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info("No hay mods instalados para actualizar.")
        return 0

    print_info(f"Actualización de mods no implementada para el juego '{game_id}'.")
    return 1
