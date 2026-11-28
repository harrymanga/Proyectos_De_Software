"""Carga dinámica de idiomas para DiskManager (§57).

Archivos de idioma en src/lang/lang_<codigo>.json.
Español por defecto con fallback. Cada clave existe en todos los idiomas.
Agregar un idioma es solo añadir un archivo JSON; cero cambios de código.
Todas las claves están en inglés (código); los valores son textos de usuario traducidos.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


LANG_DIR = Path(__file__).resolve().parent / "lang"
DEFAULT_LANG = "es"
FALLBACK_LANG = "es"


class I18n:
    """Gestor de internacionalización con carga dinámica de JSON."""

    def __init__(self, lang_dir: Path | str, default_lang: str = DEFAULT_LANG) -> None:
        self.lang_dir = Path(lang_dir)
        self.default_lang = default_lang
        self.current_lang = default_lang
        self._strings: dict[str, dict[str, Any]] = {}
        self._load_all()

    def _load_all(self) -> None:
        """Carga todos los archivos lang_*.json disponibles."""
        if not self.lang_dir.exists():
            return
        for path in sorted(self.lang_dir.glob("lang_*.json")):
            code = path.stem[len("lang_"):]
            try:
                with path.open("r", encoding="utf-8") as fh:
                    self._strings[code] = json.load(fh)
            except (json.JSONDecodeError, OSError) as exc:
                print(f"[I18n] Advertencia: no se pudo cargar {path}: {exc}")

    def set_language(self, lang: str) -> None:
        """Cambia el idioma activo. Si no existe, usa el fallback."""
        if lang in self._strings:
            self.current_lang = lang
        elif self.default_lang in self._strings:
            self.current_lang = self.default_lang
        else:
            self.current_lang = FALLBACK_LANG

    def available_languages(self) -> list[str]:
        """Devuelve los códigos de idioma cargados."""
        return sorted(self._strings.keys())

    def t(self, key: str, **params: Any) -> str:
        """Traduce una clave con parámetros opcionales de formato.

        Busca en el idioma activo; si falta, usa default; si falta también,
        devuelve la clave misma (never-missing fallback).
        """
        text: Any = None
        for lang in (self.current_lang, self.default_lang, FALLBACK_LANG):
            if lang in self._strings:
                text = self._resolve_key(self._strings[lang], key)
                if text is not None:
                    break
        if text is None:
            text = key
        if params:
            try:
                text = text.format(**params)
            except (KeyError, IndexError):
                pass
        return str(text)

    # Alias para retrocompatibilidad
    translate = t

    @staticmethod
    def _resolve_key(data: dict[str, Any], key: str) -> Any:
        """Resuelve una clave plana con punto, ej. 'menu.file.exit', en un diccionario plano."""
        return data.get(key)
