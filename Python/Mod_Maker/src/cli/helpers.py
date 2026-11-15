"""Helpers comunes para la CLI de Mod_Maker.

Contiene funciones utilitarias para formateo de mensajes,
formato de progreso y utilidades generales.
"""

from __future__ import annotations

from pathlib import Path

from rich.console import Console
from rich.table import Table

console = Console()


# ============================================================================
# Constantes de estilo para mensajes de salida (usando rich para colores)
# ============================================================================

OK = "[green]✓[/green]"
ERROR = "[red]✗[/red]"
WARNING = "[yellow]⚠[/yellow]"
INFO = "[blue]ℹ[/blue]"
ARROW = "[cyan]→[/cyan]"


def _print_ok(msg: str) -> None:
    """Imprime un mensaje de éxito."""
    console.print(f"{OK} {msg}")


def _print_error(msg: str) -> None:
    """Imprime un mensaje de error."""
    console.print(f"{ERROR} {msg}")


def _print_warning(msg: str) -> None:
    """Imprime un mensaje de advertencia."""
    console.print(f"{WARNING} {msg}")


def _print_info(msg: str) -> None:
    """Imprime un mensaje informativo."""
    console.print(f"{INFO} {msg}")


def _print_header(title: str) -> None:
    """Imprime un encabezado con título."""
    console.print(f"\n[bold]{title}[/bold]")
    console.print("=" * len(title))


def _ask_continue_or_return(operation_name: str) -> str | None:
    """Pregunta al usuario si quiere repetir la operación, volver al menú o salir.

    Retorna:
        "repeat"  - repetir la misma operación
        "menu"    - volver al menú principal
        "exit"    - salir de la aplicación
        None      - si questionary no está disponible
    """
    try:
        import questionary

        choice = questionary.select(
            f"\n¿Qué deseas hacer con '{operation_name}'?",
            choices=[
                questionary.Choice("Repetir operación", value="repeat"),
                questionary.Choice("Volver al menú principal", value="menu"),
                questionary.Choice("Salir", value="exit"),
            ],
        ).ask()
        if choice is None:
            return "menu"
        return choice
    except ImportError:
        return choice or "menu"


def run_with_continuation(operation_name: str, fn, *args, **kwargs) -> str:
    """Ejecuta fn y pregunta al usuario si quiere repetir, volver al menú o salir.

    Retorna:
        "repeat" - repetir la misma operación (se ejecuta fn de nuevo)
        "menu"   - volver al menú principal
        "exit"   - salir de la aplicación
    """
    while True:
        fn(*args, **kwargs)
        choice = _ask_continue_or_return(operation_name)
        if choice == "repeat":
            continue
        return choice or "menu"


def print_error(msg: str) -> None:
    """Imprime un mensaje de error en consola."""
    _print_error(msg)


def print_info(msg: str) -> None:
    """Imprime un mensaje informativo en consola."""
    _print_info(msg)


def print_ok(msg: str) -> None:
    """Imprime un mensaje de éxito en consola."""
    _print_ok(msg)


def print_warning(msg: str) -> None:
    """Imprime un mensaje de advertencia en consola."""
    _print_warning(msg)


def print_header(title: str) -> None:
    """Imprime un encabezado con título."""
    _print_header(title)


def print_table(headers: list[str], rows: list[list[str]]) -> None:
    """Imprime una tabla con los encabezados y filas proporcionados."""
    table = Table(show_header=True, box=None)
    for header in headers:
        table.add_column(header, style="bold blue")
    for row in rows:
        table.add_row(*[str(cell) for cell in row])
    console.print(table)
