"""Comando debug - Gestión de depuración de mods."""

from __future__ import annotations

import argparse
from pathlib import Path

from src.cli.helpers import print_error, print_info, print_ok


def cmd_debug_start(args: argparse.Namespace, plugin) -> int:
    """Iniciar una sesión de depuración."""
    if not hasattr(plugin, "is_debug_supported") or not plugin.is_debug_supported():
        print_error("La depuración Lua no está soportada en este sistema.")
        return 1

    mod_path = Path(args.mod)
    if not mod_path.exists():
        print_error(f"El mod '{mod_path}' no existe.")
        return 1

    session_id = f"debug_{mod_path.name}"
    session = plugin.create_debug_session(session_id, mod_path)
    if session is None:
        print_error("No se pudo crear la sesión de depuración.")
        return 1

    if plugin.start_debug(session_id):
        print_ok(f"Sesión iniciada: {session_id}")
        print_info(f"Mod: {mod_path.name}")
        output = plugin.get_debug_output(session_id)
        if output:
            print_info("Salida de consola:")
            for linea in output:
                print(f"  {linea}")
        return 0
    else:
        print_error("No se pudo iniciar la depuración.")
        return 1


def cmd_debug_pause(args: argparse.Namespace, plugin) -> int:
    """Pausar una sesión de depuración."""
    if not hasattr(plugin, "pause_debug"):
        print_error("La depuración no está soportada en este sistema.")
        return 1

    if plugin.pause_debug(args.session_id):
        print_ok(f"Sesión pausada: {args.session_id}")
        return 0
    print_error(f"No se pudo pausar la sesión: {args.session_id}")
    return 1


def cmd_debug_resume(args: argparse.Namespace, plugin) -> int:
    """Reanudar una sesión de depuración."""
    if not hasattr(plugin, "resume_debug"):
        print_error("La depuración no está soportada en este sistema.")
        return 1

    if plugin.resume_debug(args.session_id):
        print_ok(f"Sesión reanudada: {args.session_id}")
        return 0
    print_error(f"No se pudo reanudar la sesión: {args.session_id}")
    return 1


def cmd_debug_stop(args: argparse.Namespace, plugin) -> int:
    """Detener una sesión de depuración."""
    if not hasattr(plugin, "stop_debug"):
        print_error("La depuración no está soportada en este sistema.")
        return 1

    if plugin.stop_debug(args.session_id):
        print_ok(f"Sesión detenida: {args.session_id}")
        return 0
    print_error(f"No se pudo detener la sesión: {args.session_id}")
    return 1


def cmd_debug_list(args: argparse.Namespace, plugin) -> int:
    """Listar sesiones de depuración activas."""
    print_info("Sesiones de depuración:")
    print_info("  Usa 'debug stop <session_id>' para detener una sesión.")
    return 0
