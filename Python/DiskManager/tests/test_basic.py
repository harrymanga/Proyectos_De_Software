"""Tests básicos de DiskManager."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
LANG_DIR = SRC_DIR / "lang"

sys.path.insert(0, str(SRC_DIR))

from src.i18n import I18n
from src.core.device import list_disks, is_root, get_system_disk


def test_i18n_es_default() -> None:
    """El español es el idioma por defecto."""
    i18n = I18n(LANG_DIR, default_lang="es")
    assert i18n.t("app.title") == "DiskManager"
    assert i18n.t("operations.clone_disk") == "Clonar disco"


def test_i18n_en() -> None:
    """El inglés funciona tras cambiar de idioma."""
    i18n = I18n(LANG_DIR, default_lang="es")
    i18n.set_language("en")
    assert i18n.t("app.title") == "DiskManager"
    assert i18n.t("operations.clone_disk") == "Clone disk"


def test_i18n_fallback() -> None:
    """Clave inexistente devuelve la clave misma, no lanza excepción."""
    i18n = I18n(LANG_DIR, default_lang="es")
    assert i18n.t("clave.que.no.existe") == "clave.que.no.existe"


def test_i18n_params() -> None:
    """Los parámetros de formato se sustituyen correctamente."""
    i18n = I18n(LANG_DIR, default_lang="es")
    txt = i18n.t("messages.confirm_destructive", destination="/dev/sdb")
    assert "/dev/sdb" in txt


def test_languages_are_complete() -> None:
    """Cada clave existe en todos los idiomas (sin huérfanas)."""
    import json
    es = json.loads((LANG_DIR / "lang_es.json").read_text(encoding="utf-8"))
    en = json.loads((LANG_DIR / "lang_en.json").read_text(encoding="utf-8"))

    def claves(d, prefijo=""):
        resultado = []
        for k, v in d.items():
            clave = f"{prefijo}.{k}" if prefijo else k
            if isinstance(v, dict):
                resultado.extend(claves(v, clave))
            else:
                resultado.append(clave)
        return resultado

    claves_es = set(claves(es))
    claves_en = set(claves(en))
    assert claves_es == claves_en, f"Faltan claves: {claves_es ^ claves_en}"


def test_list_disks_returns_list() -> None:
    """list_disks devuelve una lista (puede estar vacía en CI sin discos)."""
    disks = list_disks()
    assert isinstance(disks, list)


def test_is_root_returns_bool() -> None:
    """is_root devuelve un booleano."""
    assert isinstance(is_root(), bool)


def test_get_system_disk_returns_str_or_none() -> None:
    """get_system_disk devuelve str o None."""
    resultado = get_system_disk()
    assert resultado is None or isinstance(resultado, str)


if __name__ == "__main__":
    test_i18n_es_default()
    test_i18n_en()
    test_i18n_fallback()
    test_i18n_params()
    test_languages_are_complete()
    test_list_disks_returns_list()
    test_is_root_returns_bool()
    test_get_system_disk_returns_str_or_none()
    print("Todos los tests pasaron.")
