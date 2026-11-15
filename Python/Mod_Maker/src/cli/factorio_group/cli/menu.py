"""Menú interactivo específico de Factorio.

Contiene los manejadores de menú que usan métodos y conceptos
específicos de Factorio: create_info_json, save_info_json, data.lua,
ModUpdater, credenciales de Factorio, campo factorio_version.
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import questionary

from src.cli.helpers import print_error, print_info, print_ok, print_warning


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


def _handle_create_factorio(plugin) -> int:
    """Crear un mod nuevo de Factorio en el menú interactivo."""
    try:
        import questionary
    except ImportError:
        print_error("questionary no está instalado. Usa comandos directos.")
        return 1

    name = questionary.text("Nombre del mod:").ask()
    if not name:
        return 0

    MOD_NAME_REGEX = re.compile(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$")
    if not MOD_NAME_REGEX.match(name):
        print_error(
            "El nombre del mod no es válido. "
            "Solo se permiten letras minúsculas, números y guiones. "
            "No puede empezar ni terminar con guion."
        )
        return 0

    version = questionary.text("Versión del mod:", default="1.0.0").ask()
    if not version:
        return 0

    author = questionary.text("Autor del mod:").ask() or ""
    description = questionary.text("Descripción del mod:").ask() or ""
    game_version = questionary.text("Versión de Factorio (ej. 2.0):", default="2.0").ask()
    if not game_version:
        game_version = "2.0"

    output_folder_str = questionary.text(
        "Carpeta de destino (dejar en blanco para directorio actual):"
    ).ask()
    output_folder = Path(output_folder_str) if output_folder_str else Path.cwd()

    mod_folder = output_folder / name
    if mod_folder.exists():
        print_warning(f"La carpeta '{mod_folder}' ya existe.")
        confirm = questionary.confirm(
            f"¿Reemplazar la carpeta existente '{mod_folder.name}'?",
        ).ask()
        if not confirm:
            print_info("Creación cancelada.")
            return 0
        # Preguntar si se desea crear copia de seguridad
        keep_backup = questionary.confirm(
            f"¿Conservar copia de seguridad (.bak) de la carpeta existente '{mod_folder.name}'?",
        ).ask()
        if keep_backup is None:
            keep_backup = False
        try:
            if keep_backup:
                backup_path = Path(str(mod_folder) + ".bak")
                if backup_path.exists():
                    shutil.rmtree(backup_path)
                shutil.copytree(mod_folder, backup_path)
                print_info(f"Copia de seguridad creada: {backup_path}")
            shutil.rmtree(mod_folder)
            print_info(f"Carpeta '{mod_folder.name}' reemplazada.")
        except Exception as exc:
            print_error(f"Error creando copia de seguridad: {exc}")
            return 1

    try:
        metadata = plugin.create_info_json(
            name=name,
            version=version,
            author=author,
            description=description,
            factorio_version=game_version,
        )
    except Exception as exc:
        print_error(str(exc))
        return 0

    mod_folder.mkdir(parents=True, exist_ok=True)
    plugin.save_info_json(mod_folder, metadata)

    # Crear data.lua vacío (específico de Factorio)
    (mod_folder / "data.lua").write_text(
        f"-- {name} - data.lua\n",
        encoding="utf-8",
    )

    print_ok(f"Mod '{name}' creado en: {mod_folder}")
    return 0


def _handle_update_factorio(plugin, plugin_system, game_id: str) -> int:
    """Actualizar un mod desde el portal de Factorio en el menú interactivo."""
    mods_folder = _ensure_mods_folder_factorio(plugin)
    if not mods_folder:
        return 0

    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info("No hay mods instalados para actualizar.")
        return 0

    choices = [questionary.Choice(m.name, value=m.name) for m in installed_mods]
    mod_name = questionary.select(
        "Seleccione el mod a actualizar:",
        choices=choices,
    ).ask()
    if not mod_name:
        return 0

    mod_name = Path(mod_name).name

    mods_folder = plugin.get_mods_folder()
    if not mods_folder:
        print_error("No se pudo determinar la carpeta de mods.")
        return 1

    mod_path = Path(mods_folder) / mod_name
    if not mod_path.exists():
        print_error(f"El mod '{mod_name}' no está instalado en la carpeta de mods.")
        return 1

    # Leer metadatos: Factorio acepta .zip y carpetas descomprimidas
    metadata = None
    if mod_path.is_dir():
        info_path = mod_path / "info.json"
        if info_path.exists():
            try:
                metadata = json.loads(info_path.read_text(encoding="utf-8"))
            except Exception as exc:
                print_error(f"No se pudieron leer los metadatos de '{mod_name}': {exc}")
                return 1
        else:
            print_error(f"La carpeta '{mod_name}' no es un mod de Factorio válido (falta info.json).")
            return 1
    else:
        if not mod_path.name.lower().endswith(".zip"):
            print_error(f"El archivo '{mod_path.name}' no es un archivo .zip válido.")
            return 1
        metadata = plugin.get_metadata(mod_path)
        if not metadata:
            print_error(f"No se pudieron leer los metadatos de '{mod_name}'.")
            return 1

    current_version = metadata.get("version", "0.0.0")
    print_info(f"Versión actual de '{mod_name}': {current_version}")

    # Usar el nombre real del mod desde info.json para consultar el portal
    mod_api_name = metadata.get("name", mod_name)
    # Remover sufijo de versión si el nombre del mod incluye _X.Y.Z al final
    mod_api_name = re.sub(r'_\d+\.\d+\.\d+$', '', mod_api_name)

    from src.core.mod_updater import ModUpdater, ModUpdateError

    updater = ModUpdater()

    # Primero intentamos consultar con credenciales si las hay
    updater_username = updater.username
    updater_token = updater.token

    if updater_username and updater_token:
        # Tenemos credenciales, intentar consulta directa
        try:
            update_info = updater.check_for_update(mod_api_name, current_version)
        except ModUpdateError as exc:
            print_error(f"Error consultando actualizaciones: {exc}")
            return 1
    else:
        # No tenemos credenciales, preguntar al usuario
        print_info(
            "No se han configurado credenciales de Factorio. "
            "La API oficial puede requerir autenticación."
        )
        use_credentials = questionary.confirm(
            "¿Desea configurar credenciales de Factorio (usuario y token)?"
        ).ask()
        if use_credentials:
            updater_username = questionary.text("Usuario de Factorio:").ask()
            if not updater_username:
                print_info("Actualización cancelada.")
                return 0
            updater_token = questionary.text("Token de Factorio:").ask()
            if not updater_token:
                print_info("Actualización cancelada.")
                return 0
            updater.set_credentials(updater_username, updater_token)
            try:
                update_info = updater.check_for_update(mod_api_name, current_version)
            except ModUpdateError as exc:
                print_error(f"Error consultando actualizaciones: {exc}")
                return 1
        else:
            # Usar re146.dev como alternativa sin credenciales
            print_info(
                "Usando re146.dev como alternativa para consultar actualizaciones."
            )
            try:
                update_info = updater.check_for_update(mod_api_name, current_version)
            except ModUpdateError as exc:
                print_error(f"Error consultando actualizaciones: {exc}")
                return 1

    if not update_info:
        print_info(f"No se pudo verificar actualizaciones para '{mod_name}'.")
        return 1

    if not update_info.has_update:
        print_info(f"'{mod_name}' ya está actualizado (v{current_version}).")
        return 0

    print_info(f"Actualización disponible: v{current_version} → v{update_info.latest_version}")
    if update_info.changelog:
        print_info(f"Cambios: {update_info.changelog[:200]}...")

    if update_info.requires_auth and not (updater_username and updater_token):
        print_error(
            f"Este mod requiere autenticación de Factorio. "
            "Configure credenciales o use re146.dev como alternativa."
        )
        use_re146 = questionary.confirm(
            "¿Descargar desde re146.dev como alternativa?"
        ).ask()
        if not use_re146:
            print_info("Actualización cancelada.")
            return 0
        # Forzar descarga desde re146.dev
        update_info.download_url = update_info.download_url_fallback
        update_info.requires_auth = False

    confirm = questionary.confirm(
        f"¿Descargar e instalar la versión {update_info.latest_version}?",
    ).ask()
    if not confirm:
        print_info("Actualización cancelada.")
        return 0

    try:
        keep_backup = questionary.confirm(
            f"¿Conservar copia de seguridad (.bak) de '{mod_name}' antes de actualizar?",
        ).ask()
        if keep_backup is None:
            keep_backup = False
        # Pasar update_info para evitar consultar el portal nuevamente con nombre de archivo
        updater.update_mod(mod_name, current_version, Path(mods_folder), keep_backup=keep_backup, update_info=update_info)
        print_ok(f"Mod '{mod_name}' actualizado a v{update_info.latest_version}.")
    except ModUpdateError as exc:
        print_error(f"Error actualizando mod: {exc}")
        return 1

    return 0


def _handle_info_factorio(plugin) -> int:
    """Mostrar información de un mod de Factorio en el menú interactivo."""
    try:
        import questionary
    except ImportError:
        print_error("questionary no está instalado. Usa comandos directos.")
        return 1

    mod_path_str = questionary.text("Ruta al archivo .zip:").ask()
    if not mod_path_str:
        return 0

    mod_path = Path(mod_path_str)
    if not mod_path.exists():
        print_error(f"El archivo '{mod_path}' no existe.")
        return 0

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
    from src.cli.helpers import print_table
    print_table(["Campo", "Valor"], table_data)
    return 0
