"""Núcleo específico de Factorio.

Contiene lógica específica para Factorio que no pertenece al núcleo general.
"""

from src.core.factorio_group.factorio_mod_validator import FactorioValidator, ModValidationError

__all__ = [
    "FactorioValidator",
    "ModValidationError",
]
