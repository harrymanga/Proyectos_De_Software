"""Comando update - Actualizar un mod desde el portal oficial de Factorio.

Este comando es específico de Factorio: consulta https://mods.factorio.com/api
y usa ModUpdater con credenciales de cuenta de Factorio.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import questionary

from src.cli.helpers import print_error, print_info, print_ok
from src.core.factorio_group.mod_updater import ModUpdater


def _ensure_mods_folder_factorio(plugin) -> str | None:
    """Asegura que exista una carpeta de mods configurada para Factorio."""
    mods_folder = plugin.get_mods_folder()
    if mods_folder:
        return mods_folder

    print_info("No se detectó la carpeta de mods automáticamente.")
    try:
        custom = questionary.text(
            "Ingrese la ruta de la carpeta de mods (dejar vacío para cancelar):"
        ).ask()
        if not custom:
            return None
        path = Path(custom)
        if not path.exists() or not path.is_dir():
            print_error(f"La carpeta '{path}' no existe o no es un directorio.")
            return None
        if hasattr(plugin, "set_mods_folder"):
            plugin.set_mods_folder(str(path))
            print_info(f"Carpeta de mods configurada: {path}")
            return str(path)
        print_error("El plugin no soporta configurar carpeta de mods manualmente.")
        return None
    except ImportError:
        print_error("questionary no está instalado.")
        return None


def cmd_update(args: argparse.Namespace, plugin_system, game_id: str) -> int:
    """Actualizar un mod desde el portal oficial de Factorio."""
    plugin = plugin_system.get_plugin(game_id)

    if not plugin:
        print_error(f"No se encontró el plugin para el juego '{game_id}'.")
        print_info(f"Juegos disponibles: {', '.join(plugin_system.list_plugins())}")
        return 1

    # Verificar que el plugin soporte obtener metadatos de mods instalados
    if not hasattr(plugin, "get_metadata") or not hasattr(plugin, "list_installed_mods"):
        print_error(f"El juego '{plugin.game_id}' no soporta actualización de mods desde la CLI.")
        return 1

    mods_folder = _ensure_mods_folder_factorio(plugin)
    if not mods_folder:
        return 0

    # Mostrar mods instalados para que el usuario sepa qué actualizar
    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info("No hay mods instalados para actualizar.")
        return 0

    mod_name = args.name
    if not mod_name:
        choices = [questionary.Choice(m.name, value=m.name) for m in installed_mods]
        mod_name = questionary.select(
            "Seleccione el mod a actualizar:",
            choices=choices,
        ).ask()
        if not mod_name:
            print_info("Actualización cancelada.")
            return 0

    # Si el usuario pegó una ruta completa, usar solo el nombre del archivo
    mod_name = Path(mod_name).name

    mods_folder = Path(plugin.get_mods_folder())
    mod_path = mods_folder / mod_name
    if not mod_path.exists():
        print_error(f"El mod '{mod_name}' no está instalado en la carpeta de mods.")
        return 1

    metadata = plugin.get_metadata(mod_path)
    if not metadata:
        print_error(f"No se pudieron leer los metadatos de '{mod_name}'.")
        return 1

    current_version = metadata.get("version", "0.0.0")
    print_info(f"Versión actual de '{mod_name}': {current_version}")

    # Usar el nombre real del mod desde info.json para consultar el portal de Factorio
    mod_api_name = metadata.get("name", mod_name)
    # Remover sufijo de versión si el nombre del mod incluye _X.Y.Z al final
    mod_api_name = re.sub(r'_\d+\.\d+\.\d+$', '', mod_api_name)

    updater = ModUpdater()
    try:
        update_info = updater.check_for_update(mod_api_name, current_version)
    except Exception as exc:  # pragma: no cover - defensivo
        print_error(f"Error consultando actualizaciones: {exc}")
        return 1

    if not update_info:
        print_info(f"No se pudo verificar actualizaciones para '{mod_name}'.")
        return 1

    # Si el mod requiere autenticación y no hay credenciales, ofrecer re146.dev
    if update_info.requires_auth and not (updater.username and updater.token):
        print_info(
            f"'{mod_name}' requiere autenticación de Factorio para consultar el portal."
        )
        print_info(
            f"Versión actual: v{current_version}. Última conocida: v{update_info.latest_version}."
        )
        print_info(
            "Puedes descargar la actualización desde https://re146.dev/factorio/mods/en"
        )
        return 1

    if not update_info.has_update:
        print_info(f"'{mod_name}' ya está actualizado (v{current_version}).")
        return 0

    print_info(f"Actualización disponible: v{current_version} → v{update_info.latest_version}")
    if update_info.changelog:
        print_info(f"Cambios: {update_info.changelog[:200]}...")

    import questionary as q
    confirm = q.confirm(
        f"¿Descargar e instalar la versión {update_info.latest_version}?",
    ).ask()
    if not confirm:
        print_info("Actualización cancelada.")
        return 0

    try:
        keep_backup = q.confirm(
            f"¿Conservar copia de seguridad (.bak) de '{mod_name}' antes de actualizar?",
        ).ask()
        if keep_backup is None:
            keep_backup = False
        updater.update_mod(mod_name, current_version, Path(mods_folder), keep_backup=keep_backup, update_info=update_info)
        print_ok(f"Mod '{mod_name}' actualizado a v{update_info.latest_version}.")
    except Exception as exc:  # pragma: no cover - defensivo
        print_error(f"Error actualizando mod: {exc}")
        return 1

    return 0
