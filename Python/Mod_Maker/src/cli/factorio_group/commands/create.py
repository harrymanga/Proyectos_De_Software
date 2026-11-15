"""Comando create - Crear un mod nuevo de Factorio.

Este comando es específico de Factorio: usa create_info_json/save_info_json
de FactorioPlugin, genera data.lua y valida nombres con el patrón de Factorio.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from src.cli.helpers import print_error, print_info, print_ok

MOD_NAME_REGEX = re.compile(r"^[a-z0-9][a-z0-9-]*[a-z0-9]$|^[a-z0-9]$")


def cmd_create(args: argparse.Namespace, plugin) -> int:
    """Crear un mod nuevo de Factorio."""
    if plugin is None:
        print_error("No se encontró el plugin del juego.")
        return 1

    # Verificar que el plugin soporte creación de mods de Factorio
    if not hasattr(plugin, "create_info_json") or not hasattr(plugin, "save_info_json"):
        print_error(f"El juego '{plugin.game_id}' no soporta creación de mods desde la CLI.")
        return 1
    # Validar nombre del mod antes de cualquier otra cosa
    name = args.name
    if not name:
        name = input("Nombre del mod: ").strip()

    if not name:
        print_error("El nombre del mod no puede estar vacío.")
        return 1

    if not MOD_NAME_REGEX.match(name):
        print_error(
            "El nombre del mod no es válido. "
            "Solo se permiten letras minúsculas, números y guiones. "
            "No puede empezar ni terminar con guion."
        )
        return 1

    # Preguntar por los demás campos si no se proporcionaron como argumentos
    # Preguntar por los demás campos si no se proporcionaron como argumentos
    version = args.version if args.version else input("Versión del mod (ej. 1.0.0): ").strip() or "1.0.0"

    author = args.author if args.author else input("Autor del mod: ").strip()

    description = args.description if args.description else input("Descripción del mod: ").strip() or ""

    game_version = args.factorio_version if args.factorio_version else input("Versión de Factorio (ej. 2.0): ").strip() or "2.0"

    output_folder = Path(args.output) if args.output else Path(input("Carpeta de destino (por defecto actual): ").strip() or Path.cwd())

    mod_folder = output_folder / name

    if mod_folder.exists():
        print_error(f"La carpeta '{mod_folder}' ya existe.")
        return 1

    # Crear metadatos del mod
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
        return 1

    mod_folder.mkdir(parents=True, exist_ok=True)
    plugin.save_info_json(mod_folder, metadata)

    # Crear data.lua vacío (específico de Factorio)
    (mod_folder / "data.lua").write_text(
        f"-- {name} - data.lua\n",
        encoding="utf-8",
    )

    print_ok(f"Mod '{name}' creado en: {mod_folder}")
    return 0
