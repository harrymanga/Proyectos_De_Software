"""Panel de operaciones de mod específico para Factorio.

Hereda del panel genérico y sobrescribe create_op_tab para devolver las
pestañas específicas de Factorio (crear mod, extraer, tweaks, etc.).
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QFileDialog,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.i18n import translate
from src.core.logger import get_logger
from src.core.plugin_system import PluginSystem
from src.gui.dialogs.create_mod_dialog import CreateModDialog
from src.gui.dialogs.extract_mod_dialog import ExtractModDialog
from src.gui.dialogs.rebuild_mod_dialog import RebuildModDialog
from src.gui.dialogs.uninstall_mod_dialog import UninstallModDialog
from src.plugins.factorio_group.factorio_plugin import FactorioPlugin

logger = get_logger(__name__)


class FactorioSettingsTab(QWidget):
    """Pestaña de configuración específica de Factorio."""

    def __init__(self, plugin_system: PluginSystem, parent=None) -> None:
        super().__init__(parent)
        self.plugin_system = plugin_system
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.config_path_btn = QPushButton(
            translate("dialog.manager.configure_path")
        )
        self.config_path_btn.clicked.connect(self._configure_mods_path)
        layout.addWidget(self.config_path_btn)

        self.update_mode_btn = QPushButton(translate("dialog.mod.update"))
        self.update_mode_btn.clicked.connect(self._update_mode)
        layout.addWidget(self.update_mode_btn)

    def _configure_mods_path(self) -> None:
        from src.gui.dialogs.game_path_dialog import GamePathDialog

        current = self.plugin_system.get_game_folder("factorio")
        dialog = GamePathDialog("factorio", current, self)
        dialog.show()

    def _update_mode(self) -> None:
        QMessageBox.information(
            self,
            translate("dialog.mod.update"),
            "Seleccione el modo de actualización en la configuración.",
        )


class ModOperationsPanel(BaseModOpsPanel):
    """Panel para gestionar mods de Factorio.

    Hereda de ModOperationsPanel genérico y agrega lógica específica
    de Factorio: crear, extraer, reconstruir, instalar, desinstalar mods,
    configurar ruta, crear items, tweaks, sprite sheets y exportar mods.
    """

    mod_created = Signal(str)
    mod_extracted = Signal(str)
    mod_rebuilt = Signal(str)
    mod_installed = Signal(str)
    mod_uninstalled = Signal(str)

    def __init__(
        self,
        plugin_system: PluginSystem,
        game_id: str,
        parent=None,
    ) -> None:
        super().__init__(plugin_system, game_id, parent)
        self.factorio_plugin: FactorioPlugin | None = (
            self.plugin_system.get_plugin("factorio")
            if self.plugin_system
            else None
        )
        self.current_mod_dir: Path | None = None

    def _create_mod(self) -> None:
        plugin = self.plugin_system.get_plugin(self.game_id)
        if plugin is None:
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                translate("cli.menu.mods_not_implemented", game=self.game_id),
            )
            return

        dialog = CreateModDialog(plugin, self)
        dialog.show()
        self.refresh_mods()

    def _extract_mod(self) -> None:
        plugin = self.plugin_system.get_plugin(self.game_id)
        if plugin is None or not hasattr(plugin, "extract"):
            QMessageBox.warning(
                self,
                translate("dialog.mod.extract"),
                translate("cli.menu.mods_not_implemented", game=self.game_id),
            )
            return

        dialog = ExtractModDialog(plugin, self)
        dialog.show()
        self.refresh_mods()

    def _rebuild_mod(self) -> None:
        plugin = self.plugin_system.get_plugin(self.game_id)
        if plugin is None or not hasattr(plugin, "build"):
            QMessageBox.warning(
                self,
                translate("dialog.rebuild_mod.title"),
                translate("cli.menu.mods_not_implemented", game=self.game_id),
            )
            return

        dialog = RebuildModDialog(plugin, self)
        dialog.show()
        self.refresh_mods()

    def _install_mod(self) -> None:
        mods_folder = self.plugin_system.get_game_folder(self.game_id)
        if not mods_folder:
            QMessageBox.warning(
                self,
                translate("dialog.mod.install"),
                translate("dialog.mod.no_folder_configured"),
            )
            return

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            translate("dialog.mod.select_mod"),
            "",
            "Archivos ZIP (*.zip)",
        )
        if not file_path:
            return

        mod_path = Path(file_path)

        plugin = self.plugin_system.get_plugin(self.game_id)
        if plugin is None or not plugin.validate(mod_path):
            QMessageBox.warning(
                self,
                translate("dialog.mod.install"),
                translate("dialog.mod.invalid_zip"),
            )
            return

        try:
            plugin.install_mod(mod_path)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.mod.install"),
                f"Mod instalado: {mod_path.name}",
            )
        except Exception as exc:
            logger.error("Error instalando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.install"),
                f"Error instalando mod: {exc}",
            )

    def _uninstall_mod(self) -> None:
        plugin = self.plugin_system.get_plugin(self.game_id)
        if plugin is None or not hasattr(plugin, "uninstall_mod"):
            QMessageBox.warning(
                self,
                translate("dialog.mod.uninstall"),
                translate("cli.menu.mods_not_implemented", game=self.game_id),
            )
            return

        dialog = UninstallModDialog(plugin, self)
        dialog.show()
        self.refresh_mods()

    def _new_item(self) -> None:
        QMessageBox.information(
            self,
            translate("menu.mods.new_item"),
            translate("cli.menu.mods_not_implemented", game=self.game_id),
        )

    def _tweaks(self) -> None:
        QMessageBox.information(
            self,
            translate("menu.mods.tweaks"),
            translate("cli.menu.mods_not_implemented", game=self.game_id),
        )

    def _sprite_sheet(self) -> None:
        QMessageBox.information(
            self,
            translate("menu.mods.sprite_sheet"),
            translate("cli.menu.mods_not_implemented", game=self.game_id),
        )

    def _export_mod(self) -> None:
        QMessageBox.information(
            self,
            translate("menu.mods.export_zip"),
            translate("cli.menu.mods_not_implemented", game=self.game_id),
        )

    def _debug_mod(self) -> None:
        QMessageBox.information(
            self,
            translate("menu.mods.lua_editor"),
            translate("cli.menu.mods_not_implemented", game=self.game_id),
        )

    def refresh_mods(self) -> None:
        pass
