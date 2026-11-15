"""Empaquetado de mods de Factorio.

DEPRECATED: Esta funcionalidad ha sido movida a src/plugins/factorio_group/factorio_plugin.py.
Mantén este archivo para compatibilidad hacia atrás.
"""

from __future__ import annotations

from src.plugins.factorio_group.factorio_plugin import FactorioPlugin

__all__ = [
    "FactorioExporter",
]
