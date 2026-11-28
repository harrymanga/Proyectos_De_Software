"""Ventana principal de DiskManager (§58: menús base, hilos para I/O, temas, log, statusbar).

Flujo paso a paso (§YAGNI, §KISS):
1. El usuario selecciona una operación (clonar, crear imagen, restaurar, reparar).
2. Se muestran solo los parámetros que requiere esa operación.
3. El usuario confirma y ejecuta.
Esto evita mostrar parámetros irrelevantes y reduce errores de usuario.
"""
from pathlib import Path

from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from PyQt6.QtCore import QSettings, QThread, pyqtSignal, Qt
from PyQt6.QtGui import QAction, QColor
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from src.core.device import Disk, list_disks
from src.core.operations import DiskOperations
from src.core.safety import SafetyValidator
from src.i18n import I18n


# Identificadores de operación (en inglés, código)
OP_CLONE = "clone"
OP_CREATE_IMAGE = "create_image"
OP_RESTORE = "restore"
OP_REPAIR = "repair"


class ScanThread(QThread):
    """Hilo para escanear discos sin bloquear la UI."""

    finished = pyqtSignal(object)  # list[Disk]

    def run(self) -> None:
        disks = list_disks()
        self.finished.emit(disks)


class OperationThread(QThread):
    """Hilo para ejecutar operaciones de disco (dd, ntfsfix) sin bloquear la UI."""

    output = pyqtSignal(str)
    finished = pyqtSignal(bool, str)  # success, message

    def __init__(self, op_callable, *args, **kwargs) -> None:
        super().__init__()
        self._op_callable = op_callable
        self._args = args
        self._kwargs = kwargs

    def run(self) -> None:
        def on_output(line: str) -> None:
            self.output.emit(line)

        self._kwargs.setdefault("on_output", on_output)
        try:
            result = self._op_callable(*self._args, **self._kwargs)
            self.finished.emit(result.success, result.stdout or result.stderr)
        except Exception as exc:  # noqa: BLE001 — evitar que la GUI quede bloqueada
            self.finished.emit(False, str(exc))

    def cancel(self) -> None:
        """Cancela la operación en curso llamando a DiskOperations.cancel."""
        # DiskOperations.cancel se llama desde MainWindow._on_cancel


