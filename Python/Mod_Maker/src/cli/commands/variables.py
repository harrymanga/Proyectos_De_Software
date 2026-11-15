"""Comando variables - Gestión de variables de depuración."""

from __future__ import annotations

import argparse

from src.cli.helpers import print_error, print_info, print_ok


def cmd_variables_set(args: argparse.Namespace, plugin) -> int:
    """Establecer una variable en una sesión de depuración."""
    plugin.debug_adapter.set_lua_variable(args.session_id, args.name, args.valor)
    print_ok(f"Variable '{args.name}' = {args.valor} establecida.")
    return 0


def cmd_variables_get(args: argparse.Namespace, plugin) -> int:
    """Obtener el valor de una variable."""
    variables = plugin.get_debug_variables(args.session_id)
    if args.name in variables:
        print_ok(f"{args.name} = {variables[args.name]}")
        return 0
    print_error(f"Variable '{args.name}' no encontrada en la sesión.")
    return 1


def cmd_variables_list(args: argparse.Namespace, plugin) -> int:
    """Listar variables de una sesión."""
    variables = plugin.get_debug_variables(args.session_id)
    if not variables:
        print_info("No hay variables definidas.")
        return 0

    print_info("Variables de depuración:")
    for nombre, valor in sorted(variables.items()):
        print(f"  {nombre} = {valor}")
    return 0


def cmd_variables_remove(args: argparse.Namespace, plugin) -> int:
    """Eliminar una variable de una sesión."""
    plugin.debug_adapter.set_lua_variable(args.session_id, args.name, None)
    print_ok(f"Variable '{args.name}' eliminada.")
    return 0
