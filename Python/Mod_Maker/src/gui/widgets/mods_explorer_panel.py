"""Explorador de mods integrado para el panel lateral izquierdo.

Muestra la lista de juegos con mods detectados y los mods instalados
de cada uno, permitiendo seleccionar un mod para editarlo o gestionarlo.
Es genérico: funciona con cualquier plugin de juego registrado en el
PluginSystem, no solo con Factorio.

Incluye menú contextual con clic derecho para instalar, extraer, actualizar,
desinstalar y renombrar mods (según lo que soporte el plugin del juego).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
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

logger = get_logger(__name__)


class ModsExplorerPanel(QWidget):
    """Panel lateral izquierdo: lista de juegos y mods instalados.

    Emite mod_selected cuando el usuario selecciona un mod para editarlo.
    """

    mod_selected = Signal(str)

    def __init__(
        self,
        plugin_system: PluginSystem,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.plugin_system = plugin_system
        self._current_game_id: str | None = None
        self._setup_ui()
        self.refresh_mods()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Título
        title = QLabel(translate("widget.mods_explorer_panel.title"))
        title.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(title)

        # Selector de juego
        self.game_combo = QComboBox()
        self.game_combo.currentIndexChanged.connect(self._on_game_changed)
        layout.addWidget(self.game_combo)

        # Lista de mods
        self.mods_list = QListWidget()
        self.mods_list.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        self.mods_list.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.mods_list.customContextMenuRequested.connect(self._show_context_menu)
        self.mods_list.itemDoubleClicked.connect(self._on_item_double_clicked)
        layout.addWidget(self.mods_list)

        # Botón refrescar
        self.refresh_btn = QPushButton(translate("dialog.manager.refresh"))
        self.refresh_btn.clicked.connect(self.refresh_mods)
        layout.addWidget(self.refresh_btn)

        # Botón editar mod seleccionado
        self.edit_btn = QPushButton(translate("widget.mods_explorer_panel.edit_btn"))
        self.edit_btn.clicked.connect(self._edit_selected)
        self.edit_btn.setEnabled(False)
        layout.addWidget(self.edit_btn)

        self.mods_list.itemSelectionChanged.connect(self._on_selection_changed)
        self._load_games()

    def _load_games(self) -> None:
        """Carga los juegos disponibles en el combo."""
        self.game_combo.clear()
        games = self.plugin_system.list_plugins()
        for game_id in games:
            self.game_combo.addItem(game_id, game_id)
        if games:
            self._current_game_id = games[0]
            self.game_combo.setCurrentIndex(0)

    def _on_game_changed(self, index: int) -> None:
        """Cambia el juego activo y refresca la lista de mods."""
        if index < 0:
            return
        self._current_game_id = self.game_combo.itemData(index)
        self.refresh_mods()

    def _get_plugin(self) -> Any:
        """Devuelve el plugin del juego activo, o None."""
        if self._current_game_id is None:
            return None
        return self.plugin_system.get_plugin(self._current_game_id)

    def _get_mods_folder(self) -> str | None:
        """Devuelve la carpeta de mods del juego activo."""
        plugin = self._get_plugin()
        if plugin is None:
            return None
        return plugin.get_mods_folder()

    def _on_selection_changed(self) -> None:
        item = self.mods_list.currentItem()
        self.edit_btn.setEnabled(item is not None)

    def _on_item_double_clicked(self, item: QListWidgetItem) -> None:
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

            # Extraer mod seleccionado
            extract_action = QAction(translate("dialog.mod.extract"), self)
            extract_action.triggered.connect(self._extract_mod)
            menu.addAction(extract_action)

            # Actualizar mod seleccionado (si el plugin lo soporta)
            plugin = self._get_plugin()
            if plugin and hasattr(plugin, "update_mod"):
                update_action = QAction(translate("dialog.mod.update"), self)
                update_action.triggered.connect(self._update_mod)
                menu.addAction(update_action)

            # Desinstalar mod seleccionado (si el plugin lo soporta)
            if plugin and hasattr(plugin, "uninstall_mod"):
                uninstall_action = QAction(translate("dialog.mod.uninstall"), self)
                uninstall_action.triggered.connect(self._uninstall_mod)
                menu.addAction(uninstall_action)

            # Renombrar mod seleccionado (si el plugin lo soporta)
            if plugin and hasattr(plugin, "rename_mod"):
                rename_action = QAction(translate("dialog.mod.rename"), self)
                rename_action.triggered.connect(self._rename_mod)
                menu.addAction(rename_action)

        menu.exec(self.mods_list.mapToGlobal(position))

    def _install_mod(self) -> None:
        """Instala un mod para el juego activo."""
        mods_folder = self._get_mods_folder()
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

        plugin = self._get_plugin()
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
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error instalando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.install"),
                f"Error instalando mod: {exc}",
            )

    def _extract_mod(self) -> None:
        """Extrae el mod seleccionado para el juego activo."""
        item = self.mods_list.currentItem()
        if not item:
            return

        mod_path_str = item.data(Qt.ItemDataRole.UserRole)
        if not mod_path_str:
            return

        mod_path = Path(mod_path_str)
        if not mod_path.exists():
            QMessageBox.warning(
                self,
                translate("dialog.mod.extract"),
                f"El archivo '{mod_path}' no existe.",
            )
            return

        output_folder_raw = QInputDialog.getText(
            self,
            translate("dialog.create_mod.title"),
            translate("dialog.extract_mod.select_output_folder"),
            text=str(Path.cwd()),
        )
        if not output_folder_raw[1]:
            return

        output_folder = Path(output_folder_raw[0])

        plugin = self._get_plugin()
        if plugin is None:
            return

        try:
            plugin.extract(mod_path, output_folder)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.mod.extract"),
                f"Mod extraído en: {output_folder}",
            )
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("Error extrayendo mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.extract"),
                f"Error extrayendo mod: {exc}",
            )

    def _update_mod(self) -> None:
        """Actualiza un mod desde el portal oficial del juego."""
        item = self.mods_list.currentItem()
        if not item:
            return

        mod_name = item.text()
        mods_folder = self._get_mods_folder()
        if not mods_folder:
            QMessageBox.warning(
                self,
                translate("dialog.mod.update"),
                translate("dialog.mod.no_folder_configured"),
            )
            return

        mod_path = Path(mods_folder) / mod_name
        if not mod_path.exists():
            QMessageBox.warning(
                self,
                translate("dialog.mod.update"),
                f"El archivo '{mod_name}' no existe en la carpeta de mods.",
            )
            return

        plugin = self._get_plugin()
        if plugin is None:
            return

        metadata = plugin.get_metadata(mod_path)
        if not metadata:
            QMessageBox.warning(
                self,
                translate("dialog.mod.update"),
                f"No se pudieron leer los metadatos de '{mod_name}'.",
            )
            return

        current_version = metadata.get("version", "0.0.0")
        logger.info(f"Versión actual de '{mod_name}': {current_version}")

        # Extraer nombre real del mod (sin versión ni extensión .zip)
        # Ejemplo: DiscoScience_2.0.1.zip -> DiscoScience
        mod_file_stem = Path(mod_name).stem
        import re

        mod_api_name = re.sub(r"_\d+\.\d+\.\d+$", "", mod_file_stem)

        from src.core.factorio_group.mod_updater import ModUpdater

        updater = ModUpdater()
        try:
            update_info = updater.check_for_update(mod_api_name, current_version)
        except Exception as exc:
            logger.error("Error consultando actualización: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.update"),
                f"Error consultando actualizaciones: {exc}",
            )
            return

        if not update_info:
            QMessageBox.warning(
                self,
                translate("dialog.mod.update"),
                f"No se pudo verificar actualizaciones para '{mod_name}'.",
            )
            return

        if not update_info.has_update:
            QMessageBox.information(
                self,
                translate("dialog.mod.update"),
                f"'{mod_name}' ya está actualizado (v{current_version}).",
            )
            return

        if update_info.requires_auth:
            QMessageBox.warning(
                self,
                translate("dialog.mod.update"),
                f"Se requieren credenciales para actualizar '{mod_name}'. "
                "Configure usuario y token en Configuración > Cuenta.",
            )
            return

        # LOG: Imprimir enlace de descarga para verificación
        download_url = update_info.download_url or update_info.download_url_fallback
        logger.info(
            f"URL de descarga para '{mod_name}': {download_url}"
        )

        confirm = QMessageBox.question(
            self,
            translate("dialog.mod.update"),
            f"¿Descargar e instalar la versión {update_info.latest_version} de '{mod_name}'?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if confirm != QMessageBox.StandardButton.Yes:
            return

        try:
            keep_backup = False
            updater.update_mod(
                mod_name, current_version, Path(mods_folder), keep_backup=keep_backup
            )
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.mod.update"),
                f"Mod '{mod_name}' actualizado a v{update_info.latest_version}.",
            )
        except Exception as exc:
            logger.error("Error actualizando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.update"),
                f"Error actualizando mod: {exc}",
            )

    def _uninstall_mod(self) -> None:
        """Desinstala el mod seleccionado."""
        item = self.mods_list.currentItem()
        if not item:
            return

        mod_name = item.text()

        plugin = self._get_plugin()
        if plugin is None or not hasattr(plugin, "uninstall_mod"):
            QMessageBox.warning(
                self,
                translate("dialog.mod.uninstall"),
                "El plugin no soporta desinstalación.",
            )
            return

        try:
            plugin.uninstall_mod(mod_name)
            self.refresh_mods()
            QMessageBox.information(
                self,
                translate("dialog.mod.uninstall"),
                f"Mod desinstalado: {mod_name}",
            )
        except Exception as exc:
            logger.error("Error desinstalando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.uninstall"),
                f"Error desinstalando mod: {exc}",
            )

    def _rename_mod(self) -> None:
        """Renombra el mod seleccionado."""
        item = self.mods_list.currentItem()
        if not item:
            return

        current_name = item.text()
        mods_folder = self._get_mods_folder()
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
        except Exception as exc:
            logger.error("Error renombrando mod: %s", exc)
            QMessageBox.critical(
                self,
                translate("dialog.mod.rename"),
                f"Error renombrando mod: {exc}",
            )

    def refresh_mods(self) -> None:
        """Refresca la lista de mods instalados para el juego activo."""
        self.mods_list.clear()
        mods_folder = self._get_mods_folder()
        if not mods_folder:
            item = QListWidgetItem(
                translate("dialog.mod.no_folder_configured")
            )
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.mods_list.addItem(item)
            return
        try:
            plugin = self._get_plugin()
            if plugin is None:
                return
            mods = plugin.list_installed_mods()
            if not mods:
                item = QListWidgetItem(
                    translate("dialog.mod.no_mods_installed")
                )
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)
                self.mods_list.addItem(item)
                return
            for mod_path in mods:
                item = QListWidgetItem(mod_path.name)
                item.setData(Qt.ItemDataRole.UserRole, str(mod_path))
                self.mods_list.addItem(item)
        except Exception as exc:
            logger.error("Error listando mods: %s", exc)
            item = QListWidgetItem(f"Error al listar mods: {exc}")
            item.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.mods_list.addItem(item)
