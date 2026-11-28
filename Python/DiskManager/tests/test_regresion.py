"""Tests de regresión para fallas de seguridad corregidas en DiskManager.

Cubre:
- CAND-01: inyección de shell en operaciones de disco (clone/create/restore).
- CAND-02: reparación de partición requiere validación y confirmación.
- CAND-03: OperationThread emite finished incluso si la operación falla (no bloquea la GUI).
"""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PyQt6.QtWidgets import QApplication, QMessageBox  # noqa: E402

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
LANG_DIR = SRC_DIR / "lang"

from src.core.device import Disk, Partition  # noqa: E402
from src.core.operations import DiskOperations, OperationResult  # noqa: E402
from src.core.safety import SafetyValidator, SafetyResult  # noqa: E402
from src.gui.main_window import MainWindow, OP_REPAIR  # noqa: E402
from src.i18n import I18n  # noqa: E402


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_disk(name, path, is_system, mountpoint=None):
    return Disk(
        name=name,
        path=path,
        size="100G",
        model="Model X",
        is_system=is_system,
        partitions=[
            Partition(name=f"{name}1", path=f"{path}1", size="50G", mountpoint=mountpoint, fstype="ntfs")
        ],
    )


def _captured_run_privileged(monkeypatch):
    """Mockea DiskOperations._run_privileged y devuelve el dict de captura."""
    captured = {}

    def fake_run_privileged(self, cmd_parts, on_output=None, shell=False):
        captured["cmd_parts"] = cmd_parts
        captured["shell"] = shell
        return OperationResult(
            success=True, returncode=0, stdout="", stderr="", command=" ".join(cmd_parts)
        )

    monkeypatch.setattr(DiskOperations, "_run_privileged", fake_run_privileged)
    return captured


# ---------------------------------------------------------------------------
# CAND-01 — inyección de shell en operaciones de disco
# ---------------------------------------------------------------------------

def test_no_shell_injection_in_clone(monkeypatch):
    """clone_device no interpola rutas en una cadena de shell."""
    captured = _captured_run_privileged(monkeypatch)
    ops = DiskOperations()
    ops.clone_device(
        source="/dev/sdb; rm -rf /",
        destination="/dev/sdc && echo pwned",
        block_size="4M; $(whoami)",
    )

    args = captured["cmd_parts"]
    assert isinstance(args, list)
    assert captured["shell"] is False
    assert "bash" not in args
    for arg in args:
        assert ";" not in arg
        assert "$(" not in arg
        assert "`" not in arg


def test_no_shell_injection_in_create_image(monkeypatch):
    """create_image no interpola la ruta de imagen en una cadena de shell."""
    captured = _captured_run_privileged(monkeypatch)
    ops = DiskOperations()
    ops.create_image(
        source="/dev/sdb",
        image_path="/tmp/foo.img; rm -rf /etc",
        block_size="4M",
    )

    args = captured["cmd_parts"]
    assert captured["shell"] is False
    assert "bash" not in args
    for arg in args:
        assert ";" not in arg


def test_no_shell_injection_in_restore_image(monkeypatch):
    """restore_image no interpola rutas en una cadena de shell."""
    captured = _captured_run_privileged(monkeypatch)
    ops = DiskOperations()
    ops.restore_image(
        image_path="/tmp/foo.img $(rm -rf /)",
        destination="/dev/sdc; echo pwned",
        block_size="4M",
    )

    args = captured["cmd_parts"]
    assert captured["shell"] is False
    assert "bash" not in args
    for arg in args:
        assert ";" not in arg
        assert "$(" not in arg


# ---------------------------------------------------------------------------
# CAND-02 — reparación de partición requiere validación y confirmación
# ---------------------------------------------------------------------------

def test_validate_repair_rejects_system_disk(monkeypatch):
    """validate_repair rechaza una partición del disco del sistema."""
    monkeypatch.setattr("src.core.safety.is_mounted", lambda p: False)
    system_disk = _make_disk("sda", "/dev/sda", is_system=True)
    validator = SafetyValidator([system_disk])
    result = validator.validate_repair("/dev/sda1")
    assert result.safe is False
    assert "sistema" in result.reason.lower()


