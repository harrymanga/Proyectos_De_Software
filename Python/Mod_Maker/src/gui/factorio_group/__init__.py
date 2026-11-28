"""Interfaz gráfica específica de Factorio.

Contiene los diálogos y widgets específicos para Factorio que no pertenecen
al núcleo general de la GUI.
"""
from src.gui.factorio_group.dialogs.factorio_manager_dialog import FactorioManagerDialog
from src.gui.factorio_group.dialogs.factorio_settings_dialog import FactorioSettingsDialog

__all__ = [
    "FactorioManagerDialog",
    "FactorioSettingsDialog",
]
