"""Comando extract - Extraer un mod a una carpeta."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.cli.helpers import print_error, print_info, print_ok


def cmd_extract(args: argparse.Namespace, plugin) -> int:
    """Extraer un mod a una carpeta."""
    mod_path = Path(args.mod)
    if not mod_path.exists():
        print_error(f"El archivo '{mod_path}' no existe.")
        return 1

    output_folder = Path(args.output) if args.output else Path(input("Carpeta de destino para extraer (dejar vacío para carpeta actual): ").strip() or Path.cwd())
    output_folder = output_folder / mod_path.stem
    output_folder.mkdir(parents=True, exist_ok=True)

    try:
        plugin.extract(mod_path, output_folder)
        print_ok(f"Mod extraído en: {output_folder}")
        return 0
    except Exception as exc:  # pragma: no cover - defensivo
        print_error(f"Error extrayendo mod: {exc}")
        return 1
