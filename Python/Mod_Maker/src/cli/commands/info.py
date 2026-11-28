"""Comando info - Mostrar información de un mod."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.cli.helpers import print_error, print_info


def cmd_info(args: argparse.Namespace, plugin) -> int:
    """Mostrar información de un mod."""
    mod_path = Path(args.mod)
    if not mod_path.exists():
        print_error(f"El archivo '{mod_path}' no existe.")
        return 1

    # Delegar al comando específico del juego si existe (ej. Factorio)
    if getattr(plugin, "game_id", None) == "factorio":
        from src.cli.factorio_group.commands.info import cmd_info as factorio_cmd_info
        return factorio_cmd_info(args, plugin)

    metadata = plugin.get_metadata(mod_path)
    if not metadata:
        print_error("No se pudieron leer los metadatos del mod.")
        return 1

    print_info(f"Información del mod: {mod_path.name}")
    print_info(f"  Nombre: {metadata.get('name', 'N/A')}")
    print_info(f"  Versión: {metadata.get('version', 'N/A')}")
    print_info(f"  Autor: {metadata.get('author', 'N/A')}")
    print_info(f"  Dependencias: {', '.join(metadata.get('dependencies', [])) or 'Ninguna'}")
    return 0