class MainWindow(QMainWindow):
    """Ventana principal de DiskManager con flujo paso a paso."""

    def __init__(self, i18n: I18n) -> None:
        super().__init__()
        self.i18n = i18n
        self.settings = QSettings("DiskManager", "DiskManager")
        self.disks: list[Disk] = []
        self.ops = DiskOperations()
        self.scan_thread: Optional[ScanThread] = None
        self.op_thread: Optional[OperationThread] = None
        self._cancelled = False

        # Referencias a los widgets de parámetros por operación
        self._param_widgets: dict[str, dict[str, QWidget]] = {}

        self.setWindowTitle(self.i18n.t("app.title"))
        self.resize(900, 700)

        self._build_ui()
        self._apply_theme()
        self._apply_language()
        self._refresh_disks()

    # ------------------------------------------------------------------ UI
    def _build_ui(self) -> None:
        central = QWidget()
        central.setObjectName("central")
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        # --- Menú ---
        self._build_menu()

        # --- Barra superior: tema e idioma ---
        top_bar = QHBoxLayout()
        self.theme_label = QLabel(self.i18n.t("theme.label"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems([self.i18n.t("theme.light"), self.i18n.t("theme.dark")])
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)

        self.lang_label = QLabel(self.i18n.t("language.label"))
        self.lang_combo = QComboBox()
        for code in self.i18n.available_languages():
            nombre = "Español" if code == "es" else "English"
            self.lang_combo.addItem(nombre, code)
        self.lang_combo.currentIndexChanged.connect(self._on_lang_changed)

        top_bar.addWidget(self.theme_label)
        top_bar.addWidget(self.theme_combo)
        top_bar.addStretch()
        top_bar.addWidget(self.lang_label)
        top_bar.addWidget(self.lang_combo)
        layout.addLayout(top_bar)

        # --- Panel de discos ---
        disks_group = QGroupBox(self.i18n.t("disks.title"))
        disks_group.setObjectName("disks_group")
        disks_layout = QVBoxLayout(disks_group)

        self.disk_table = QTableWidget(0, 6)
        self.disk_table.setHorizontalHeaderLabels([
            self.i18n.t("disks.disk"),
            self.i18n.t("disks.model"),
            self.i18n.t("disks.size"),
            self.i18n.t("disks.mount_point"),
            self.i18n.t("disks.type"),
            self.i18n.t("disks.system"),
        ])
        self.disk_table.horizontalHeader().setStretchLastSection(True)
        self.disk_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.disk_table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        disks_layout.addWidget(self.disk_table)

        self.btn_refresh = QPushButton(self.i18n.t("disks.refresh"))
        self.btn_refresh.setObjectName("btn_refresh")
        self.btn_refresh.clicked.connect(self._refresh_disks)
        disks_layout.addWidget(self.btn_refresh)

        layout.addWidget(disks_group)

        # --- Paso 1: Selección de operación ---
        op_group = QGroupBox(self.i18n.t("operations.select_title"))
        op_group.setObjectName("op_group")
        op_layout = QGridLayout(op_group)

        self.op_group_btn = QButtonGroup(self)
        self.op_group_btn.setExclusive(True)

        self.btn_op_clone = QRadioButton(self.i18n.t("operations.clone_disk"))
        self.btn_op_clone.setObjectName("op_clone")
        self.btn_op_clone.toggled.connect(lambda checked: self._on_operation_selected(OP_CLONE, checked))

        self.btn_op_create = QRadioButton(self.i18n.t("operations.create_image"))
        self.btn_op_create.setObjectName("op_create")
        self.btn_op_create.toggled.connect(lambda checked: self._on_operation_selected(OP_CREATE_IMAGE, checked))

        self.btn_op_restore = QRadioButton(self.i18n.t("operations.restore_image"))
        self.btn_op_restore.setObjectName("op_restore")
        self.btn_op_restore.toggled.connect(lambda checked: self._on_operation_selected(OP_RESTORE, checked))

        self.btn_op_repair = QRadioButton(self.i18n.t("operations.repair_disk"))
        self.btn_op_repair.setObjectName("op_repair")
        self.btn_op_repair.toggled.connect(lambda checked: self._on_operation_selected(OP_REPAIR, checked))

        self.op_group_btn.addButton(self.btn_op_clone)
        self.op_group_btn.addButton(self.btn_op_create)
        self.op_group_btn.addButton(self.btn_op_restore)
        self.op_group_btn.addButton(self.btn_op_repair)

        op_layout.addWidget(self.btn_op_clone, 0, 0)
        op_layout.addWidget(self.btn_op_create, 0, 1)
        op_layout.addWidget(self.btn_op_restore, 1, 0)
        op_layout.addWidget(self.btn_op_repair, 1, 1)

        layout.addWidget(op_group)

        # --- Paso 2: Parámetros (stacked widget, una página por operación) ---
        self.stack = QStackedWidget()

        # Página CLONE: origen, destino, block size, pv
        self.page_clone = self._build_param_page(
            op_id=OP_CLONE,
            title_key="operations.clone_params_title",
            include_source=True,
            include_dest=True,
            include_image=False,
            include_bs=True,
            include_pv=True,
        )
        self.stack.addWidget(self.page_clone)

        # Página CREATE IMAGE: origen, archivo imagen, block size, pv
        self.page_create = self._build_param_page(
            op_id=OP_CREATE_IMAGE,
            title_key="operations.create_params_title",
            include_source=True,
            include_dest=False,
            include_image=True,
            include_bs=True,
            include_pv=True,
            include_compress=True,
        )
        self.stack.addWidget(self.page_create)

        # Página RESTORE: archivo imagen, destino, block size, pv
        self.page_restore = self._build_param_page(
            op_id=OP_RESTORE,
            title_key="operations.restore_params_title",
            include_source=False,
            include_dest=True,
            include_image=True,
            include_bs=True,
            include_pv=True,
            include_decompress=True,
        )
        self.stack.addWidget(self.page_restore)

        # Página REPAIR: solo origen (partición)
        self.page_repair = self._build_param_page(
            op_id=OP_REPAIR,
            title_key="operations.repair_params_title",
            include_source=True,
            include_dest=False,
            include_image=False,
            include_bs=False,
            include_pv=False,
        )
        self.stack.addWidget(self.page_repair)

        layout.addWidget(self.stack)

        # --- Botones de acción (atrás / ejecutar / cancelar) ---
        action_bar = QHBoxLayout()

        self.btn_back = QPushButton(self.i18n.t("actions.back"))
        self.btn_back.setObjectName("btn_back")
        self.btn_back.clicked.connect(self._go_back)
        self.btn_back.setEnabled(False)

        self.btn_execute = QPushButton(self.i18n.t("actions.execute"))
        self.btn_execute.setObjectName("btn_execute")
        self.btn_execute.clicked.connect(self._on_execute)
        self.btn_execute.setEnabled(False)

        self.btn_cancel = QPushButton(self.i18n.t("actions.cancel"))
        self.btn_cancel.setObjectName("btn_cancel")
        self.btn_cancel.clicked.connect(self._on_cancel)
        self.btn_cancel.setEnabled(False)

        action_bar.addWidget(self.btn_back)
        action_bar.addStretch()
        action_bar.addWidget(self.btn_execute)
        action_bar.addWidget(self.btn_cancel)

        layout.addLayout(action_bar)

        # --- Log y barra de estado ---
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumHeight(150)
        layout.addWidget(self.log)

        self.status_label = QLabel(self.i18n.t("status.ready"))
        self.statusBar().addWidget(self.status_label)

    def _build_param_page(
        self,
        op_id: str,
        title_key: str,
        include_source: bool,
        include_dest: bool,
        include_image: bool,
        include_bs: bool,
        include_pv: bool = False,
        include_temp_file: bool = False,
        include_compress: bool = False,
        include_decompress: bool = False,
    ) -> QWidget:
        """Construye una página de parámetros para el stacked widget."""
        page = QWidget()
        page.setObjectName("param_page")
        layout = QVBoxLayout(page)

        title = QLabel(self.i18n.t(title_key))
        title.setStyleSheet("font-weight: bold; font-size: 14px;")
        layout.addWidget(title)

        grid = QGridLayout()
        widgets: dict[str, QWidget] = {}

        row = 0

        if include_source:
            lbl = QLabel(self.i18n.t("actions.source"))
            combo = QComboBox()
            combo.setObjectName("source_combo")
            combo.setEnabled(False)
            grid.addWidget(lbl, row, 0)
            grid.addWidget(combo, row, 1)
            widgets["source_label"] = lbl
            widgets["source_combo"] = combo
            row += 1

        if include_image:
            lbl = QLabel(self.i18n.t("actions.image_file"))
            hbox = QHBoxLayout()
            edit = QLineEdit()
            edit.setPlaceholderText(self.i18n.t("dialogs.image_file_placeholder"))
            btn_browse = QPushButton("...")
            btn_browse.setFixedWidth(30)
            btn_browse.clicked.connect(self._browse_image)
            hbox.addWidget(edit)
            hbox.addWidget(btn_browse)
            grid.addWidget(lbl, row, 0)
            grid.addLayout(hbox, row, 1)
            widgets["image_label"] = lbl
            widgets["image_edit"] = edit
            row += 1

        if include_dest:
            lbl = QLabel(self.i18n.t("actions.destination"))
            combo = QComboBox()
            combo.setObjectName("dest_combo")
            combo.setEnabled(False)
            grid.addWidget(lbl, row, 0)
            grid.addWidget(combo, row, 1)
            widgets["dest_label"] = lbl
            widgets["dest_combo"] = combo
            row += 1

        if include_bs:
            lbl = QLabel(self.i18n.t("actions.block_size"))
            combo = QComboBox()
            combo.setObjectName("bs_combo")
            combo.addItems([
                "512 bytes",
                "4K (4096)",
                "16K (16384)",
                "64K (65536)",
                "256K (262144)",
                "512K (524288)",
                "1M (1048576)",
                "4M (4194304)",
                "8M (8388608)",
                "16M (16777216)",
            ])
            combo.setCurrentText("4M (4194304)")
            grid.addWidget(lbl, row, 0)
            grid.addWidget(combo, row, 1)
            widgets["bs_label"] = lbl
            widgets["bs_combo"] = combo
            row += 1

        if include_pv:
            cb = QComboBox()
            cb.setObjectName("pv_cb")
            cb.addItems([
                self.i18n.t("progress.none"),
                self.i18n.t("progress.dd"),
                self.i18n.t("progress.pv"),
            ])
            cb.setCurrentText(self.i18n.t("progress.dd"))
            grid.addWidget(QLabel(self.i18n.t("actions.progress")), row, 0)
            grid.addWidget(cb, row, 1)
            widgets["pv_label"] = QLabel(self.i18n.t("actions.progress"))
            widgets["pv_cb"] = cb
        if include_temp_file:
            cb_tmp = QCheckBox(self.i18n.t("actions.temp_file"))
            cb_tmp.setObjectName("temp_file_cb")
            grid.addWidget(cb_tmp, row, 0)
            widgets["temp_file_cb"] = cb_tmp
            row += 1

        if include_compress:
            cb_comp = QCheckBox(self.i18n.t("actions.compress"))
            cb_comp.setObjectName("compress_cb")
            grid.addWidget(cb_comp, row, 0)
            widgets["compress_cb"] = cb_comp
        if include_decompress:
            cb_dec = QCheckBox(self.i18n.t("actions.decompress"))
            cb_dec.setObjectName("decompress_cb")
            grid.addWidget(cb_dec, row, 0)
            widgets["decompress_cb"] = cb_dec
            row += 1



        layout.addLayout(grid)
        layout.addStretch()

        self._param_widgets[op_id] = widgets
        return page

    # ------------------------------------------------------------------ Menú
    def _build_menu(self) -> None:
        menubar = self.menuBar()

        m_file = menubar.addMenu(self.i18n.t("menu.file"))
        act_exit = QAction(self.i18n.t("menu.exit"), self)
        act_exit.triggered.connect(self.close)
        m_file.addAction(act_exit)

        m_tools = menubar.addMenu(self.i18n.t("menu.tools"))
        act_refresh = QAction(self.i18n.t("menu.refresh_disks"), self)
        act_refresh.triggered.connect(self._refresh_disks)
        m_tools.addAction(act_refresh)

        m_help = menubar.addMenu(self.i18n.t("menu.help"))
        act_about = QAction(self.i18n.t("menu.about"), self)
        act_about.triggered.connect(self._show_about)
        m_help.addAction(act_about)

    # ------------------------------------------------------------------ Temas / Idioma
    def _apply_theme(self) -> None:
        theme = self.settings.value("theme", "light")
        qss_path = Path(__file__).resolve().parent / "styles" / f"{theme}.qss"
        if qss_path.exists():
            qss = qss_path.read_text(encoding="utf-8")
            QApplication.instance().setStyleSheet(qss)
        idx = 0 if theme == "light" else 1
        self.theme_combo.blockSignals(True)
        self.theme_combo.setCurrentIndex(idx)
        self.theme_combo.blockSignals(False)

    def _on_theme_changed(self, index: int) -> None:
        theme = "light" if index == 0 else "dark"
        self.settings.setValue("theme", theme)
        self._apply_theme()

    def _apply_language(self) -> None:
        lang = self.settings.value("language", "es")
        self.i18n.set_language(lang)
        self._retranslate_ui()
        idx = self.lang_combo.findData(lang)
        if idx >= 0:
            self.lang_combo.blockSignals(True)
            self.lang_combo.setCurrentIndex(idx)
            self.lang_combo.blockSignals(False)

    def _on_lang_changed(self, index: int) -> None:
        code = self.lang_combo.itemData(index)
        if code:
            self.settings.setValue("language", code)
            self._apply_language()

    def _retranslate_ui(self) -> None:
        """Actualiza todos los textos de la UI al idioma actual."""
        self.setWindowTitle(self.i18n.t("app.title"))
        self.theme_label.setText(self.i18n.t("theme.label"))
        self.lang_label.setText(self.i18n.t("language.label"))

        self.theme_combo.blockSignals(True)
        self.theme_combo.clear()
        self.theme_combo.addItems([
            self.i18n.t("theme.light"),
            self.i18n.t("theme.dark"),
        ])
        theme = self.settings.value("theme", "light")
        self.theme_combo.setCurrentIndex(0 if theme == "light" else 1)
        self.theme_combo.blockSignals(False)

        self.menuBar().clear()
        self._build_menu()

        op_group = self.findChild(QGroupBox, "op_group")
        if op_group is not None:
            op_group.setTitle(self.i18n.t("operations.select_title"))
        disks_group = self.findChild(QGroupBox, "disks_group")
        if disks_group is not None:
            disks_group.setTitle(self.i18n.t("disks.title"))

        self.btn_op_clone.setText(self.i18n.t("operations.clone_disk"))
        self.btn_op_create.setText(self.i18n.t("operations.create_image"))
        self.btn_op_restore.setText(self.i18n.t("operations.restore_image"))
        self.btn_op_repair.setText(self.i18n.t("operations.repair_disk"))

        self.btn_back.setText(self.i18n.t("actions.back"))
        self.btn_execute.setText(self.i18n.t("actions.execute"))
        self.btn_cancel.setText(self.i18n.t("actions.cancel"))

        self.btn_refresh.setText(self.i18n.t("disks.refresh"))

        self.status_label.setText(self.i18n.t("status.ready"))

        headers = [
            self.i18n.t("disks.disk"),
            self.i18n.t("disks.model"),
            self.i18n.t("disks.size"),
            self.i18n.t("disks.mount_point"),
            self.i18n.t("disks.type"),
            self.i18n.t("disks.system"),
        ]
        self.disk_table.setHorizontalHeaderLabels(headers)

    # ------------------------------------------------------------------ Discos
    def _refresh_disks(self) -> None:
        self.status_label.setText(self.i18n.t("status.operating"))
        self.btn_refresh.setEnabled(False)

        self.scan_thread = ScanThread()
        self.scan_thread.finished.connect(self._on_disks_scanned)
        self.scan_thread.start()

    def _on_disks_scanned(self, disks: list[Disk]) -> None:
        self.disks = disks
        self.disk_table.setRowCount(0)

        # Llenar combos de cada página
        self._fill_page_combos(OP_CLONE, include_source=True, include_dest=True)
        self._fill_page_combos(OP_CREATE_IMAGE, include_source=True, include_dest=False)
        self._fill_page_combos(OP_RESTORE, include_source=False, include_dest=True)
        self._fill_page_combos(OP_REPAIR, include_source=True, include_dest=False)

        for disk in disks:
            row = self.disk_table.rowCount()
            self.disk_table.insertRow(row)
            sistema_txt = self.i18n.t("disks.system") if disk.is_system else ""
            mount = disk.partitions[0].mountpoint if disk.partitions else self.i18n.t("disks.not_mounted")
            items = [
                disk.path,
                disk.model,
                disk.size,
                mount,
                self.i18n.t("disks.type"),
                sistema_txt,
            ]
            for col, text in enumerate(items):
                item = QTableWidgetItem(text)
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                self.disk_table.setItem(row, col, item)
                if disk.is_system:
                    item.setBackground(QColor("#ffcccc"))

        if self.disk_table.rowCount() > 0:
            self.disk_table.selectRow(0)

        self.status_label.setText(self.i18n.t("status.ready"))
        self.btn_refresh.setEnabled(True)

        if not disks:
            QMessageBox.information(
                self,
                self.i18n.t("disks.title"),
                self.i18n.t("disks.none"),
            )

    def _fill_page_combos(self, op_id: str, include_source: bool, include_dest: bool) -> None:
        """Llena los combos source y dest de una página con los discos detectados."""
        widgets = self._param_widgets.get(op_id, {})

        if include_source and "source_combo" in widgets:
            cb = widgets["source_combo"]
            cb.clear()
            self._populate_combo(cb)

        if include_dest and "dest_combo" in widgets:
            cb = widgets["dest_combo"]
            cb.clear()
            self._populate_combo(cb)

    def _populate_combo(self, combo: QComboBox) -> None:
        """Añade todos los discos y particiones a un combo."""
        for disk in self.disks:
            label_disk = f"{disk.path} ({disk.model})"
            combo.addItem(label_disk, disk.path)
            for part in disk.partitions:
                label_part = f"{part.path} ({part.size}, {part.fstype or '?'})"
                combo.addItem(label_part, part.path)

    # ------------------------------------------------------------------ Operación
    def _on_operation_selected(self, op: str, checked: bool) -> None:
        if not checked:
            return
        self.selected_operation = op
        self.btn_execute.setEnabled(True)
        self.btn_back.setEnabled(True)
        self.stack.setCurrentWidget(self._page_for_op(op))
        # Habilitar los combos de la página activa según la operación
        widgets = self._param_widgets.get(op, {})
        if "source_combo" in widgets:
            widgets["source_combo"].setEnabled(True)
        if "dest_combo" in widgets:
            widgets["dest_combo"].setEnabled(True)
        if "image_edit" in widgets:
            widgets["image_edit"].setEnabled(True)
        if "bs_combo" in widgets:
            widgets["bs_combo"].setEnabled(True)
        self.status_label.setText(self.i18n.t("status.ready"))

    def _page_for_op(self, op: str) -> QWidget:
        mapping = {
            OP_CLONE: self.page_clone,
            OP_CREATE_IMAGE: self.page_create,
            OP_RESTORE: self.page_restore,
            OP_REPAIR: self.page_repair,
        }
        return mapping[op]

    def _go_back(self) -> None:
        self.selected_operation = None
        self.btn_execute.setEnabled(False)
        self.btn_back.setEnabled(False)
        self.op_group_btn.setExclusive(False)
        self.btn_op_clone.setChecked(False)
        self.btn_op_create.setChecked(False)
        self.btn_op_restore.setChecked(False)
        self.btn_op_repair.setChecked(False)
        self.op_group_btn.setExclusive(True)
        self.stack.setCurrentWidget(self.page_clone)
        self.status_label.setText(self.i18n.t("status.ready"))

    def _browse_image(self) -> None:
        path, _ = QFileDialog.getSaveFileName(
            self,
            self.i18n.t("dialogs.save_image"),
            "",
            "Imagen (*.img *.iso);;Todos (*)",
        )
        if path:
            active = self.stack.currentWidget()
            if active is not None:
                for edit in active.findChildren(QLineEdit):
                    edit.setText(path)
                    break

    # ------------------------------------------------------------------ Valores seleccionados
    def _selected_source(self) -> str:
        widgets = self._param_widgets.get(self.selected_operation, {})
        cb = widgets.get("source_combo")
        if cb is not None:
            return cb.currentData() or ""
        return ""

    def _selected_destination(self) -> str:
        widgets = self._param_widgets.get(self.selected_operation, {})
        cb = widgets.get("dest_combo")
        if cb is not None:
            return cb.currentData() or ""
        return ""

    def _selected_image(self) -> str:
        widgets = self._param_widgets.get(self.selected_operation, {})
        edit = widgets.get("image_edit")
        if edit is not None:
            return edit.text().strip()
        return ""

    def _block_size(self) -> str:
        widgets = self._param_widgets.get(self.selected_operation, {})
        combo = widgets.get("bs_combo")
        if combo is not None:
            text = combo.currentText()
            if "(" in text and ")" in text:
                return text.split("(")[1].split(")")[0]
            return text
        return "4194304"

    def _progress_mode(self) -> str:
        widgets = self._param_widgets.get(self.selected_operation, {})
        combo = widgets.get("pv_cb")
        if combo is not None:
            text = combo.currentText()
            if text == self.i18n.t("progress.none"):
                return "none"
            if text == self.i18n.t("progress.pv"):
                return "pv"
            return "dd"
        return "none"

    def _temp_file(self) -> bool:
        widgets = self._param_widgets.get(self.selected_operation, {})
        cb = widgets.get("temp_file_cb")
        if cb is not None:
            return cb.isChecked()
        return False

    def _compress(self) -> bool:
        widgets = self._param_widgets.get(self.selected_operation, {})
        cb = widgets.get("compress_cb")
        if cb is not None:
            return cb.isChecked()

    def _decompress(self) -> bool:
        widgets = self._param_widgets.get(self.selected_operation, {})
        cb = widgets.get("decompress_cb")
        if cb is not None:
            return cb.isChecked()
        return False

    # ------------------------------------------------------------------ Ejecución

    def _set_busy(self, busy: bool) -> None:
        self.btn_execute.setEnabled(not busy)
        self.btn_cancel.setEnabled(busy)
        self.btn_back.setEnabled(not busy)
        self.btn_op_clone.setEnabled(not busy)
        self.btn_op_create.setEnabled(not busy)
        self.btn_op_restore.setEnabled(not busy)
        self.btn_op_repair.setEnabled(not busy)
        self.btn_refresh.setEnabled(not busy)

    def _log(self, text: str) -> None:
        self.log.append(text)

    def _on_execute(self) -> None:
        if not self.selected_operation:
            QMessageBox.warning(self, self.i18n.t("messages.error"), self.i18n.t("messages.error_select_operation"))
            return

        op = self.selected_operation

        if op == OP_CLONE:
            src = self._selected_source()
            dst = self._selected_destination()
            if not src or not dst:
                QMessageBox.warning(self, self.i18n.t("messages.error"), self.i18n.t("messages.error_no_source_dest"))
                return
            validator = SafetyValidator(self.disks)
            result = validator.validate_write(src, dst)
            if not result.safe:
                QMessageBox.warning(self, self.i18n.t("messages.confirm_title"), result.reason)
                return
            confirm = QMessageBox.question(
                self,
                self.i18n.t("messages.confirm_title"),
                validator.confirm_message(dst),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return
            self._start_operation(self.ops.clone_device, src, dst, self._block_size(), progress_mode=self._progress_mode(), temp_file=self._temp_file())

        elif op == OP_CREATE_IMAGE:
            src = self._selected_source()
            img = self._selected_image()
            if not src or not img:
                QMessageBox.warning(self, self.i18n.t("messages.error"), self.i18n.t("messages.error_no_source_image"))
                return
            validator = SafetyValidator(self.disks)
            result = validator.validate_write(src, img)
            if not result.safe:
                QMessageBox.warning(self, self.i18n.t("messages.confirm_title"), result.reason)
                return
            self._start_operation(self.ops.create_image, src, img, self._block_size(), progress_mode=self._progress_mode(), compress=self._compress(), temp_file=self._temp_file())

        elif op == OP_RESTORE:
            img = self._selected_image()
            dst = self._selected_destination()
            if not img or not dst:
                QMessageBox.warning(self, self.i18n.t("messages.error"), self.i18n.t("messages.error_no_image_dest"))
                return
            validator = SafetyValidator(self.disks)
            result = validator.validate_write(img, dst)
            if not result.safe:
                QMessageBox.warning(self, self.i18n.t("messages.confirm_title"), result.reason)
                return
            confirm = QMessageBox.question(
                self,
                self.i18n.t("messages.confirm_title"),
                validator.confirm_message(dst),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return
            self._start_operation(self.ops.restore_image, img, dst, self._block_size(), progress_mode=self._progress_mode(), decompress=self._decompress(), temp_file=self._temp_file())

        elif op == OP_REPAIR:
            src = self._selected_source()
            if not src:
                QMessageBox.warning(self, self.i18n.t("messages.error"), self.i18n.t("messages.error_select_partition"))
                return
            if not any(p.path == src for d in self.disks for p in d.partitions):
                QMessageBox.warning(self, self.i18n.t("messages.error"), self.i18n.t("messages.error_not_partition"))
                return
            validator = SafetyValidator(self.disks)
            result = validator.validate_repair(src)
            if not result.safe:
                QMessageBox.warning(self, self.i18n.t("messages.confirm_title"), result.reason)
                return
            confirm = QMessageBox.question(
                self,
                self.i18n.t("messages.confirm_title"),
                validator.confirm_message(src),
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if confirm != QMessageBox.StandardButton.Yes:
                return
            self._start_operation(self.ops.repair_partition, src)

    def _start_operation(self, op_callable, *args, **kwargs) -> None:
        if self.op_thread is not None and self.op_thread.isRunning():
            QMessageBox.warning(self, self.i18n.t("messages.operation_running"),
                                self.i18n.t("messages.operation_running"))
            return
        self._set_busy(True)
        self.log.clear()
        self.status_label.setText(self.i18n.t("status.operating"))

        self.op_thread = OperationThread(op_callable, *args, **kwargs)
        self.op_thread.output.connect(self._log)
        self.op_thread.finished.connect(self._on_operation_finished)
        self.op_thread.start()

    def _on_cancel(self) -> None:
        if self.ops is not None:
            self.ops.cancel()
        self._cancelled = True
        if self.op_thread is not None:
            self._set_busy(False)
            self.op_thread = None
            self._log(self.i18n.t("status.cancelled"))
    def _on_operation_finished(self, success: bool, message: str) -> None:
        self._set_busy(False)
        if self._cancelled:
            self.status_label.setText(self.i18n.t("status.cancelled"))
            QMessageBox.information(self, self.i18n.t("messages.cancelled_title"),
                                    self.i18n.t("messages.cancelled"))
            self._cancelled = False
        elif success:
            self.status_label.setText(self.i18n.t("status.operation_completed"))
            QMessageBox.information(self, self.i18n.t("messages.success"), message)
        else:
            self.status_label.setText(self.i18n.t("status.error"))
            QMessageBox.critical(self, self.i18n.t("status.error"), message)
        self.op_thread = None

    def _show_about(self) -> None:
        QMessageBox.about(self, self.i18n.t("about.title"), self.i18n.t("about.text"))
