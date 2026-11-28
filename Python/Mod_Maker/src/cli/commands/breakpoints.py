"""Comando breakpoints - Gestión de puntos de interrupción."""

from __future__ import annotations

import argparse

from src.cli.helpers import print_error, print_info, print_ok


def cmd_breakpoints_add(args: argparse.Namespace, plugin) -> int:
    """Agregar un punto de interrupción."""
    if not hasattr(plugin, "set_debug_breakpoint"):
        print_error("La depuración no está soportada en este sistema.")
        return 1

    if plugin.set_debug_breakpoint(args.session_id, args.file, args.line):
        print_ok(f"Punto de interrupción agregado en {args.file}:{args.line}")
        return 0
    print_error(f"No se pudo agregar el punto de interrupción en {args.file}:{args.line}")
    return 1


def cmd_breakpoints_remove(args: argparse.Namespace, plugin) -> int:
    """Eliminar un punto de interrupción."""
    if not hasattr(plugin, "remove_debug_breakpoint"):
        print_error("La depuración no está soportada en este sistema.")
        return 1

    if plugin.remove_debug_breakpoint(args.session_id, args.file, args.line):
        print_ok(f"Punto de interrupción eliminado en {args.file}:{args.line}")
        return 0
    print_error(f"No se pudo eliminar el punto de interrupción en {args.file}:{args.line}")
    return 1


def cmd_breakpoints_list(args: argparse.Namespace, plugin) -> int:
    """Listar puntos de interrupción de una sesión."""
    print_info("Puntos de interrupción de la sesión:")
    print_info("  Usa 'breakpoints add' para agregar uno nuevo.")
    return 0
