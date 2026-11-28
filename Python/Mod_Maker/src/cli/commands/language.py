"""Comando language - Gestionar el idioma de la aplicación."""

from __future__ import annotations

import argparse

from src.cli.helpers import print_error, print_info
from src.core.config import ConfigManager
from src.core.i18n import i18n, translate


def cmd_language(args: argparse.Namespace, plugin=None) -> int:
    """Gestionar el idioma de la aplicación.

    Sin argumentos, muestra el idioma actual y los disponibles.
    Con un código de idioma, lo cambia y lo persiste en la configuración.
    """
    config = ConfigManager()
    available = i18n.get_available_languages()
    langs_str = ", ".join(available)

    current = config.get("app", "language", "es")
    if current not in available:
        current = "es"

    # Si no se pasa código de idioma, mostrar estado actual
    if not args.lang:
        print_info(translate("cli.language.current", lang=current))
        print_info(translate("cli.language.available", langs=langs_str))
        return 0

    new_lang = args.lang

    # Validar que el idioma exista
    if new_lang not in available:
        print_error(
            translate("cli.language.invalid", lang=new_lang, langs=langs_str)
        )
        return 1

    # Cambiar el idioma y persistir
    i18n.set_language(new_lang)
    config.set("app", "language", new_lang)
    print_info(translate("cli.language.set", lang=new_lang))
    return 0
