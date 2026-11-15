"""Validador de mods de Factorio.

DEPRECATED: Este módulo ha sido movido a src/core/factorio_group/factorio_mod_validator.py.
Mantén este archivo para compatibilidad hacia atrás.
"""

from __future__ import annotations

from src.core.factorio_group.factorio_mod_validator import FactorioValidator, ModValidationError

__all__ = [
    "FactorioValidator",
    "ModValidationError",
]
