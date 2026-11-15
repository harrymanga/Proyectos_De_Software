"""Comando list - Listar mods instalados."""

from __future__ import annotations

import argparse

from src.cli.helpers import print_error, print_info, print_table


def cmd_list(args: argparse.Namespace, plugin) -> int:
    """Listar mods instalados."""
    mods_folder = plugin.get_mods_folder()
    if not mods_folder:
        print_error("No se pudo determinar la carpeta de mods.")
        return 1

    mods = plugin.list_installed_mods()
    if not mods:
        print_info("No hay mods instalados.")
        return 0

    headers = ["#", "Nombre"]
    rows = [[str(i), m.name] for i, m in enumerate(mods, 1)]
    print_table(headers, rows)
    return 0
