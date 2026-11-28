"""Panel de operaciones de mod genérico para la GUI de Mod_Maker.

Permite crear, extraer, reconstruir, instalar, desinstalar mods de cualquier
juego soportado mediante plugins, todo dentro de una pestaña integrada
de la ventana principal (tipo VS Code).

Es genérico: funciona con cualquier juego registrado en el PluginSystem.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.i18n import translate
from src.core.logger import get_logger
from src.core.plugin_system import PluginSystem

logger = get_logger(__name__)


class ModOperationsPanel(QWidget):
    """Panel para gestionar mods de cualquier juego: crear, extraer, reconstruir,
    instalar, desinstalar, configurar ruta, crear items, tweaks, sprite sheets
    y exportar mods.

    Se usa como pestaña dentro de la ventana principal, al estilo de un IDE.
    Funciona con cualquier plugin de juego registrado en el PluginSystem.
    """

    mod_created = Signal(str)
    mod_extracted = Signal(str)
    mod_rebuilt = Signal(str)
    mod_installed = Signal(str)
    mod_uninstalled = Signal(str)
    # Señal genérica: emite el nombre de la operación solicitada para que
    # MainWindow cree una pestaña con el contenido correspondiente.
    op_requested = Signal(str)

    def __init__(
        self,
        plugin_system: PluginSystem,
        game_id: str,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.plugin_system = plugin_system
        self.game_id = game_id
        self.plugin: Any = None
        self._load_plugin()
        self.mod_name: str = "MyMod"
        self.current_mod_dir: Path | None = None
        self._setup_ui()

    def _load_plugin(self) -> None:
        """Carga el plugin del juego activo."""
        self.plugin = self.plugin_system.get_plugin(self.game_id)

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # Título
        self.info_label = QLabel(translate("mod_operations_panel.title"))
        self.info_label.setStyleSheet("color: #ffaa00; font-style: italic;")
        layout.addWidget(self.info_label)

        # Botones de acción (fila 1)
        btn_layout1 = QHBoxLayout()
        btn_layout1.setContentsMargins(0, 0, 0, 0)
        btn_layout1.setSpacing(5)

        self.create_mod_btn = QPushButton(translate("menu.mods.create"))
        self.create_mod_btn.clicked.connect(lambda: self.op_requested.emit("create_mod"))
        btn_layout1.addWidget(self.create_mod_btn)

        self.extract_mod_btn = QPushButton(translate("dialog.extract_mod.title"))
        self.extract_mod_btn.clicked.connect(lambda: self.op_requested.emit("extract_mod"))
        btn_layout1.addWidget(self.extract_mod_btn)

        self.rebuild_mod_btn = QPushButton(translate("dialog.rebuild_mod.build"))
        self.rebuild_mod_btn.clicked.connect(lambda: self.op_requested.emit("rebuild_mod"))
        btn_layout1.addWidget(self.rebuild_mod_btn)

        btn_layout1.addStretch()
        layout.addLayout(btn_layout1)

        # Botones de acción (fila 2)
        btn_layout2 = QHBoxLayout()
        btn_layout2.setContentsMargins(0, 0, 0, 0)
        btn_layout2.setSpacing(5)

        self.config_path_btn = QPushButton(
            translate("dialog.manager.configure_path")
        )
        self.config_path_btn.clicked.connect(self._configure_mods_path)
        btn_layout2.addWidget(self.config_path_btn)

        self.config_account_btn = QPushButton(
            translate("dialog.account.title")
        )
        self.config_account_btn.clicked.connect(lambda: self.op_requested.emit("settings_mod"))
        btn_layout2.addWidget(self.config_account_btn)

        self.new_item_btn = QPushButton(translate("menu.mods.new_item"))
        self.new_item_btn.clicked.connect(lambda: self.op_requested.emit("new_item"))
        btn_layout2.addWidget(self.new_item_btn)

        self.tweaks_btn = QPushButton(translate("menu.mods.tweaks"))
        self.tweaks_btn.clicked.connect(lambda: self.op_requested.emit("tweaks"))
        btn_layout2.addWidget(self.tweaks_btn)

        self.sprite_btn = QPushButton(translate("menu.mods.sprite_sheet"))
        self.sprite_btn.clicked.connect(lambda: self.op_requested.emit("sprite_sheet"))
        btn_layout2.addWidget(self.sprite_btn)

        self.export_btn = QPushButton(translate("menu.mods.export_zip"))
        self.export_btn.clicked.connect(lambda: self.op_requested.emit("export_mod"))
        btn_layout2.addWidget(self.export_btn)

        btn_layout2.addStretch()
        layout.addLayout(btn_layout2)

        # Botones de depuración (fila 3)
        btn_layout3 = QHBoxLayout()
        btn_layout3.setContentsMargins(0, 0, 0, 0)
        btn_layout3.setSpacing(5)

        self.debug_btn = QPushButton(translate("menu.mods.lua_editor"))
        self.debug_btn.clicked.connect(lambda: self.op_requested.emit("debug_mod"))
        btn_layout3.addWidget(self.debug_btn)

        btn_layout3.addStretch()
        layout.addLayout(btn_layout3)

        layout.addStretch()

    def _configure_mods_path(self) -> None:
        """Abre el diálogo para configurar la carpeta de mods."""
        from src.gui.dialogs.game_path_dialog import GamePathDialog

        current = self.plugin_system.get_game_folder(self.game_id)
        dialog = GamePathDialog(self.game_id, current, self)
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
                        translate("dialog.manager.error_install"),
                        f"No se pudo configurar la ruta: {exc}",
                    )

    def _create_mod(self) -> None:
        """Crea un nuevo mod para el juego activo."""
        self.op_requested.emit("create_mod")

    def _extract_mod(self) -> None:
        """Extrae un mod para el juego activo."""
        self.op_requested.emit("extract_mod")

    def _rebuild_mod(self) -> None:
        """Reconstruye un mod para el juego activo."""
        self.op_requested.emit("rebuild_mod")

    def _install_mod(self) -> None:
        """Instala un mod para el juego activo."""
        self.op_requested.emit("install_mod")

    def _uninstall_mod(self) -> None:
        """Desinstala un mod para el juego activo."""
        self.op_requested.emit("uninstall_mod")

    def _new_item(self) -> None:
        """Crea un nuevo item en el mod actual."""
        self.op_requested.emit("new_item")

    def _tweaks(self) -> None:
        """Abre el diálogo de tweaks."""
        self.op_requested.emit("tweaks")

    def _sprite_sheet(self) -> None:
        """Abre el diálogo de sprite sheet."""
        self.op_requested.emit("sprite_sheet")

    def _export_mod(self) -> None:
        """Exporta el mod actual."""
        self.op_requested.emit("export_mod")

    def _debug_mod(self) -> None:
        """Abre el diálogo de depuración."""
        self.op_requested.emit("debug_mod")

    def create_op_tab(self, operation_name: str) -> QWidget | None:
        """Crea el widget de pestaña para una operación dada.

        Por defecto devuelve None; los paneles de juegos concretos pueden
        sobrescribir este método para proporcionar pestañas específicas.
        """
        return None

    def refresh_mods(self) -> None:
        """Refresca la lista de mods instalados."""
