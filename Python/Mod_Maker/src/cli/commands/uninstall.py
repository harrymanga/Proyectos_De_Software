"""Comando uninstall - Desinstalar un mod de la carpeta de mods."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.cli.helpers import print_error, print_info, print_ok


def cmd_uninstall(args: argparse.Namespace, plugin_system, game_id: str) -> int:
    """Desinstalar un mod de la carpeta de mods del juego."""
    plugin = plugin_system.get_plugin(game_id)

    if not plugin:
        print_error(f"No se encontró el plugin para el juego '{game_id}'.")
        print_info(f"Juegos disponibles: {', '.join(plugin_system.list_plugins())}")
        return 1

    # Verificar que el plugin soporte desinstalación de mods
    if not hasattr(plugin, "uninstall_mod") or not hasattr(plugin, "list_installed_mods"):
        print_error(f"El juego '{plugin.game_id}' no soporta desinstalación de mods desde la CLI.")
        return 1

    mods_folder = plugin.get_mods_folder()
    if not mods_folder:
        print_error("No se pudo determinar la carpeta de mods.")
        return 1

    # Mostrar mods instalados para que el usuario sepa qué desinstalar
    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info("No hay mods instalados para desinstalar.")
        return 0

    mod_name = args.name
    if not mod_name:
        # Selección interactiva desde lista si no se proporcionó nombre
        try:
            import questionary
            choices = [questionary.Choice(m.name, value=m.name) for m in installed_mods]
            mod_name = questionary.select(
                "Seleccione el mod a desinstalar:",
                choices=choices,
            ).ask()
            if not mod_name:
                print_info("Desinstalación cancelada.")
                return 0
        except ImportError:
            print_error("questionary no está instalado. No se puede seleccionar desde lista.")
            return 1

    # Si el usuario pegó una ruta completa, usar solo el nombre del archivo
    mod_name = Path(mod_name).name

    confirm = input(f"¿Está seguro de que desea desinstalar el mod '{mod_name}'? (s/n): ")
    if confirm.lower() not in ("s", "si", "y", "yes"):
        print_info("Desinstalación cancelada.")
        return 0

    try:
        keep_backup = questionary.confirm(
            f"¿Conservar copia de seguridad (.bak) de '{mod_name}' antes de eliminar?",
        ).ask() if 'questionary' in dir() else True
        if keep_backup is None:
            keep_backup = False
        plugin.uninstall_mod(mod_name, keep_backup=keep_backup)
        remaining = [m.name for m in plugin.list_installed_mods()]
        if mod_name in remaining:
            print_error(f"El mod '{mod_name}' no se pudo eliminar de la carpeta de mods.")
            return 1
        print_ok(f"Mod '{mod_name}' eliminado de la carpeta de mods.")
        return 0
    except Exception as exc:  # pragma: no cover - defensivo
        print_error(f"Error desinstalando mod: {exc}")
        return 1