def test_validate_repair_rejects_mounted_partition(monkeypatch):
    """validate_repair rechaza una partición montada."""
    monkeypatch.setattr("src.core.safety.is_mounted", lambda p: True)
    data_disk = _make_disk("sdb", "/dev/sdb", is_system=False)
    validator = SafetyValidator([data_disk])
    result = validator.validate_repair("/dev/sdb1")
    assert result.safe is False
    assert "montada" in result.reason.lower()


def test_validate_repair_accepts_safe_partition(monkeypatch):
    """validate_repair acepta una partición no-sistema y no montada."""
    monkeypatch.setattr("src.core.safety.is_mounted", lambda p: False)
    data_disk = _make_disk("sdc", "/dev/sdc", is_system=False)
    validator = SafetyValidator([data_disk])
    result = validator.validate_repair("/dev/sdc1")
    assert result.safe is True


def test_repair_requires_confirmation(monkeypatch):
    """Al ejecutar 'Reparar disco', QMessageBox.question debe mostrarse y respetarse.

    No instanciamos MainWindow real (evita QMainWindow/ScanThread/display).
    Usamos un doble que expone solo los atributos usados por _on_execute.
    """
    i18n = MagicMock()
    i18n.t = lambda key, **p: key

    class FakeValidator:
        def __init__(self, disks):
            pass

        def validate_repair(self, partition):
            if partition == "/dev/sda1":
                return SafetyResult(safe=False, reason="disco del sistema")
            return SafetyResult(safe=True, reason="ok")

        def confirm_message(self, destination):
            return f"¿Seguro? {destination}"

    monkeypatch.setattr("src.gui.main_window.SafetyValidator", FakeValidator)

    window = SimpleNamespace(
        selected_operation=OP_REPAIR,
        disks=[_make_disk("sdb", "/dev/sdb", is_system=False)],
        i18n=i18n,
        ops=SimpleNamespace(repair_partition=lambda *a, **k: None),
    )
    window._selected_source = lambda: "/dev/sdb1"
    started = []
    import src.gui.main_window as mw_mod
    real_on_execute = mw_mod.MainWindow._on_execute.__get__(window, mw_mod.MainWindow)
    window._start_operation = lambda *a, **k: started.append((a, k))
    monkeypatch.setattr(QMessageBox, "warning", lambda *a, **k: QMessageBox.StandardButton.Ok)
    # Responder "No": no debe arrancar
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.No)
    real_on_execute()
    assert len(started) == 0, "Responder 'No' no debe arrancar la operación"

    # Responder "Sí" sobre partición segura: debe arrancar
    monkeypatch.setattr(QMessageBox, "question", lambda *a, **k: QMessageBox.StandardButton.Yes)
    real_on_execute()
    assert len(started) == 1, "Responder 'Sí' debe arrancar la operación"

    # Partición del sistema: no debe arrancar aunque se diga Sí
    monkeypatch.setattr(window, "_selected_source", lambda: "/dev/sda1")
    started = []
    real_on_execute()
    assert len(started) == 0, "Disco del sistema debe rechazarse antes de arrancar"


# ---------------------------------------------------------------------------
# CAND-03 — OperationThread emite finished incluso si la operación falla
# ---------------------------------------------------------------------------

def test_operation_thread_exception_emits_finished():
    """Si el callable de la operación lanza excepción, finished se emite con success=False."""
    app = QApplication.instance() or QApplication([])

    emitted = []

    def failing_callable(*args, **kwargs):
        raise RuntimeError("falla simulada en la operación")

    OperationThread = __import__(
        "src.gui.main_window", fromlist=["OperationThread"]
    ).OperationThread

    thread = OperationThread(failing_callable)
    thread.finished.connect(lambda success, msg: emitted.append((success, msg)))
    thread.run()

    assert len(emitted) == 1
    assert emitted[0][0] is False
    assert "falla simulada" in emitted[0][1]
