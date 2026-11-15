"""Comando info - Mostrar información de un mod de Factorio.

Este comando es específico de Factorio: muestra el campo factorio_version
del info.json del mod.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from src.cli.helpers import print_error, print_info, print_table


def cmd_info(args: argparse.Namespace, plugin) -> int:
    """Mostrar información de un mod de Factorio."""
    mod_path = Path(args.mod)
    if not mod_path.exists():
        print_error(f"El archivo '{mod_path}' no existe.")
        return 1

    metadata = plugin.get_metadata(mod_path)
    if not metadata:
        print_error("No se pudieron leer los metadatos del mod.")
        return 1

    print_info(f"Información del mod: {mod_path.name}")
    table_data = [
        ["Nombre", metadata.get("name", "N/A")],
        ["Versión", metadata.get("version", "N/A")],
        ["Autor", metadata.get("author", "N/A")],
        ["Descripción", metadata.get("description", "N/A")],
        ["Versión juego", metadata.get("factorio_version", metadata.get("version_juego", "N/A"))],
        ["Dependencias", ", ".join(metadata.get("dependencies", [])) if metadata.get("dependencies") else "Ninguna"],
    ]
    print_table(["Campo", "Valor"], table_data)
    return 0
