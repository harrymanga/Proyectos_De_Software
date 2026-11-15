"""Comando create - Crear un mod nuevo."""

from __future__ import annotations

import argparse

from src.cli.helpers import print_error, print_info


def cmd_create(args: argparse.Namespace, plugin) -> int:
    """Crear un mod nuevo."""
    if plugin is None:
        print_error("No se encontró el plugin del juego.")
        return 1

    # Delegar al comando específico del juego si existe (ej. Factorio)
    if getattr(plugin, "game_id", None) == "factorio":
        from src.cli.factorio_group.commands.create import cmd_create as factorio_cmd_create
        return factorio_cmd_create(args, plugin)

    # Verificar que el plugin soporte creación de mods
    if not hasattr(plugin, "create_info_json") or not hasattr(plugin, "save_info_json"):
        print_error(f"El juego '{plugin.game_id}' no soporta creación de mods desde la CLI.")
        return 1

    print_info(f"Creación de mods no implementada para el juego '{plugin.game_id}'.")
    return 1
