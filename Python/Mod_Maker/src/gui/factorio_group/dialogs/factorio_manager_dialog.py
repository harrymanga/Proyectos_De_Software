"""Diálogo para gestionar mods instalados de cualquier juego."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.i18n import translate
from src.core.logger import get_logger
from src.core.plugin_system import PluginSystem
from src.gui.dialogs.edit_mod_dialog import EditModDialog
from src.gui.dialogs.game_path_dialog import GamePathDialog

logger = get_logger(__name__)


class FactorioManagerDialog(QWidget):
    """Diálogo para listar, instalar, desinstalar, editar y gestionar mods de un juego."""

    def __init__(self, plugin_system: PluginSystem, game_id: str, game_name: str, parent=None) -> None:
        super().__init__(parent)
        self.plugin_system = plugin_system
        self.game_id = game_id
        self.game_name = game_name
        self._setup_ui()
        self.refresh_mods()

    def _setup_ui(self) -> None:
        self.setWindowTitle(translate("dialog.manager.title"))
        self.setMinimumWidth(600)

        layout = QVBoxLayout(self)

        # Título
        title_label = QLabel(translate("dialog.manager.title"))
        title_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(title_label)

        # Información de la carpeta de mods
        self.folder_label = QLabel()
        layout.addWidget(self.folder_label)

        # Botón configurar carpeta
        config_btn = QPushButton(translate("dialog.manager.configure_path"))
        config_btn.clicked.connect(self._configure_mods_path)
        layout.addWidget(config_btn)

        # Lista de mods
        self.mods_list = QListWidget()
        self.mods_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.mods_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.mods_list.customContextMenuRequested.connect(self._show_context_menu)
        self.mods_list.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.mods_list)

        # Botones de acción
        btn_layout = QHBoxLayout()

        self.refresh_btn = QPushButton(translate("dialog.manager.refresh"))
        self.refresh_btn.clicked.connect(self.refresh_mods)
        btn_layout.addWidget(self.refresh_btn)

        self.install_btn = QPushButton(translate("dialog.mod.install"))
        self.install_btn.clicked.connect(self._install_mod)
        btn_layout.addWidget(self.install_btn)

        self.uninstall_btn = QPushButton(translate("dialog.mod.uninstall"))
        self.uninstall_btn.clicked.connect(self._uninstall_mod)
        self.uninstall_btn.setEnabled(False)
        btn_layout.addWidget(self.uninstall_btn)

        self.edit_btn = QPushButton(translate("dialog.mod.edit"))
        self.edit_btn.clicked.connect(self._edit_mod)
        self.edit_btn.setEnabled(False)
        btn_layout.addWidget(self.edit_btn)

        self.rename_btn = QPushButton(translate("dialog.mod.rename"))
        self.rename_btn.clicked.connect(self._rename_mod)
        self.rename_btn.setEnabled(False)
        btn_layout.addWidget(self.rename_btn)

        layout.addLayout(btn_layout)

        self.refresh_mods()

    def refresh_mods(self) -> None:
        """Refresca la lista de mods instalados."""
        self.mods_list.clear()
        mods_folder = self.plugin_system.get_game_folder(self.game_id)
        if not mods_folder:
            item = QListWidgetItem(translate("dialog.mod.no_folder_configured"))
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.mods_list.addItem(item)
            self.folder_label.setText(translate("dialog.mod.no_folder_configured"))
            return

        self.folder_label.setText(f"{translate('dialog.mod.mods_folder')}: {mods_folder}")
        try:
            mods = self.plugin_system.list_installed_mods()
            if not mods:
                item = QListWidgetItem(translate("dialog.mod.no_mods_installed"))
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.mods_list.addItem(item)
                return
            for mod_path in mods:
                item = QListWidgetItem(mod_path.name)
                item.setData(Qt.ItemDataRole.UserRole, str(mod_path))
                self.mods_list.addItem(item)
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error listando mods: %s", exc)
            item = QListWidgetItem(f"Error al listar mods: {exc}")
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.mods_list.addItem(item)

    def _configure_mods_path(self) -> None:
        """Abre el diálogo para configurar la carpeta de mods manualmente."""
        current = self.plugin_system.get_game_folder(self.game_id)
        dialog = GamePathDialog(self.game_name, current, self)
        if dialog.exec():
            new_path = dialog.get_selected_path()
            if new_path:
                try:
                    self.plugin_system.set_game_folder(self.game_id, new_path)
                    self.refresh_mods()
                except Exception as exc:  # pragma: no cover - defensivo
                    logger.error("Error configurando ruta: %s", exc)
                    QMessageBox.critical(
                        self,
                        translate("dialog.mod.error"),
                        f"No se pudo configurar la ruta: {exc}",
                    )

    def _on_selection_changed(self) -> None:
        item = self.mods_list.currentItem()
        has_selection = item is not None
        self.uninstall_btn.setEnabled(has_selection)
        self.edit_btn.setEnabled(has_selection)
        self.rename_btn.setEnabled(has_selection)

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

        if not self.plugin.validate(mod_path):
            QMessageBox.warning(
                self,
                translate("dialog.mod.install"),
                translate("dialog.mod.invalid_name"),
            )
            return

        try:
            self.plugin.install_mod(mod_path)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.mod.install"),
                f"Mod instalado: {mod_path.name}",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error instalando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.install"),
                f"Error instalando mod: {exc}",
            )

    def _edit_mod(self) -> None:
        """Abre el diálogo de edición directa del mod seleccionado."""
        item = self.mods_list.currentItem()
        if not item:
            return

        mod_name = item.text()
        mods_folder = self.plugin_system.get_game_folder(self.game_id)
        if not mods_folder:
            return

        mod_path = Path(mods_folder) / mod_name

        if not self.plugin.validate(mod_path):
            QMessageBox.warning(
                self,
                translate("dialog.mod.edit"),
                translate("dialog.mod.invalid_name"),
            )
            return

        dialog = EditModDialog(self.plugin, mod_path, self)
        dialog.exec()

    def _uninstall_mod(self) -> None:
        item = self.mods_list.currentItem()
        if not item:
            return

        mod_name = item.text()

        try:
            self.plugin.uninstall_mod(mod_name)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.mod.uninstall"),
                f"Mod desinstalado: {mod_name}",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error desinstalando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.uninstall"),
                f"Error desinstalando mod: {exc}",
            )

    def _show_context_menu(self, position) -> None:
        """Muestra menú contextual con clic derecho sobre la lista de mods."""
        item = self.mods_list.itemAt(position)
        menu = QMenu(self)

        # Siempre disponible: instalar mod
        install_action = QAction(translate("dialog.mod.install"), self)
        install_action.triggered.connect(self._install_mod)
        menu.addAction(install_action)

        if item is not None:
            menu.addSeparator()

            # Desinstalar mod seleccionado
            uninstall_action = QAction(translate("dialog.mod.uninstall"), self)
            uninstall_action.triggered.connect(self._uninstall_mod)
            menu.addAction(uninstall_action)

            # Renombrar mod seleccionado
            rename_action = QAction(translate("dialog.mod.rename"), self)
            rename_action.triggered.connect(self._rename_mod)
            menu.addAction(rename_action)

        menu.exec(self.mods_list.mapToGlobal(position))

    def _rename_mod(self) -> None:
        """Renombra el mod seleccionado en la lista de mods instalados."""
        item = self.mods_list.currentItem()
        if not item:
            QMessageBox.warning(
                self,
                translate("dialog.mod.rename"),
                "Seleccione un mod para renombrar.",
            )
            return

        current_name = item.text()
        mods_folder = self.plugin_system.get_game_folder(self.game_id)
        if not mods_folder:
            return

        current_path = Path(mods_folder) / current_name
        if not current_path.exists():
            QMessageBox.warning(
                self,
                translate("dialog.mod.rename"),
                f"El archivo '{current_name}' no existe en la carpeta de mods.",
            )
            return

        new_name, ok = QInputDialog.getText(
            self,
            translate("dialog.mod.rename"),
            f"Nuevo nombre para '{current_name}':",
            text=current_name,
        )
        if not ok or not new_name.strip():
            return

        new_name = new_name.strip()
        if new_name == current_name:
            return

        # Validar nombre (sin caracteres prohibidos)
        forbidden = {"/", "\\", ":", "*", "?", "\"", "<", ">", "|"}
        if any(char in new_name for char in forbidden):
            QMessageBox.warning(
                self,
                translate("dialog.mod.rename"),
                "El nombre contiene caracteres prohibidos.",
            )
            return

        new_path = Path(mods_folder) / new_name
        if new_path.exists():
            QMessageBox.warning(
                self,
                translate("dialog.mod.rename"),
                f"Ya existe un mod con el nombre '{new_name}'.",
            )
            return

        try:
            current_path.rename(new_path)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.mod.rename"),
                f"Mod renombrado: {current_name} -> {new_name}",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error renombrando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.rename"),
                f"Error renombrando mod: {exc}",
            )
