"""Menú interactivo de Mod_Maker usando questionary."""

from __future__ import annotations

import shutil
from pathlib import Path

import questionary

from src.cli.helpers import print_error, print_info, print_ok, print_warning, run_with_continuation
from src.core.i18n import translate
from src.core.plugin_system import PluginSystem


def _ensure_mods_folder(plugin) -> str | None:
    """Asegura que exista una carpeta de mods configurada.

    Si la detección automática falla, solicita al usuario una ruta manual.
    Devuelve la ruta de la carpeta de mods o None si no se pudo configurar.
    """
    mods_folder = plugin.get_mods_folder()
    if mods_folder:
        return mods_folder

    print_info(translate("cli.menu.no_mods_folder_auto"))
    try:
        custom = questionary.text(
            translate("cli.menu.enter_mods_folder")
        ).ask()
        if not custom:
            return None
        path = Path(custom)
        if not path.exists() or not path.is_dir():
            print_error(translate("cli.menu.folder_not_exists", path=path))
            return None
        if hasattr(plugin, "set_mods_folder"):
            plugin.set_mods_folder(str(path))
            print_info(translate("cli.menu.folder_configured", path=path))
            return str(path)
        print_error(translate("cli.menu.plugin_no_folder_support"))
        return None
    except ImportError:
        print_error(translate("cli.menu.q_not_installed_short"))
        return None


