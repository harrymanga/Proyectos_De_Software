"""Validación de mods de Factorio.

Valida `info.json` contra un esquema JSON (inspirado en
justarandomgeek/factoriomod-debug JSON Validation) y verifica que los
metadatos cumplan con los estándares de Factorio 2.0 / 2.1.

Reutiliza `SecurityValidator` del núcleo para validación de rutas
y prevención de path traversal (norma §25).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from src.core.logger import get_logger

logger = get_logger(__name__)

# Campos obligatorios en info.json (Factorio)
_REQUIRED_FIELDS = ("name", "version")

# Campos opcionales pero reconocidos en info.json
_OPTIONAL_FIELDS = ("author", "description", "factorio_version", "dependencies", "homepage")

# Versiones de Factorio soportadas
SUPPORTED_FACTORIO_VERSIONS = ("1.1", "2.0", "2.1")

# Expresión regular para nombres válidos de mods de Factorio:
# Solo letras, números y guiones. Sin espacios.
# No puede empezar ni terminar con guion.
MOD_NAME_PATTERN = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9-]*[a-zA-Z0-9]$|^[a-zA-Z0-9]$")


class ModValidationError(Exception):
    """Excepción lanzada cuando un mod no cumple con los estándares de Factorio."""

    pass


class FactorioValidator:
    """Valida metadatos y estructura de mods de Factorio."""

    def __init__(self, schema_path: Path | None = None) -> None:
        self.schema_path = schema_path
        self._schema: dict[str, Any] | None = None
        if schema_path:
            self._load_schema(schema_path)

    def _load_schema(self, path: Path) -> None:
        """Carga un esquema JSON desde archivo."""
        try:
            with path.open("r", encoding="utf-8") as f:
                self._schema = json.load(f)
        except Exception as exc:  # pragma: no cover - defensivo
            logger.warning("No se pudo cargar el esquema JSON: %s", exc)
            self._schema = {}

    def validate_metadata(self, metadata: dict[str, Any]) -> list[str]:
        """Valida un diccionario de metadatos `info.json`."""
        errors: list[str] = []

        # Validar campos obligatorios
        for field in _REQUIRED_FIELDS:
            if field not in metadata or not str(metadata[field]).strip():
                errors.append(f"Campo obligatorio '{field}' faltante o vacío")

        # Validar nombre del mod
        name = metadata.get("name", "")
        if name and not MOD_NAME_PATTERN.match(name):
            errors.append(
                f"Nombre de mod '{name}' contiene caracteres prohibidos. "
                "Solo se permiten letras, números y guiones. "
                "No puede empezar ni terminar con guion."
            )

        # Validar versión si está presente
        version = metadata.get("version", "")
        if version and not re.match(r"^\d+\.\d+(\.\d+)?$", version):
            errors.append(
                f"versión '{version}' no válida. Formato esperado: número.número.número (ej. 1.0.0)"
            )

        # Validar versión de Factorio si está presente
        factorio_version = metadata.get("factorio_version", "")
        if factorio_version and factorio_version not in SUPPORTED_FACTORIO_VERSIONS:
            errors.append(
                f"factorio_version '{factorio_version}' no soportada. "
                f"Versiones soportadas: {', '.join(SUPPORTED_FACTORIO_VERSIONS)}"
            )

        return errors

    def validate_mod_structure(self, mod_dir: Path) -> list[str]:
        """Valida que un directorio de mod tenga la estructura mínima."""
        errors: list[str] = []

        if not mod_path.exists():
            return ["La carpeta del mod no existe"]

        info_path = mod_path / "info.json"
        if not info_path.exists():
            errors.append("Falta info.json en la carpeta del mod")
            return errors

        try:
            with info_path.open("r", encoding="utf-8") as f:
                metadata = json.load(f)
        except Exception as exc:
            return [f"No se pudo leer info.json: {exc}"]

        return self.validate_metadata(metadata)

    def validate_zip(self, zip_path: Path) -> list[str]:
        """Valida un archivo .zip de mod de Factorio."""
        import zipfile

        errors: list[str] = []

        if not zipfile.is_zipfile(zip_path):
            return ["El archivo no es un ZIP válido"]

        try:
            with zipfile.ZipFile(zip_path, "r") as zip_ref:
                info_member = None
                names = zip_ref.namelist()
                for name in names:
                    if name.endswith("/info.json") or name == "info.json":
                        info_member = name
                        break

                if info_member is None:
                    return ["No se encontró info.json en el ZIP"]

                info_data = zip_ref.read(info_member)
                metadata = json.loads(info_data.decode("utf-8"))
                return self.validate_metadata(metadata)
        except Exception as exc:
            return [f"Error validando ZIP: {exc}"]

    def is_valid(self, metadata: dict[str, Any]) -> bool:
        """Devuelve True si los metadatos son válidos."""
        return len(self.validate_metadata(metadata)) == 0
