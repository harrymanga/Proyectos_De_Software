"""Menú interactivo de Mod_Maker usando questionary."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

import questionary

from src.cli.commands import (
    cmd_create,
    cmd_extract,
    cmd_rebuild,
    cmd_install,
    cmd_uninstall,
    cmd_update,
    cmd_list,
    cmd_info,
    cmd_debug_start,
    cmd_debug_pause,
    cmd_debug_resume,
    cmd_debug_stop,
    cmd_debug_list,
    cmd_variables_set,
    cmd_variables_get,
    cmd_variables_list,
    cmd_variables_remove,
    cmd_breakpoints_add,
    cmd_breakpoints_remove,
    cmd_breakpoints_list,
)
from src.cli.helpers import print_error, print_info, print_ok, print_warning, run_with_continuation


def _ensure_mods_folder(plugin) -> str | None:
    """Asegura que exista una carpeta de mods configurada.

    Si la detección automática falla, solicita al usuario una ruta manual.
    Devuelve la ruta de la carpeta de mods o None si no se pudo configurar.
    """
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


def _interactive_menu(plugin, plugin_system: PluginSystem, game_id: str) -> int:
    """Muestra un menú interactivo para operaciones de mods."""
    try:
        import questionary
    except ImportError:
        print_error("questionary no está instalado. Usa comandos directos.")
        return 1

    while True:
        option = questionary.select(
            "¿Qué deseas hacer?",
            choices=[
                questionary.Choice("Crear mod", value="create"),
                questionary.Choice("Extraer mod", value="extract"),
                questionary.Choice("Reconstruir mod", value="rebuild"),
                questionary.Choice("Instalar mod", value="install"),
                questionary.Choice("Desinstalar mod", value="uninstall"),
                questionary.Choice("Actualizar mod", value="update"),
                questionary.Choice("Listar mods", value="list"),
                questionary.Choice("Info de mod", value="info"),
                questionary.Choice("Depuración (debug)", value="debug"),
                questionary.Choice("Salir", value="exit"),
            ],
        ).ask()

        if option is None or option == "exit":
            print_info("Saliendo...")
            return 0

        # Para comandos que necesitan argumentos, usar input simple
        if option == "create":
            result = run_with_continuation("Crear mod", _handle_create, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "extract":
            result = run_with_continuation("Extraer mod", _handle_extract, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "rebuild":
            result = run_with_continuation("Reconstruir mod", _handle_rebuild, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "install":
            result = run_with_continuation("Instalar mod", _handle_install, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "uninstall":
            result = run_with_continuation(
                "Desinstalar mod", _handle_uninstall, plugin, plugin_system, game_id
            )
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "update":
            result = run_with_continuation(
                "Actualizar mod", _handle_update, plugin, plugin_system, game_id
            )
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "list":
            result = run_with_continuation("Listar mods", _handle_list, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "info":
            result = run_with_continuation("Info de mod", _handle_info, plugin)
            if result == "exit":
                return 0
            if result == "menu":
                continue
            return 0

        if option == "debug":
            result = run_with_continuation(
                "Depuración", _handle_debug, plugin, plugin_system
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

    try:
        import questionary
    except ImportError:
        print_error("questionary no está instalado. Usa comandos directos.")
        return 1

    print_info(f"Creación de mods no implementada para el juego '{plugin.game_id}'.")
    return 0


def _handle_extract(plugin) -> int:
    """Manejar comando extraer mod en menú interactivo."""
    mod_path = questionary.text("Ruta al archivo .zip:").ask()
    if not mod_path:
        return 0

    mod_path_obj = Path(mod_path)
    if not mod_path_obj.exists():
        print_error(f"El archivo '{mod_path}' no existe.")
        return 0

    output_folder_raw = questionary.text(
        "Carpeta de destino para extraer (dejar vacío para carpeta actual):"
    ).ask()
    output_folder_str = output_folder_raw.strip() if output_folder_raw else ""
    output_folder = Path(output_folder_str) if output_folder_str else Path.cwd()
    output_folder = output_folder / mod_path_obj.stem

    # Si la carpeta de destino ya existe, preguntar si se desea reemplazar con backup
    if output_folder.exists():
        print_warning(f"La carpeta '{output_folder}' ya existe.")
        confirm = questionary.confirm(
            f"¿Reemplazar la carpeta existente '{output_folder.name}'?",
        ).ask()
        if not confirm:
            print_info("Extracción cancelada.")
            return 0
        # Preguntar si se desea crear copia de seguridad
        keep_backup = questionary.confirm(
            f"¿Conservar copia de seguridad (.bak) de la carpeta existente '{output_folder.name}'?",
        ).ask()
        if keep_backup is None:
            keep_backup = False
        try:
            if keep_backup:
                backup_path = Path(str(output_folder) + ".bak")
                if backup_path.exists():
                    shutil.rmtree(backup_path)
                shutil.copytree(output_folder, backup_path)
                print_info(f"Copia de seguridad creada: {backup_path}")
            shutil.rmtree(output_folder)
            print_info(f"Carpeta '{output_folder.name}' reemplazada.")
        except Exception as exc:
            print_error(f"Error creando copia de seguridad: {exc}")
            return 1

    output_folder.mkdir(parents=True, exist_ok=True)

    try:
        plugin.extract(mod_path_obj, output_folder)
        print_ok(f"Mod extraído en: {output_folder}")
        return 0
    except Exception as exc:
        print_error(f"Error extrayendo mod: {exc}")
        return 1


def _handle_rebuild(plugin) -> int:
    """Manejar comando reconstruir mod en menú interactivo."""
    folder_str = questionary.text("Ruta a la carpeta del mod:").ask()
    if not folder_str:
        return 0

    folder_path = Path(folder_str)
    if not folder_path.is_dir():
        print_error(f"La carpeta '{folder_path}' no existe.")
        return 1

    output_path_raw = questionary.text(
        "Archivo ZIP de salida (dejar vacío para carpeta actual):"
    ).ask()
    output_path_str = output_path_raw.strip() if output_path_raw else ""

    # Si es un directorio existente, construir ruta del ZIP dentro de ese directorio
    if output_path_str and Path(output_path_str).is_dir():
        output_path = Path(output_path_str) / f"{folder_path.name}.zip"
    else:
        output_path = Path(output_path_str) if output_path_str else folder_path.parent / f"{folder_path.name}.zip"

    # Si el ZIP de salida ya existe, preguntar si se desea reemplazar con backup
    if output_path.exists():
        print_warning(f"El archivo '{output_path.name}' ya existe.")
        confirm = questionary.confirm(
            f"¿Reemplazar el archivo existente '{output_path.name}'?",
        ).ask()
        if not confirm:
            print_info("Reconstrucción cancelada.")
            return 0
        # Preguntar si se desea crear copia de seguridad
        keep_backup = questionary.confirm(
            f"¿Conservar copia de seguridad (.bak) del archivo existente '{output_path.name}'?",
        ).ask()
        if keep_backup is None:
            keep_backup = False
        try:
            if keep_backup:
                backup_path = Path(str(output_path) + ".bak")
                if backup_path.exists():
                    backup_path.unlink()
                shutil.copy2(output_path, backup_path)
                print_info(f"Copia de seguridad creada: {backup_path}")
        except Exception as exc:
            print_error(f"Error creando copia de seguridad: {exc}")
            return 1

    try:
        from src.core.mod_packager import build_mod_zip

        build_mod_zip(folder_path, output_path)
        print_ok(f"Mod reconstruido en: {output_path}")
        return 0
    except Exception as exc:
        print_error(f"Error reconstruyendo mod: {exc}")
        return 1


def _handle_install(plugin) -> int:
    """Manejar comando instalar mod en menú interactivo.

    Factorio acepta mods tanto como archivos .zip como carpetas descomprimidas.
    """
    mods_folder = _ensure_mods_folder(plugin)
    if not mods_folder:
        return 0

    mod_path_str = questionary.text(
        "Ruta al archivo .zip o carpeta del mod:").ask()
    if not mod_path_str:
        return 0

    mod_path = Path(mod_path_str)
    if not mod_path.exists():
        print_error(f"El archivo o carpeta '{mod_path}' no existe.")
        return 0

    is_folder = mod_path.is_dir()

    if is_folder:
        # Validar que sea un mod de Factorio válido (tiene info.json)
        if not plugin.validate_folder(mod_path):
            print_error(
                f"La carpeta '{mod_path}' no es un mod de Factorio válido "
                "(falta info.json válido)."
            )
            return 1
        dest_name = mod_path.name
    else:
        # Validar que sea un archivo .zip válido
        if not mod_path.name.lower().endswith(".zip"):
            print_error(f"El archivo '{mod_path.name}' no es un archivo .zip válido.")
            return 1
        if not plugin.validate(mod_path):
            print_error(f"El archivo '{mod_path.name}' no es un mod de Factorio válido.")
            return 1
        dest_name = mod_path.name

    dest = Path(mods_folder) / dest_name
    if dest.exists():
        print_warning(f"El mod '{dest_name}' ya está instalado en la carpeta de mods.")
        confirm = questionary.confirm(
            f"¿Reemplazar el mod existente '{dest_name}'?",
        ).ask()
        if not confirm:
            print_info("Instalación cancelada.")
            return 0
        # Si el archivo de origen es el mismo que el destino, no se puede copiar
        try:
            if mod_path.resolve() == dest.resolve():
                print_error(
                    f"El mod '{dest_name}' ya está instalado y es el mismo archivo."
                )
                return 0
        except (OSError, RuntimeError):
            pass
        # Preguntar si se desea crear copia de seguridad antes de reemplazar
        keep_backup = questionary.confirm(
            f"¿Conservar copia de seguridad (.bak) de '{dest_name}' antes de reemplazar?",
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
                print_info(f"Copia de seguridad creada para '{dest_name}'")
        except Exception as exc:
            print_error(f"Error creando copia de seguridad: {exc}")
            return 1

    try:
        if is_folder:
            # Copiar carpeta directamente (Factorio acepta mods como carpetas)
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(mod_path, dest)
            print_ok(f"Mod instalado: {dest_name}")
        else:
            plugin.install_mod(mod_path)
            print_ok(f"Mod instalado: {mod_path.name}")
        return 0
    except Exception as exc:
        print_error(f"Error instalando mod: {exc}")
        return 1


def _handle_uninstall(plugin, plugin_system, juego_id: str) -> int:
    """Manejar comando desinstalar mod en menú interactivo."""
    mods_folder = _ensure_mods_folder(plugin)
    if not mods_folder:
        return 0

    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info("No hay mods instalados para desinstalar.")
        return 0

    choices = [questionary.Choice(m.name, value=m.name) for m in installed_mods]
    mod_name = questionary.select(
        "Seleccione el mod a desinstalar:",
        choices=choices,
    ).ask()
    if not mod_name:
        return 0

    mod_name = Path(mod_name).name

    confirm = questionary.confirm(
        f"¿Está seguro de que desea desinstalar el mod '{mod_name}'?",
    ).ask()
    if not confirm:
        print_info("Desinstalación cancelada.")
        return 0

    try:
        keep_backup = questionary.confirm(
            f"¿Conservar copia de seguridad (.bak) de '{mod_name}' antes de eliminar?",
        ).ask()
        if keep_backup is None:
            keep_backup = False
        plugin.uninstall_mod(mod_name, keep_backup=keep_backup)
        remaining = [m.name for m in plugin.list_installed_mods()]
        if mod_name in remaining:
            print_error(
                f"El mod '{mod_name}' no se pudo eliminar de la carpeta de mods."
            )
            return 1
        print_ok(f"Mod '{mod_name}' eliminado de la carpeta de mods.")
        return 0
    except Exception as exc:
        print_error(f"Error desinstalando mod: {exc}")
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

    try:
        import questionary
    except ImportError:
        print_error("questionary no está instalado. Usa comandos directos.")
        return 1

    print_info(f"Actualización de mods no implementada para el juego '{game_id}'.")
    return 0


def _handle_list(plugin) -> int:
    """Manejar comando listar mods en menú interactivo."""
    mods_folder = _ensure_mods_folder(plugin)
    if not mods_folder:
        return 0

    installed_mods = plugin.list_installed_mods()
    if not installed_mods:
        print_info("No hay mods instalados.")
        return 0

    print_info("Mods instalados:")
    table_data = [[str(i), m.name] for i, m in enumerate(installed_mods, 1)]
    from src.cli.helpers import print_table

    print_table(["#", "Nombre"], table_data)
    return 0


def _handle_info(plugin) -> int:
    """Manejar comando información de mod en menú interactivo."""
    # Delegar al menú específico de Factorio si corresponde
    if getattr(plugin, "game_id", None) == "factorio":
        from src.cli.factorio_group.cli.menu import _handle_info_factorio

        return _handle_info_factorio(plugin)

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
    print_info(f"  Nombre: {metadata.get('name', 'N/A')}")
    print_info(f"  Versión: {metadata.get('version', 'N/A')}")
    print_info(f"  Autor: {metadata.get('author', 'N/A')}")
    print_info(f"  Dependencias: {', '.join(metadata.get('dependencies', [])) or 'Ninguna'}")
    return 0


def _handle_debug(plugin, plugin_system) -> int:
    """Manejar comando depuración en menú interactivo."""
    try:
        import questionary
    except ImportError:
        print_error("questionary no está instalado. Usa comandos directos.")
        return 1

    while True:
        option = questionary.select(
            "Depuración de mods - ¿Qué deseas hacer?",
            choices=[
                questionary.Choice("Iniciar sesión de depuración", value="debug_start"),
                questionary.Choice("Pausar sesión", value="debug_pause"),
                questionary.Choice("Reanudar sesión", value="debug_resume"),
                questionary.Choice("Detener sesión", value="debug_stop"),
                questionary.Choice("Ver salida de consola", value="debug_output"),
                questionary.Choice("Variables", value="debug_vars"),
                questionary.Choice("Breakpoints", value="debug_bps"),
                questionary.Choice("← Volver", value="debug_back"),
            ],
        ).ask()

        if option is None or option == "debug_back":
            return 0

        if option == "debug_start":
            mod_path_str = questionary.text(
                "Ruta al archivo .zip o carpeta del mod a depurar:"
            ).ask()
            if not mod_path_str:
                continue
            mod_path = Path(mod_path_str)
            if not mod_path.exists():
                print_error(f"El archivo '{mod_path}' no existe.")
                continue

            session_id = f"debug_{mod_path.name}"
            session = plugin.create_debug_session(session_id, mod_path)
            if session is None:
                print_error("No se pudo crear la sesión de depuración.")
                continue

            if plugin.start_debug(session_id):
                print_ok(f"Sesión iniciada: {session_id}")
                print_info(f"Mod: {mod_path.name}")
                output = plugin.get_debug_output(session_id)
                if output:
                    print_info("Salida de consola:")
                    for linea in output:
                        print(f"  {linea}")
            else:
                print_error("No se pudo iniciar la depuración.")

        elif option == "debug_pause":
            session_id = questionary.text("ID de sesión:").ask()
            if not session_id:
                continue
            if plugin.pause_debug(session_id):
                print_ok(f"Sesión pausada: {session_id}")
            else:
                print_error(f"No se pudo pausar la sesión: {session_id}")

        elif option == "debug_resume":
            session_id = questionary.text("ID de sesión:").ask()
            if not session_id:
                continue
            if plugin.resume_debug(session_id):
                print_ok(f"Sesión reanudada: {session_id}")
            else:
                print_error(f"No se pudo reanudar la sesión: {session_id}")

        elif option == "debug_stop":
            session_id = questionary.text("ID de sesión:").ask()
            if not session_id:
                continue
            if plugin.stop_debug(session_id):
                print_ok(f"Sesión detenida: {session_id}")
            else:
                print_error(f"No se pudo detener la sesión: {session_id}")

        elif option == "debug_output":
            session_id = questionary.text("ID de sesión:").ask()
            if not session_id:
                continue
            output = plugin.get_debug_output(session_id)
            if output:
                print_info("Salida de consola:")
                for linea in output:
                    print(f"  {linea}")
            else:
                print_info("No hay salida de consola disponible.")

        elif option == "debug_vars":
            session_id = questionary.text("ID de sesión:").ask()
            if not session_id:
                continue
            variables = plugin.get_debug_variables(session_id)
            if not variables:
                print_info("No hay variables definidas.")
            else:
                print_info("Variables de depuración:")
                for nombre, valor in sorted(variables.items()):
                    print(f"  {nombre} = {valor}")

        elif option == "debug_bps":
            print_info("Puntos de interrupción de la sesión:")
            print_info("  Usa 'breakpoints add' para agregar uno nuevo.")

    return 0
