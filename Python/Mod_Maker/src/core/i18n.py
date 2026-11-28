"""Internacionalización de Mod_Maker.

Norma §14 y §57: idiomas en archivos JSON separados con carga dinámica.
Español por defecto con fallback; cada clave existe en todos los idiomas.
Agregar un idioma es añadir un archivo, cero cambios de código.
"""

from __future__ import annotations

import json
from pathlib import Path

logger = __import__("src.core.logger", fromlist=["get_logger"]).get_logger(__name__)

LANG_DIR = Path(__file__).resolve().parent.parent / "lang"
DEFAULT_LANGUAGE = "es"
FALLBACK_LANGUAGE = "en"


class I18nManager:
    """Carga traducciones desde archivos JSON y provee el método translate()."""

    def __init__(self, lang_dir: Path | None = None, language: str = DEFAULT_LANGUAGE) -> None:
        self.lang_dir = lang_dir or LANG_DIR
        self._translations: dict[str, dict[str, str]] = {}
        self.language = DEFAULT_LANGUAGE
        self._load_all()
        self._set_language(language)

    def _load_all(self) -> None:
        """Carga todos los archivos lang_xx.json disponibles.

        Primero carga los archivos raíz, luego los de subdirectorios
        específicos de juego (ej. factorio_group/lang_es.json).
        Los archivos raíz tienen prioridad sobre los específicos.
        """
        # 1. Cargar archivos raíz en lang_dir
        for lang_file in sorted(self.lang_dir.glob("lang_*.json")):
            lang_code = lang_file.stem[len("lang_"):]
            try:
                with lang_file.open("r", encoding="utf-8") as f:
                    self._translations[lang_code] = json.load(f)
            except Exception as exc:
                logger.error("No se pudo cargar el idioma %s: %s", lang_code, exc)

        # 2. Cargar archivos específicos de grupos de juegos
        #    (ej. factorio_group/lang_es.json)
        #    Solo agregar claves que no existan ya (los archivos raíz tienen prioridad)
        for lang_dir in sorted(self.lang_dir.iterdir()):
            if not lang_dir.is_dir():
                continue
            for lang_file in sorted(lang_dir.glob("lang_*.json")):
                lang_code = lang_file.stem[len("lang_"):]
                try:
                    with lang_file.open("r", encoding="utf-8") as f:
                        game_translations = json.load(f)
                    # Agregar solo claves que no existan ya
                    if lang_code not in self._translations:
                        self._translations[lang_code] = {}
                    for key, value in game_translations.items():
                        if key not in self._translations[lang_code]:
                            self._translations[lang_code][key] = value
                except Exception as exc:
                    logger.error("No se pudo cargar el idioma %s: %s", lang_code, exc)

    def _set_language(self, language: str) -> None:
        if language not in self._translations:
            language = FALLBACK_LANGUAGE
        if language not in self._translations:
            language = DEFAULT_LANGUAGE
        self.language = language

    def set_language(self, language: str) -> None:
        """Cambia el idioma activo."""
        self._set_language(language)

    def get_available_languages(self) -> list[str]:
        """Devuelve la lista de códigos de idioma disponibles."""
        return sorted(self._translations.keys())

    def translate(self, key: str, **kwargs) -> str:
        """Traduce una clave al idioma activo con fallback a inglés y español."""
        text = self._lookup(key, self.language)
        if text is None:
            text = self._lookup(key, FALLBACK_LANGUAGE)
        if text is None:
            text = key
        return text.format(**kwargs) if kwargs else text

    def _lookup(self, key: str, language: str) -> str | None:
        translations = self._translations.get(language, {})
        return translations.get(key)

    def validate_keys(self) -> list[str]:
        """Devuelve claves que faltan en algún idioma (huérfanas o incompletas).

        Itera la unión de claves de todos los idiomas cargados y reporta,
        para cada idioma, las claves que no están definidas en él.
        """
        missing: list[str] = []
        all_keys: set[str] = set()
        for translations in self._translations.values():
            all_keys.update(translations.keys())

        for lang_code in sorted(self._translations.keys()):
            translations = self._translations[lang_code]
            for key in sorted(all_keys):
                if key not in translations:
                    missing.append(f"{lang_code}:{key}")
        return missing


# Instancia singleton para uso en la aplicación
i18n = I18nManager()


def translate(key: str, **kwargs) -> str:
    """Función de conveniencia para traducir una clave."""
    return i18n.translate(key, **kwargs)
