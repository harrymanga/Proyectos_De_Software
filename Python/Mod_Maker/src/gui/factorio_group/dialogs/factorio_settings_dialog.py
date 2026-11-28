"""Diálogo de configuración específica de Factorio.

Permite configurar:
- Carpeta de mods
- Usuario y token de Factorio
- Modo de actualización (Cuenta de Factorio / re146.dev)
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from src.core.config import ConfigManager
from src.core.i18n import translate


class FactorioSettingsDialog(QDialog):
    """Diálogo de configuración específica de Factorio."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle(translate("dialog.factorio_settings.title"))
        self.setMinimumWidth(500)

        self.config = ConfigManager()
        self.mods_folder = self.config.get_factorio_mods_folder() or ""
        self.username = self.config.get_factorio_username() or ""
        self.token = self.config.get_factorio_token() or ""
        self.update_mode = self.config.get("factorio_account", "update_mode", "factorio_api")

        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # Carpeta de mods
        mods_layout = QHBoxLayout()
        mods_layout.addWidget(QLabel(translate("dialog.factorio_settings.mods_folder")))
        self.mods_folder_edit = QLineEdit()
        self.mods_folder_edit.setText(self.mods_folder)
        mods_layout.addWidget(self.mods_folder_edit)
        browse_btn = QPushButton(translate("dialog.factorio_settings.browse"))
        browse_btn.clicked.connect(self._browse_mods_folder)
        mods_layout.addWidget(browse_btn)
        layout.addLayout(mods_layout)

        # Credenciales de Factorio
        auth_layout = QHBoxLayout()
        auth_layout.addWidget(QLabel(translate("dialog.factorio_settings.username")))
        self.username_edit = QLineEdit()
        self.username_edit.setText(self.username)
        auth_layout.addWidget(self.username_edit)
        auth_layout.addWidget(QLabel(translate("dialog.factorio_settings.token")))
        self.token_edit = QLineEdit()
        self.token_edit.setText(self.token)
        self.token_edit.setEchoMode(QLineEdit.EchoMode.Password)
        auth_layout.addWidget(self.token_edit)
        layout.addLayout(auth_layout)

        # Modo de actualización
        update_layout = QHBoxLayout()
        update_layout.addWidget(QLabel(translate("dialog.factorio_settings.update_mode")))
        self.update_mode_combo = QComboBox()
        self.update_mode_combo.addItem(
            translate("dialog.factorio_settings.mode_factorio"), "factorio_api"
        )
        self.update_mode_combo.addItem(
            translate("dialog.factorio_settings.mode_re146"), "re146_dev"
        )
        current_index = 0 if self.update_mode == "factorio_api" else 1
        self.update_mode_combo.setCurrentIndex(current_index)
        update_layout.addWidget(self.update_mode_combo)
        layout.addLayout(update_layout)

        # Información sobre el modo de actualización
        self.mode_info_label = QLabel()
        self._update_mode_info()
        update_layout.addWidget(self.mode_info_label)
        self.update_mode_combo.currentIndexChanged.connect(self._on_mode_changed)
        layout.addLayout(update_layout)

        # Botones
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse_mods_folder(self) -> None:
        """Abre un diálogo para seleccionar la carpeta de mods."""
        folder = QFileDialog.getExistingDirectory(
            self,
            translate("dialog.factorio_settings.select_folder"),
            self.mods_folder or "",
        )
        if folder:
            self.mods_folder = folder
            self.mods_folder_edit.setText(folder)

    def _update_mode_info(self) -> None:
        """Actualiza el texto informativo sobre el modo de actualización."""
        if self.update_mode == "factorio_api":
            self.mode_info_label.setText(
                translate("dialog.factorio_settings.info_factorio_api")
            )
        else:
            self.mode_info_label.setText(
                translate("dialog.factorio_settings.info_re146")
            )

    def _on_mode_changed(self, index: int) -> None:
        """Maneja el cambio de modo de actualización."""
        self.update_mode = self.update_mode_combo.itemData(index)
        self._update_mode_info()

    def _accept(self) -> None:
        """Guarda la configuración y acepta el diálogo."""
        config = ConfigManager()
        config.set("games", "factorio", {"mods_folder": self.mods_folder_edit.text()})
        config.set("factorio_account", "username", self.username_edit.text())
        config.set("factorio_account", "token", self.token_edit.text())
        config.set("factorio_account", "update_mode", self.update_mode)

        self.accept()
