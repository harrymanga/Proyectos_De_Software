"""CLI para MOD MAKER - Herramienta de línea de comandos tipo fmtk.

Punto de entrada principal de la CLI. Utiliza la arquitectura modular
definida en src/cli/.
"""

from __future__ import annotations

import sys

from src.cli.main_cli import main

if __name__ == "__main__":
    sys.exit(main())
