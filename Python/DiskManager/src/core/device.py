"""Detección de discos y particiones en Linux.

Usa lsblk (JSON cuando está disponible) y fdisk como fallback.
Bloquea el disco del sistema para evitar escrituras accidentales.
"""

from __future__ import annotations

import json
import os
import subprocess
from dataclasses import dataclass, field
from typing import Any


@dataclass
class Partition:
    name: str
    path: str
    size: str
    mountpoint: str | None
    fstype: str | None


@dataclass
class Disk:
    name: str
    path: str
    size: str
    model: str
    is_system: bool
    partitions: list[Partition] = field(default_factory=list)


def _run(cmd: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def is_root() -> bool:
    """Devuelve True si el proceso tiene privilegios de root."""
    return os.geteuid() == 0


def get_system_disk() -> str | None:
    """Intenta identificar el disco donde está montado / (para bloquearlo).

    Devuelve el nombre del dispositivo (p.ej. 'sda') o None si no se puede determinar.
    """
    try:
        with open("/proc/mounts", "r", encoding="utf-8") as fh:
            for line in fh:
                parts = line.split()
                if len(parts) >= 2 and parts[1] == "/":
                    device = parts[0]
                    # /dev/sda1 -> sda ; /dev/nvme0n1p1 -> nvme0n1
                    name = device.split("/")[-1]
                    # quitar número de partición al final
                    import re
                    base = re.sub(r"\d+$", "", name)
                    # para nvme: nvme0n1p1 -> nvme0n1
                    base = re.sub(r"p\d+$", "", base)
                    return base
    except OSError:
        pass
    return None


def list_disks() -> list[Disk]:
    """Lista todos los discos y sus particiones usando lsblk o fdisk."""
    disks: list[Disk] = []
    system_disk = get_system_disk()

    # Intentar lsblk -J primero (más fiable)
    result = _run(["lsblk", "-J", "-o", "NAME,SIZE,MODEL,MOUNTPOINT,FSTYPE,TYPE"])
    if result.returncode == 0 and result.stdout.strip():
        try:
            data = json.loads(result.stdout)
            for dev in data.get("blockdevices", []):
                if dev.get("type") != "disk":
                    continue
                name = dev.get("name", "")
                path = f"/dev/{name}"
                size = dev.get("size", "?")
                model = dev.get("model") or "Desconocido"
                is_system = (name == system_disk)
                partitions: list[Partition] = []
                for child in dev.get("children", []) or []:
                    if child.get("type") != "part":
                        continue
                    partitions.append(Partition(
                        name=child.get("name", ""),
                        path=f"/dev/{child.get('name', '')}",
                        size=child.get("size", "?"),
                        mountpoint=child.get("mountpoint") or None,
                        fstype=child.get("fstype") or None,
                    ))
                disks.append(Disk(
                    name=name,
                    path=path,
                    size=size,
                    model=model,
                    is_system=is_system,
                    partitions=partitions,
                ))
            return disks
        except (json.JSONDecodeError, KeyError):
            pass

    # Fallback: fdisk -l + parseo simple (menos fiable)
    result = _run(["fdisk", "-l"])
    if result.returncode != 0:
        return disks

    # Parseo muy básico: extraer líneas "Disk /dev/sdX: ..." y particiones
    import re
    current_disk: Disk | None = None
    for line in result.stdout.splitlines():
        m = re.match(r"Disk\s+(/dev/\S+):\s+([\d.]+)\s+(\w+),\s+([\d,]+)\s+bytes", line)
        if m:
            path = m.group(1)
            name = path.split("/")[-1]
            size = f"{m.group(2)} {m.group(3)}"
            model = "Desconocido"
            is_system = (name == system_disk)
            current_disk = Disk(name=name, path=path, size=size, model=model,
                                is_system=is_system)
            disks.append(current_disk)
            continue
        m2 = re.match(r"\s+(/dev/\S+)\s+", line)
        if m2 and current_disk is not None:
            part_path = m2.group(1)
            part_name = part_path.split("/")[-1]
            current_disk.partitions.append(Partition(
                name=part_name,
                path=part_path,
                size="?",
                mountpoint=None,
                fstype=None,
            ))

    return disks


def is_block_device(path: str) -> bool:
    """Devuelve True si path es un dispositivo de bloque."""
    return path.startswith("/dev/") and os.path.exists(path)


def is_mounted(path: str) -> bool:
    """Devuelve True si el dispositivo está montado."""
    try:
        with open("/proc/mounts", "r", encoding="utf-8") as fh:
            for line in fh:
                if line.split()[0] == path:
                    return True
    except OSError:
        pass
    return False
