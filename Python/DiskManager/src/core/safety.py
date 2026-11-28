"""Validaciones de seguridad para operaciones de escritura en bloque.

Prioridad #1 (§46): seguridad. Nunca escribir sin confirmación explícita,
nunca escribir en el disco del sistema, nunca permitir origen == destino.

Nota: la elevación de privilegios la maneja pkexec/sudo al ejecutar el
comando (ver DiskOperations._run_privileged). Aquí solo validamos lógica
de seguridad del disco, no privilegios del proceso actual.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .device import Disk, is_block_device, is_mounted


@dataclass
class SafetyResult:
    safe: bool
    reason: str
    command_preview: str = ""


class SafetyValidator:
    """Valida que una operación sobre dispositivos de bloque sea segura."""

    def __init__(self, disks: list[Disk]) -> None:
        self.disks = disks
        self._disk_by_path = {d.path: d for d in disks}
        # Índice de particiones por ruta
        self._part_by_path: dict[str, Disk] = {}
        for d in disks:
            for p in d.partitions:
                self._part_by_path[p.path] = d

    def _find_disk(self, path: str) -> Optional[Disk]:
        if path in self._disk_by_path:
            return self._disk_by_path[path]
        if path in self._part_by_path:
            return self._part_by_path[path]
        return None

    def validate_write(
        self,
        source: str,
        destination: str,
    ) -> SafetyResult:
        """Valida una operación de escritura (dd) de source a destination.

        source puede ser un dispositivo o un archivo de imagen.
        destination debe ser un dispositivo de bloque (o archivo para imagen).
        """
        # 1. Origen y destino distintos
        if source == destination:
            return SafetyResult(
                safe=False,
                reason="Origen y destino no pueden ser el mismo dispositivo.",
            )

        # 2. Si destino es dispositivo de bloque
        dest_disk = self._find_disk(destination)
        if dest_disk is not None:
            if dest_disk.is_system:
                return SafetyResult(
                    safe=False,
                    reason=f"No se puede escribir en el disco del sistema ({destination}).",
                )
            if is_mounted(destination):
                return SafetyResult(
                    safe=False,
                    reason=f"El destino {destination} está montado. Desmóntelo primero.",
                )

        # 3. Si origen es dispositivo de bloque y está montado
        if is_block_device(source) and is_mounted(source):
            return SafetyResult(
                safe=False,
                reason=f"El origen {source} está montado. Desmóntelo primero.",
            )

        return SafetyResult(safe=True, reason="Operación válida.")

    def validate_repair(self, partition: str) -> SafetyResult:
        """Valida que una operación de reparación (escritura) sobre una
        partición sea segura.

        Rechaza particiones del disco del sistema y particiones montadas,
        porque ntfsfix escribe sobre el dispositivo y podría destruir datos
        del sistema o corromper un sistema de archivos en uso.
        """
        # 1. La partición debe pertenecer a un disco conocido
        disk = self._find_disk(partition)
        if disk is None:
            return SafetyResult(
                safe=False,
                reason=f"No se encontró el dispositivo {partition} en la lista de discos.",
            )

        # 2. No reparar el disco del sistema
        if disk.is_system:
            return SafetyResult(
                safe=False,
                reason=f"No se puede reparar el disco del sistema ({partition}).",
            )

        # 3. No reparar una partición montada
        if is_mounted(partition):
            return SafetyResult(
                safe=False,
                reason=f"La partición {partition} está montada. Desmóntela primero.",
            )

        return SafetyResult(safe=True, reason="Operación de reparación válida.")

    def confirm_message(self, destination: str) -> str:
        """Devuelve el mensaje de confirmación para el usuario."""
        return (
            f"¿Está seguro? Esta operación sobrescribirá {destination} "
            "y todos sus datos se perderán irreversiblemente."
        )
