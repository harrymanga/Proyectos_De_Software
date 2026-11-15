"""Comandos de CLI de Mod_Maker."""

from src.cli.commands.create import cmd_create
from src.cli.commands.extract import cmd_extract
from src.cli.commands.rebuild import cmd_rebuild
from src.cli.commands.install import cmd_install
from src.cli.commands.uninstall import cmd_uninstall
from src.cli.commands.update import cmd_update
from src.cli.commands.list import cmd_list
from src.cli.commands.info import cmd_info
from src.cli.commands.debug import (
    cmd_debug_start,
    cmd_debug_pause,
    cmd_debug_resume,
    cmd_debug_stop,
    cmd_debug_list,
)
from src.cli.commands.variables import (
    cmd_variables_set,
    cmd_variables_get,
    cmd_variables_list,
    cmd_variables_remove,
)
from src.cli.commands.breakpoints import (
    cmd_breakpoints_add,
    cmd_breakpoints_remove,
    cmd_breakpoints_list,
)

__all__ = [
    "cmd_create",
    "cmd_extract",
    "cmd_rebuild",
    "cmd_install",
    "cmd_uninstall",
    "cmd_update",
    "cmd_list",
    "cmd_info",
    "cmd_debug_start",
    "cmd_debug_pause",
    "cmd_debug_resume",
    "cmd_debug_stop",
    "cmd_debug_list",
    "cmd_variables_set",
    "cmd_variables_get",
    "cmd_variables_list",
    "cmd_variables_remove",
    "cmd_breakpoints_add",
    "cmd_breakpoints_remove",
    "cmd_breakpoints_list",
]
