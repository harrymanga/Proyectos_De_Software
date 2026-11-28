"""Comando rebuild - Reconstruir un mod desde una carpeta."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.cli.helpers import print_error, print_ok


def cmd_rebuild(args: argparse.Namespace, plugin) -> int:
    """Reconstruir un mod desde una carpeta."""
    folder = Path(args.folder)
    if not folder.is_dir():
        print_error(f"La carpeta '{folder}' no existe.")
        return 1

    output_path = Path(args.output) if args.output else folder.parent / f"{folder.name}.zip"

    try:
        from src.core.mod_packager import build_mod_zip
        build_mod_zip(folder, output_path)
        print_ok(f"Mod reconstruido en: {output_path}")
        return 0
    except Exception as exc:  # pragma: no cover - defensivo
        print_error(f"Error reconstruyendo mod: {exc}")
        return 1
