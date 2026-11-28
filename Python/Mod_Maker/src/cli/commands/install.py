"""Comando install - Instalar un mod en la carpeta de mods del juego."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

from src.cli.helpers import print_error, print_info, print_ok, print_warning


def cmd_install(args: argparse.Namespace, plugin) -> int:
    """Instalar un mod en la carpeta de mods del juego."""
    mod_path = Path(args.mod)
    if not mod_path.exists():
        print_error(f"El archivo '{mod_path}' no existe.")
        return 1

    if not hasattr(plugin, "install_mod"):
        print_error(f"El juego '{plugin.game_id}' no soporta instalación de mods desde la CLI.")
        return 1

    mods_folder = plugin.get_mods_folder()
    if not mods_folder:
        print_error("No se pudo determinar la carpeta de mods.")
        return 1

    dest = Path(mods_folder) / mod_path.name

    # Si el mod ya existe y es el mismo archivo, preguntar al usuario qué hacer
    if dest.exists():
        try:
            same_file = mod_path.resolve() == dest.resolve()
        except (OSError, RuntimeError):
            same_file = False

        if same_file:
            print_error(f"El mod '{mod_path.name}' ya está instalado en la carpeta de mods.")
            return 1
        else:
            print_warning(f"El mod '{mod_path.name}' ya está instalado.")
            confirm = input("¿Reemplazar el mod existente? (s/n): ").strip().lower()
            if confirm not in ("s", "si", "y", "yes"):
                print_info("Instalación cancelada.")
                return 0
            try:
                shutil.copy2(mod_path, dest)
                print_ok(f"Mod reemplazado: {dest.name}")
                return 0
            except Exception as exc:
                print_error(f"Error reemplazando mod: {exc}")
                return 1

    # Si el archivo no existe en destino, instalar normalmente
    try:
        plugin.install_mod(mod_path)
        print_ok(f"Mod instalado: {mod_path.name}")
        return 0
    except Exception as exc:  # pragma: no cover - defensivo
        print_error(f"Error instalando mod: {exc}")
        return 1
