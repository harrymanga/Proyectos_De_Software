"""Explorador de mods integrado para el panel lateral izquierdo.

Muestra la lista de juegos con mods detectados y los mods instalados
de cada uno, permitiendo seleccionar un mod para editarlo o gestionarlo.
Incluye menú contextual con clic derecho para instalar, extraer, actualizar,
desinstalar y renombrar mods.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Qt, Signal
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
from src.core.mod_updater import ModUpdater
from src.core.plugin_system import PluginSystem
from src.core.security import SecurityError
from src.plugins.factorio_group.factorio_plugin import FactorioPlugin

logger = get_logger(__name__)


class ModsExplorerPanel(QWidget):
    """Panel lateral izquierdo: lista de juegos y mods instalados.

    Emite mod_selected cuando el usuario selecciona un mod para editarlo.
    """

    mod_selected = Signal(str)  # ruta del archivo .zip del mod

    def __init__(
        self,
        plugin_system: PluginSystem,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.plugin_system = plugin_system
        self._setup_ui()
        self.refresh_mods()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Título
        title = QLabel("Mods instalados")
        title.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(title)

        # Lista de mods
        self.mods_list = QListWidget()
        self.mods_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.mods_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.mods_list.customContextMenuRequested.connect(self._show_context_menu)
        self.mods_list.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.mods_list)

        # Botón refrescar
        self.refresh_btn = QPushButton("Actualizar lista")
        self.refresh_btn.clicked.connect(self.refresh_mods)
        layout.addWidget(self.refresh_btn)

        # Botón editar mod seleccionado
        self.edit_btn = QPushButton("Editar mod seleccionado")
        self.edit_btn.clicked.connect(self._edit_selected)
        self.edit_btn.setEnabled(False)
        layout.addWidget(self.edit_btn)

        # Selección
        self.mods_list.itemSelectionChanged.connect(self._on_selection_changed)

    def _on_selection_changed(self) -> None:
        item = self.mods_list.currentItem()
        has_selection = (
            item is not None
            and item.text() != "No hay mods instalados en Factorio."
        )
        self.edit_btn.setEnabled(has_selection)

    def _on_item_double_clicked(self, item: QListWidgetItem) -> None:
        text = item.text()
        if text == "No hay mods instalados en Factorio.":
            return
        mod_path = item.data(Qt.ItemDataRole.UserRole)
        if mod_path:
            self.mod_selected.emit(mod_path)

    def _edit_selected(self) -> None:
        item = self.mods_list.currentItem()
        if not item:
            return
        mod_path = item.data(Qt.ItemDataRole.UserRole)
        if mod_path:
            self.mod_selected.emit(mod_path)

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

            # Actualizar mod seleccionado
            update_action = QAction(translate("dialog.mod.update"), self)
            update_action.triggered.connect(self._update_mod)
            menu.addAction(update_action)

            # Desinstalar mod seleccionado
            uninstall_action = QAction(translate("dialog.mod.uninstall"), self)
            uninstall_action.triggered.connect(self._uninstall_mod)
            menu.addAction(uninstall_action)

            # Renombrar mod seleccionado
            rename_action = QAction(translate("dialog.mod.rename"), self)
            rename_action.triggered.connect(self._rename_mod)
            menu.addAction(rename_action)

        menu.exec(self.mods_list.mapToGlobal(position))

    def _install_mod(self) -> None:
        mods_folder = self.plugin_system.get_game_folder("factorio")
        if not mods_folder:
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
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

        if not self.plugin_system.get_plugin("factorio").validate(mod_path):
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                translate("dialog.mod.invalid_zip"),
            )
            return

        try:
            self.plugin_system.get_plugin("factorio").install_mod(mod_path)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.create_mod.title"),
                f"Mod instalado: {mod_path.name}",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error instalando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.create_mod.title"),
                f"Error instalando mod: {exc}",
            )

    def _update_mod(self) -> None:
        """Actualiza un mod desde el portal oficial de Factorio."""
        item = self.mods_list.currentItem()
        if not item:
            return

        mod_name = item.text()
        mods_folder = self.plugin_system.get_game_folder("factorio")
        if not mods_folder:
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                translate("dialog.mod.no_folder_configured"),
            )
            return

        mod_path = Path(mods_folder) / mod_name
        if not mod_path.exists():
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                f"El archivo '{mod_name}' no existe en la carpeta de mods.",
            )
            return

        metadata = self.plugin_system.get_plugin("factorio").get_metadata(mod_path)
        if not metadata:
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                f"No se pudieron leer los metadatos de '{mod_name}'.",
            )
            return

        current_version = metadata.get("version", "0.0.0")
        _print_info = logger.info
        _print_info(f"Versión actual de '{mod_name}': {current_version}")

        # Extraer nombre real del mod (sin versión ni extensión .zip)
        mod_file_stem = Path(mod_name).stem
        import re

        mod_api_name = re.sub(r"_\d+\.\d+\.\d+$", "", mod_file_stem)

        updater = ModUpdater()
        try:
            update_info = updater.check_for_update(mod_api_name, current_version)
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error consultando actualización: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.create_mod.title"),
                f"Error consultando actualizaciones: {exc}",
            )
            return

        if not update_info:
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                f"No se pudo verificar actualizaciones para '{mod_name}'.",
            )
            return

        if not update_info.has_update:
            QMessageBox.information(
                self,
                translate("dialog.create_mod.title"),
                f"'{mod_name}' ya está actualizado (v{current_version}).",
            )
            return

        if update_info.requires_auth:
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                f"Se requieren credenciales de Factorio para actualizar '{mod_name}'. "
                "Configure usuario y token en Configuración > Cuenta de Factorio.",
            )
            return

        confirm = QMessageBox.question(
            self,
            translate("dialog.create_mod.title"),
            f"¿Descargar e instalar la versión {update_info.latest_version} de '{mod_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            keep_backup = False
            updater.update_mod(mod_name, current_version, Path(mods_folder), keep_backup=keep_backup)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.create_mod.title"),
                f"Mod '{mod_name}' actualizado a v{update_info.latest_version}.",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error actualizando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.create_mod.title"),
                f"Error actualizando mod: {exc}",
            )

    def _uninstall_mod(self) -> None:
        item = self.mods_list.currentItem()
        if not item:
            return

        mod_name = item.text()

        try:
            self.plugin_system.get_plugin("factorio").uninstall_mod(mod_name)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.create_mod.title"),
                f"Mod desinstalado: {mod_name}",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error desinstalando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.create_mod.title"),
                f"Error desinstalando mod: {exc}",
            )

    def _rename_mod(self) -> None:
        """Renombra el mod seleccionado en la lista de mods instalados."""
        item = self.mods_list.currentItem()
        if not item:
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                translate("dialog.mod.select_to_rename"),
            )
            return

        current_name = item.text()
        mods_folder = self.plugin_system.get_game_folder("factorio")
        if not mods_folder:
            return

        current_path = Path(mods_folder) / current_name
        if not current_path.exists():
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                f"El archivo '{current_name}' no existe en la carpeta de mods.",
            )
            return

        new_name, ok = QInputDialog.getText(
            self,
            translate("dialog.create_mod.title"),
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
                translate("dialog.create_mod.title"),
                "El nombre contiene caracteres prohibidos.",
            )
            return

        new_path = Path(mods_folder) / new_name
        if new_path.exists():
            QMessageBox.warning(
                self,
                translate("dialog.create_mod.title"),
                f"Ya existe un mod con el nombre '{new_name}'.",
            )
            return

        try:
            current_path.rename(new_path)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.create_mod.title"),
                f"Mod renombrado: {current_name} -> {new_name}",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error renombrando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.create_mod.title"),
                f"Error renombrando mod: {exc}",
            )

    def refresh_mods(self) -> None:
        """Refresca la lista de mods instalados."""
        self.mods_list.clear()
        mods_folder = self.plugin_system.get_game_folder("factorio")
        if not mods_folder:
            item = QListWidgetItem(
                "No se detectó la carpeta de mods de Factorio."
            )
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.mods_list.addItem(item)
            return
        try:
            mods = self.plugin_system.get_plugin("factorio").list_installed_mods()
            if not mods:
                item = QListWidgetItem(
                    "No hay mods instalados en Factorio."
                )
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
