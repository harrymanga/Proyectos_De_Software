"""Temas QSS claro/oscuro con persistencia en QSettings."""

from __future__ import annotations

from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication

LIGHT_QSS = """
QWidget { background-color: #ffffff; color: #212121; }
QWizard { background-color: #ffffff; }
QLineEdit, QTextEdit, QComboBox, QSpinBox {
    background-color: #f5f5f5;
    color: #212121;
    border: 1px solid #cccccc;
    border-radius: 4px;
    padding: 3px;
}
QPushButton {
    background-color: #e0e0e0;
    color: #212121;
    border: 1px solid #bbbbbb;
    border-radius: 4px;
    padding: 5px 12px;
}
QPushButton:hover { background-color: #d0d0d0; }
QPushButton:disabled { color: #9e9e9e; background-color: #eeeeee; }
QProgressBar { border: 1px solid #cccccc; border-radius: 4px; text-align: center; }
QProgressBar::chunk { background: #4a90e2; border-radius: 3px; }
QGroupBox { border: 1px solid #cccccc; border-radius: 4px; margin-top: 12px; }
QGroupBox::title { subcontrol-origin: margin; left: 8px; color: #212121; }
QLabel { color: #212121; }
QLabel[error="true"] { color: #c0392b; }
QToolTip { background-color: #ffffe0; color: #212121; border: 1px solid #cccccc; }
"""

DARK_QSS = """
QWidget { background-color: #2b2e33; color: #e6e6e6; }
QWizard { background-color: #2b2e33; }
QLineEdit, QTextEdit, QComboBox, QSpinBox {
    background-color: #3a3e44;
    color: #e6e6e6;
    border: 1px solid #555b63;
    border-radius: 4px;
    padding: 3px;
}
QPushButton {
    background-color: #3a3e44;
    color: #e6e6e6;
    border: 1px solid #555b63;
    border-radius: 4px;
    padding: 5px 12px;
}
QPushButton:hover { background-color: #454b53; }
QPushButton:disabled { color: #888888; }
QProgressBar { border: 1px solid #555b63; border-radius: 4px; text-align: center; }
QProgressBar::chunk { background: #7f7f7f; border-radius: 3px; }
QGroupBox { border: 1px solid #555b63; border-radius: 4px; margin-top: 12px; }
QGroupBox::title { subcontrol-origin: margin; left: 8px; color: #e6e6e6; }
QLabel { color: #e6e6e6; }
QLabel[error="true"] { color: #e74c3c; }
QToolTip { background-color: #454b53; color: #ffffff; border: 1px solid #666; }
"""

_THEMES = {"claro": LIGHT_QSS, "oscuro": DARK_QSS, "sistema": ""}
_SETTINGS_KEY = "theme"


def available_themes() -> list[str]:
    return ["sistema", "claro", "oscuro"]


def saved_theme() -> str:
    theme = QSettings("appimage-builder", "appimage-builder").value(_SETTINGS_KEY, "sistema")
    return theme if theme in _THEMES else "sistema"


def apply_theme(app: QApplication | None = None, name: str = "sistema") -> str:
    """Aplica el tema, lo persiste y devuelve el nombre efectivo."""
    if name not in _THEMES:
        name = "sistema"
    target = QApplication.instance() if app is None else app
    if target is not None:
        target.setStyleSheet(_THEMES[name])
    QSettings("appimage-builder", "appimage-builder").setValue(_SETTINGS_KEY, name)
    return name