def _interactive_menu(plugin, plugin_system: PluginSystem, game_id: str) -> int:
    """Muestra un menú interactivo para operaciones de mods."""
    while True:
        option = questionary.select(
            translate("cli.menu.what_do"),
            choices=[
                questionary.Choice(translate("cli.menu.create_mod"), value="create"),
                questionary.Choice(translate("cli.menu.extract_mod"), value="extract"),
                questionary.Choice(translate("cli.menu.rebuild_mod"), value="rebuild"),
                questionary.Choice(translate("cli.menu.install_mod"), value="install"),
                questionary.Choice(translate("cli.menu.uninstall_mod"), value="uninstall"),
                questionary.Choice(translate("cli.menu.update_mod"), value="update"),
                questionary.Choice(translate("cli.menu.list_mods"), value="list"),
                questionary.Choice(translate("cli.menu.info_mod"), value="info"),
                questionary.Choice(translate("cli.menu.debug"), value="debug"),
                questionary.Choice(translate("cli.menu.exit"), value="exit"),
            ],
        ).ask()

        if option is None or option == "exit":
            print_info(translate("cli.exiting"))
            return 0

        # Para comandos que necesitan argumentos, usar input simple
        if option == "create":
            result = run_with_continuation(translate("cli.menu.create_mod"), _handle_create, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "extract":
            result = run_with_continuation(translate("cli.menu.extract_mod"), _handle_extract, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "rebuild":
            result = run_with_continuation(translate("cli.menu.rebuild_mod"), _handle_rebuild, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "install":
            result = run_with_continuation(translate("cli.menu.install_mod"), _handle_install, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "uninstall":
            result = run_with_continuation(
                translate("cli.menu.uninstall_mod"), _handle_uninstall, plugin, plugin_system, game_id
            )
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "update":
            result = run_with_continuation(
                translate("cli.menu.update_mod"), _handle_update, plugin, plugin_system, game_id
            )
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "list":
            result = run_with_continuation(translate("cli.menu.list_mods"), _handle_list, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "info":
            result = run_with_continuation(translate("cli.menu.info_mod"), _handle_info, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "debug":
            result = run_with_continuation(
                translate("cli.menu.debug"), _handle_debug, plugin, plugin_system
            )
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

    return 0


def _handle_create(plugin) -> int:
    """Manejar comando crear mod en menú interactivo."""
    # Delegar al menú específico de Factorio si corresponde
    if getattr(plugin, "game_id", None) == "factorio":
        from src.cli.factorio_group.cli.menu import _handle_create_factorio

        return _handle_create_factorio(plugin)

    print_info(translate("cli.menu.mods_not_implemented", game=plugin.game_id))
    return 0



def _handle_extract(plugin) -> int:
    """Manejar comando extraer mod en menú interactivo."""
    mod_path = questionary.text(translate("cli.menu.zip_path")).ask()
    if not mod_path:
        return 0

    mod_path_obj = Path(mod_path)
    if not mod_path_obj.exists():
        print_error(translate("cli.menu.file_not_exists", path=mod_path))
        return 0

    output_folder_raw = questionary.text(
        translate("cli.menu.destination_folder")
    ).ask()
    output_folder_str = output_folder_raw.strip() if output_folder_raw else ""
    output_folder = Path(output_folder_str) if output_folder_str else Path.cwd()
    output_folder = output_folder / mod_path_obj.stem

    # Si la carpeta de destino ya existe, preguntar si se desea reemplazar con backup
    if output_folder.exists():
        print_warning(translate("cli.menu.folder_exists", path=output_folder))
        confirm = questionary.confirm(
            translate("cli.menu.replace_folder", name=output_folder.name),
        ).ask()
        if not confirm:
            print_info(translate("cli.menu.extraction_cancelled"))
            return 0
        # Preguntar si se desea crear copia de seguridad
        keep_backup = questionary.confirm(
            translate("cli.menu.keep_backup_folder", name=output_folder.name),
        ).ask()
        if keep_backup is None:
            keep_backup = False
        try:
            if keep_backup:
                backup_path = Path(str(output_folder) + ".bak")
                if backup_path.exists():
                    shutil.rmtree(backup_path)
                shutil.copytree(output_folder, backup_path)
                print_info(translate("cli.menu.backup_created", path=backup_path))
            shutil.rmtree(output_folder)
            print_info(translate("cli.menu.folder_replaced", name=output_folder.name))
        except Exception as exc:
            print_error(translate("cli.menu.security_error", exc=exc))
            return 1

    output_folder.mkdir(parents=True, exist_ok=True)

    try:
        plugin.extract(mod_path_obj, output_folder)
        print_ok(translate("cli.menu.extracted_to", path=output_folder))
        return 0
    except Exception as exc:
        print_error(translate("cli.menu.extract_error", exc=exc))
        return 1


def _handle_rebuild(plugin) -> int:
    """Manejar comando reconstruir mod en menú interactivo."""
    folder_str = questionary.text(translate("cli.menu.mod_folder_path")).ask()
    if not folder_str:
        return 0

    folder_path = Path(folder_str)
    if not folder_path.is_dir():
        print_error(translate("cli.menu.not_a_dir", path=folder_path))
        return 1

    output_path_raw = questionary.text(
        translate("cli.menu.zip_output")
    ).ask()
    output_path_str = output_path_raw.strip() if output_path_raw else ""

    # Si es un directorio existente, construir ruta del ZIP dentro de ese directorio
    if output_path_str and Path(output_path_str).is_dir():
        output_path = Path(output_path_str) / f"{folder_path.name}.zip"
    else:
        output_path = Path(output_path_str) if output_path_str else folder_path.parent / f"{folder_path.name}.zip"

    # Si el ZIP de salida ya existe, preguntar si se desea reemplazar con backup
    if output_path.exists():
        print_warning(translate("cli.menu.zip_exists", name=output_path.name))
        confirm = questionary.confirm(
            translate("cli.menu.replace_file", name=output_path.name),
        ).ask()
        if not confirm:
            print_info(translate("cli.menu.rebuild_cancelled"))
            return 0
        # Preguntar si se desea crear copia de seguridad
        keep_backup = questionary.confirm(
            translate("cli.menu.keep_backup_folder", name=output_path.name),
        ).ask()
        if keep_backup is None:
            keep_backup = False
        try:
            if keep_backup:
                backup_path = Path(str(output_path) + ".bak")
                if backup_path.exists():
                    backup_path.unlink()
                shutil.copy2(output_path, backup_path)
                print_info(translate("cli.menu.backup_created", path=backup_path))
        except Exception as exc:
            print_error(translate("cli.menu.security_error", exc=exc))
            return 1

    try:
        from src.core.mod_packager import build_mod_zip

        build_mod_zip(folder_path, output_path)
        print_ok(translate("cli.menu.rebuilt_to", path=output_path))
        return 0
    except Exception as exc:
        print_error(translate("cli.menu.rebuild_error", exc=exc))
        return 1


def _handle_install(plugin) -> int:
    """Manejar comando instalar mod en menú interactivo.

    Factorio acepta mods tanto como archivos .zip como carpetas descomprimidas.
    """
    mods_folder = _ensure_mods_folder(plugin)
    if not mods_folder:
        return 0

    mod_path_str = questionary.text(
        translate("cli.menu.zip_or_folder_path")
    ).ask()
    if not mod_path_str:
        return 0

    mod_path = Path(mod_path_str)
    if not mod_path.exists():
        print_error(translate("cli.menu.zip_or_folder_not_exists", path=mod_path))
        return 0

    is_folder = mod_path.is_dir()

    if is_folder:
        # Validar que sea un mod de Factorio válido (tiene info.json)
        if not plugin.validate_folder(mod_path):
            print_error(
                translate("cli.menu.invalid_folder_mod", path=mod_path)
            )
            return 1
        dest_name = mod_path.name
    else:
        # Validar que sea un archivo .zip válido
        if not mod_path.name.lower().endswith(".zip"):
            print_error(translate("cli.menu.invalid_zip", name=mod_path.name))
            return 1
        if not plugin.validate(mod_path):
            print_error(translate("cli.menu.invalid_zip_mod", name=mod_path.name))
            return 1
        dest_name = mod_path.name

    dest = Path(mods_folder) / dest_name
    if dest.exists():
        print_warning(
            translate("cli.menu.mod_already_installed", name=dest_name)
        )
        confirm = questionary.confirm(
            translate("cli.menu.replace_mod", name=dest_name),
        ).ask()
        if not confirm:
            print_info(translate("cli.menu.installation_cancelled"))
            return 0
        # Si el archivo de origen es el mismo que el destino, no se puede copiar
        try:
            if mod_path.resolve() == dest.resolve():
                print_error(
                    translate("cli.menu.same_file", name=dest_name)
                )
                return 0
        except (OSError, RuntimeError):
            pass
        # Preguntar si se desea crear copia de seguridad antes de reemplazar
        keep_backup = questionary.confirm(
            translate("cli.menu.keep_backup_replace", name=dest_name),
        ).ask()
        if keep_backup is None:
            keep_backup = False
        try:
            if keep_backup:
                backup_path = Path(str(dest) + ".bak")
                if backup_path.exists():
                    if backup_path.is_dir():
                        shutil.rmtree(backup_path)
                    else:
                        backup_path.unlink()
                if dest.is_dir():
                    shutil.copytree(dest, backup_path)
                else:
                    shutil.copy2(dest, backup_path)
                print_info(translate("cli.menu.backup_created_for", name=dest_name))
        except Exception as exc:
            print_error(translate("cli.menu.security_error", exc=exc))
            return 1

    try:
        if is_folder:
            # Copiar carpeta directamente (Factorio acepta mods como carpetas)
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(mod_path, dest)
            print_ok(translate("cli.menu.installed", name=dest_name))
        else:
            plugin.install_mod(mod_path)
            print_ok(translate("cli.menu.installed", name=mod_path.name))
        return 0
    except Exception as exc:
        print_error(translate("cli.menu.install_error", exc=exc))
        return 1


def _handle_uninstall(plugin, plugin_system, juego_id: str) -> int:
    """Manejar comando desinstalar mod en menú interactivo."""
    mods_folder = _ensure_mods_folder(plugin)
    if not mods_folder:
        return 0

    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info(translate("cli.menu.no_mods_to_uninstall"))
        return 0

    choices = [questionary.Choice(m.name, value=m.name) for m in installed_mods]
    mod_name = questionary.select(
        translate("cli.menu.select_uninstall"),
        choices=choices,
    ).ask()
    if not mod_name:
        return 0

    mod_name = Path(mod_name).name

    confirm = questionary.confirm(
        translate("cli.menu.confirm_uninstall", name=mod_name),
    ).ask()
    if not confirm:
        print_info(translate("cli.menu.uninstall_cancelled"))
        return 0

    try:
        keep_backup = questionary.confirm(
            translate("cli.menu.keep_backup_uninstall", name=mod_name),
        ).ask()
        if keep_backup is None:
            keep_backup = False
        plugin.uninstall_mod(mod_name, keep_backup=keep_backup)
        remaining = [m.name for m in plugin.list_installed_mods()]
        if mod_name in remaining:
            print_error(
                translate("cli.menu.uninstall_error", name=mod_name)
            )
            return 1
        print_ok(translate("cli.menu.uninstalled", name=mod_name))
        return 0
    except Exception as exc:
        print_error(translate("cli.menu.uninstall_exception", exc=exc))
        return 1


def _handle_update(plugin, plugin_system, game_id: str) -> int:
    """Manejar comando actualizar mod en menú interactivo."""
    # Delegar al menú específico de Factorio si corresponde
    if game_id == "factorio":
        from src.cli.factorio_group.cli.menu import _handle_update_factorio

        return _handle_update_factorio(plugin, plugin_system, game_id)

    mods_folder = _ensure_mods_folder(plugin)
    if not mods_folder:
        return 0

    print_info(translate("cli.menu.mods_not_implemented", game=game_id))
    return 0



def _handle_list(plugin) -> int:
    """Manejar comando listar mods en menú interactivo."""
    mods_folder = _ensure_mods_folder(plugin)
    if not mods_folder:
        return 0

    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info(translate("cli.menu.no_mods_installed"))
        return 0

    print_info(translate("cli.menu.mods_installed"))
    table_data = [[str(i), m.name] for i, m in enumerate(installed_mods, 1)]
    from src.cli.helpers import print_table

    print_table(["#", translate("cli.menu.name")], table_data)
    return 0


def _handle_info(plugin) -> int:
    """Manejar comando información de mod en menú interactivo."""
    # Delegar al menú específico de Factorio si corresponde
    if getattr(plugin, "game_id", None) == "factorio":
        from src.cli.factorio_group.cli.menu import _handle_info_factorio

        return _handle_info_factorio(plugin)

    mod_path_str = questionary.text(translate("cli.menu.zip_path")).ask()

    if not mod_path_str:
        return 0

    mod_path = Path(mod_path_str)
    if not mod_path.exists():
        print_error(translate("cli.menu.file_not_exists", path=mod_path))
        return 0

    metadata = plugin.get_metadata(mod_path)
    if not metadata:
        print_error(translate("cli.menu.metadata_error"))
        return 1

    print_info(translate("cli.menu.info_mod_text", name=mod_path.name))
    print_info(f"  {translate('cli.menu.name')}: {metadata.get('name', 'N/A')}")
    print_info(f"  {translate('cli.menu.version')}: {metadata.get('version', 'N/A')}")
    print_info(f"  {translate('cli.menu.author')}: {metadata.get('author', 'N/A')}")
    deps = metadata.get('dependencies', [])
    print_info(f"  {translate('cli.menu.dependencies')}: {', '.join(deps) if deps else translate('cli.menu.dependencies_none')}")
    return 0


def _handle_debug(plugin, plugin_system) -> int:
    """Manejar comando depuración en menú interactivo."""
    while True:
        option = questionary.select(
            translate("cli.menu.debug_title"),
            choices=[
                questionary.Choice(translate("cli.menu.debug_start"), value="debug_start"),
                questionary.Choice(translate("cli.menu.debug_pause"), value="debug_pause"),
                questionary.Choice(translate("cli.menu.debug_resume"), value="debug_resume"),
                questionary.Choice(translate("cli.menu.debug_stop"), value="debug_stop"),
                questionary.Choice(translate("cli.menu.debug_output"), value="debug_output"),
                questionary.Choice(translate("cli.menu.debug_vars"), value="debug_vars"),
                questionary.Choice(translate("cli.menu.debug_bps"), value="debug_bps"),
                questionary.Choice(translate("cli.menu.debug_back"), value="debug_back"),
            ],
        ).ask()

        if option is None or option == "debug_back":
            return 0

        if option == "debug_start":
            mod_path_str = questionary.text(
                translate("cli.menu.debug_path")
            ).ask()
            if not mod_path_str:
                continue
            mod_path = Path(mod_path_str)
            if not mod_path.exists():
                print_error(translate("cli.menu.file_not_exists", path=mod_path))
                continue

            session_id = f"debug_{mod_path.name}"
            session = plugin.create_debug_session(session_id, mod_path)
            if session is None:
                print_error(translate("cli.menu.debug_session_error"))
                continue

            if plugin.start_debug(session_id):
                print_ok(translate("cli.menu.debug_session_started", id=session_id))
                print_info(translate("cli.menu.debug_mod", name=mod_path.name))
                output = plugin.get_debug_output(session_id)
                if output:
                    print_info(translate("cli.menu.debug_console_output"))
                    for linea in output:
                        print(f"  {linea}")
            else:
                print_error(translate("cli.menu.debug_start_error"))

        elif option == "debug_pause":
            session_id = questionary.text(translate("cli.menu.debug_path")).ask()
            if not session_id:
                continue
            if plugin.pause_debug(session_id):
                print_ok(translate("cli.menu.debug_session_paused", id=session_id))
            else:
                print_error(translate("cli.menu.debug_pause_error", id=session_id))

        elif option == "debug_resume":
            session_id = questionary.text(translate("cli.menu.debug_path")).ask()
            if not session_id:
                continue
            if plugin.resume_debug(session_id):
                print_ok(translate("cli.menu.debug_session_resumed", id=session_id))
            else:
                print_error(translate("cli.menu.debug_resume_error", id=session_id))

        elif option == "debug_stop":
            session_id = questionary.text(translate("cli.menu.debug_path")).ask()
            if not session_id:
                continue
            if plugin.stop_debug(session_id):
                print_ok(translate("cli.menu.debug_session_stopped", id=session_id))
            else:
                print_error(translate("cli.menu.debug_stop_error", id=session_id))

        elif option == "debug_output":
            session_id = questionary.text(translate("cli.menu.debug_path")).ask()
            if not session_id:
                continue
            output = plugin.get_debug_output(session_id)
            if output:
                print_info(translate("cli.menu.debug_console_output"))
                for linea in output:
                    print(f"  {linea}")
            else:
                print_info(translate("cli.menu.debug_no_output"))
            session_id = questionary.text(translate("cli.menu.debug_path")).ask()
            if not session_id:
                continue
            variables = plugin.get_debug_variables(session_id)
            if not variables:
                print_info(translate("cli.menu.debug_no_vars"))
            else:
                print_info(translate("cli.menu.debug_vars_title"))
                for nombre, valor in sorted(variables.items()):
                    print(f"  {nombre} = {valor}")

        elif option == "debug_bps":
            print_info(translate("cli.menu.debug_bps_title"))
            print_info(f"  {translate('cli.menu.debug_bps_hint')}")

    return 0
