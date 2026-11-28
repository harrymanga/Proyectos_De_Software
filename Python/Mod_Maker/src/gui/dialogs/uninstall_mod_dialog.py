"""Diálogo de confirmación para desinstalar un mod de Factorio."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from src.cli.helpers import print_ok
from src.core.i18n import translate
from src.core.logger import get_logger
from src.core.plugin_system import BasePlugin

logger = get_logger(__name__)


class UninstallModDialog(QDialog):
    """Diálogo que confirma la desinstalación de un mod."""

    def __init__(
        self,
        plugin: BasePlugin,
        parent: QWidget | None = None,
        mod_name: str | None = None,
    ) -> None:
        super().__init__(parent)
        self.plugin = plugin
        self.mod_name: str = mod_name or ""
        self.plugin: BasePlugin = plugin
        self.setWindowTitle(translate("dialog.mod.uninstall"))
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        msg = translate("dialog.mod.uninstall_confirm", name=self.mod_name)
        layout.addWidget(QLabel(msg))

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Yes | QDialogButtonBox.StandardButton.No,
            self,
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.setLayout(layout)

    def _accept(self) -> None:
        if not self.mod_name:
            self.reject()
            return
        try:
            uninstall_mod = getattr(self.plugin, "uninstall_mod", None)
            if uninstall_mod is None:
                raise AttributeError("El plugin no soporta desinstalación de mods.")
            uninstall_mod(self.mod_name, keep_backup=False)
            print_ok(f"Mod '{self.mod_name}' desinstalado.")
            self.accept()
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error desinstalando mod %s: %s", self.mod_name, exc)
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.critical(
                self, translate("dialog.mod.uninstall_error"), str(exc)
            )
            self.reject()
