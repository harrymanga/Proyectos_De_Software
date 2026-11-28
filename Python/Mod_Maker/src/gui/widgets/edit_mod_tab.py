"""Pestaña de edición de mod para la GUI de Mod_Maker.

Permite editar archivos dentro de un mod extraído, reconstruirlo y
gestionar su contenido desde la ventana principal.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import Signal
from PySide6.QtWidgets import QLabel, QMessageBox, QPushButton, QVBoxLayout, QWidget

from src.cli.helpers import print_error, print_info
from src.core.i18n import translate
from src.core.logger import get_logger

logger = get_logger(__name__)


class EditModTab(QWidget):
    """Pestaña para editar un mod de Factorio extraído.

    Emite `mod_rebuilt` cuando el mod se reconstruye y `tab_closed`
    cuando se solicita cerrar la pestaña.
    """

    mod_rebuilt: Signal = Signal(str)
    tab_closed: Signal = Signal()

    def __init__(
        self,
        plugin: object,
        mod_path: Path,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.plugin: object = plugin
        self.mod_path: Path = Path(mod_path).resolve()
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        info_label = QLabel(
            translate("factorio.edit_mod_tab.info", path=str(self.mod_path))
        )
        layout.addWidget(info_label)

        rebuild_btn = QPushButton(translate("factorio.edit_mod_tab.rebuild"))
        rebuild_btn.clicked.connect(self._rebuild_mod)
        layout.addWidget(rebuild_btn)

        close_btn = QPushButton(translate("factorio.edit_mod_tab.close"))
        close_btn.clicked.connect(self._emit_tab_closed)
        layout.addWidget(close_btn)

        self.setLayout(layout)

    def _rebuild_mod(self) -> None:
        """Reconstruye el mod desde la carpeta editada."""
        try:
            output_path = self.mod_path.parent / f"{self.mod_path.name}.zip"
            from src.core.mod_packager import build_mod_zip

            build_mod_zip(self.mod_path, output_path)
            print_info(f"Mod reconstruido en: {output_path}")
            self.mod_rebuilt.emit(str(output_path))
        except Exception as exc:  # pragma: no cover - defensivo
            print_error(f"Error reconstruyendo mod: {exc}")
            QMessageBox.critical(
                self,
                translate("factorio.edit_mod_tab.error_title"),
                str(exc),
            )

    def _emit_tab_closed(self) -> None:
        self.tab_closed.emit()
