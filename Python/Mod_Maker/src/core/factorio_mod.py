"""Modelo de datos de un mod de Factorio.

DEPRECATED: Este módulo ha sido movido a src/core/factorio_group/factorio_mod.py.
Mantén este archivo para compatibilidad hacia atrás.
"""

from __future__ import annotations

from src.core.factorio_group.factorio_mod import (
    FactorioMod,
    ModMetadata,
    PrototypeItem,
    PrototypeTechnology,
    ModValidationError,
)

__all__ = [
    "ModMetadata",
    "FactorioMod",
    "PrototypeItem",
    "PrototypeTechnology",
    "ModValidationError",
]
