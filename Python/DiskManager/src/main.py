#!/usr/bin/env python3
"""Punto de entrada de DiskManager."""

from __future__ import annotations

import sys
from pathlib import Path

from PyQt6.QtWidgets import QApplication

# Permitir importar src.* al ejecutar src/main.py directamente
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.gui.main_window import MainWindow
from src.i18n import I18n


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DiskManager")

    lang_dir = Path(__file__).resolve().parent / "lang"
    i18n = I18n(lang_dir, default_lang="es")

    window = MainWindow(i18n)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
