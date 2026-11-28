"""Operaciones de bajo nivel sobre discos e imágenes.

Envuelve dd, ntfsfix y comandos relacionados. Ejecuta en subprocesos para no
bloquear la GUI. Usa pkexec (PolicyKit) para elevar privilegios en entornos
gráficos, mostrando un diálogo de contraseña nativo cuando es necesario.
"""

from __future__ import annotations

import os
import select
import shlex
import shutil
import signal
import subprocess
import threading
from dataclasses import dataclass
from typing import Callable, Optional


@dataclass
class OperationResult:
    success: bool
    returncode: int
    stdout: str
    stderr: str
    command: str


class DiskOperations:
    """Ejecuta operaciones de disco de forma segura."""

    def __init__(self) -> None:
        self._running = False
        self._process: Optional[subprocess.Popen] = None
        self._lock = threading.Lock()
        self._priv_cmd: list[str] = self._detect_privilege_command()

    def _detect_privilege_command(self) -> list[str]:
        """Detecta el comando de elevación de privilegios disponible.

        Preferencia: pkexec (diálogo gráfico en GUI) > sudo (terminal).
        """
        if shutil.which("pkexec"):
            return ["pkexec"]
        if shutil.which("sudo"):
            return ["sudo"]
        return []

    @property
    def is_running(self) -> bool:
        return self._running

    def cancel(self) -> None:
        """Cancela la operación en curso si existe.

        El proceso puede estar elevado con pkexec/sudo (root), por lo que el
        usuario de la GUI puede no tener permiso para enviarle señales.
        Capturamos PermissionError y ProcessLookupError para no crashear la
        GUI al pulsar Cancelar.

        Con start_new_session=True, self._process.pid es el ID del grupo de
        procesos. Usamos os.killpg() para enviar SIGTERM/SIGKILL a todo el
        grupo (bash + dd + pv + dd hijos), evitando que queden procesos
        huérfanos escribiendo en el disco tras cancelar.

        Si el usuario no tiene permiso para matar el proceso (porque corre
        como root vía pkexec/sudo), intentamos usar pkexec/sudo para matar
        el proceso con privilegios elevados.
        """
        with self._lock:
            proc = self._process
            self._process = None
            self._running = False

        if proc is None:
            return

        pgid = proc.pid

        # Intentar matar el grupo de procesos directamente
        try:
            os.killpg(pgid, signal.SIGTERM)
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(pgid, signal.SIGKILL)
                except (PermissionError, ProcessLookupError):
                    pass
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
            return
        except PermissionError:
            pass
        except ProcessLookupError:
            return

        # Si falló por permisos, intentar con pkexec/sudo
        try:
            kill_cmd = self._priv_cmd + ["kill", "-9", str(pgid)]
            subprocess.run(kill_cmd, capture_output=True, text=True, timeout=5)
        except (PermissionError, ProcessLookupError, subprocess.TimeoutExpired):
            pass

    def _run(
        self,
        cmd: list[str] | str,
        on_output: Optional[Callable[[str], None]] = None,
        shell: bool = False,
    ) -> OperationResult:
        """Ejecuta un comando capturando salida en tiempo real."""
        self._running = True
        self._process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            shell=shell,
            start_new_session=True,
        )
        # Capturar referencia local para evitar carrera con cancel()
        proc = self._process
        pgid = proc.pid

        output_lines: list[str] = []
        assert proc.stdout is not None

        # Leer salida con timeout para poder detectar cancelación periódicamente
        while self._running:
            # Esperar hasta 0.5 segundos por datos en stdout
            ready, _, _ = select.select([proc.stdout], [], [], 0.5)
            if ready:
                line = proc.stdout.readline()
                if not line:
                    break
                output_lines.append(line)
                if on_output:
                    on_output(line)

        # Esperar a que el proceso termine con timeout
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            pass
        returncode = proc.returncode
        with self._lock:
            self._running = False
            self._process = None

        return OperationResult(
            success=returncode == 0,
            returncode=returncode,
            stdout="".join(output_lines),
            stderr="",
            command=cmd if isinstance(cmd, str) else " ".join(cmd),
        )

    def _privileged_available(self) -> bool:
        """Devuelve True si hay un comando de elevación de privilegios disponible."""
        return bool(self._priv_cmd)

    def _run_privileged(
        self,
        cmd_parts: list[str],
        on_output: Optional[Callable[[str], None]] = None,
        shell: bool = False,
    ) -> OperationResult:
        """Ejecuta un comando con privilegios de administrador usando pkexec/sudo."""
        if not self._priv_cmd:
            return OperationResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr="No se encontró pkexec ni sudo. Instale uno de ellos para operaciones de escritura.",
                command="",
            )
        full_cmd = self._priv_cmd + cmd_parts
        return self._run(full_cmd if not shell else " ".join(full_cmd),
                         on_output=on_output, shell=shell)

    def _remove_temp(self, path: str) -> None:
        """Elimina un archivo temporal si existe, sin lanzar excepción."""
        try:
            os.remove(path)
        except OSError:
            pass

    def _run_dd(
        self,
        source: str,
        destination: str,
        block_size: str = "4M",
        progress_mode: str = "dd",
        temp_file: bool = False,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Ejecuta dd sin shell, pasando rutas como argumentos separados.

        progress_mode:
          - "none": dd sin barra de progreso.
          - "dd":  dd con status=progress (por defecto).
          - "pv":  dd | pv | dd encadenado en Python (sin shell).

        temp_file:
          - Si True, escribe primero en <destination>.tmp y solo renombra
            al destino final si la operación tiene éxito. Evita dejar
            archivos .img/.iso parciales si se cancela o falla la operación.

        Ejecuta dd con privilegios y, si tiene éxito, ejecuta sync también
        con privilegios para vaciar las cachés de escritura en disco.
        """
        actual_dest = f"{destination}.tmp" if temp_file else destination

        if progress_mode == "pv":
            result = self._run_dd_pv(source, actual_dest, block_size, temp_file, on_output)
        else:
            dd_args = ["dd", f"if={source}", f"of={actual_dest}", f"bs={block_size}"]
            if progress_mode == "dd":
                dd_args.append("status=progress")
            result = self._run_privileged(dd_args, on_output=on_output)

        if not result.success:
            if temp_file:
                self._remove_temp(actual_dest)
            return result

        if temp_file:
            try:
                os.replace(actual_dest, destination)
            except OSError as exc:
                self._remove_temp(actual_dest)
                return OperationResult(
                    success=False,
                    returncode=-1,
                    stdout=result.stdout,
                    stderr=f"No se pudo renombrar el archivo temporal: {exc}",
                    command=result.command,
                )

        sync_result = self._run_privileged(["sync"])
        if not sync_result.success:
            return OperationResult(
                success=False,
                returncode=sync_result.returncode,
                stdout=result.stdout,
                stderr=sync_result.stderr or "sync falló",
                command=result.command + " && sync",
            )
        return result

    def _run_dd_pv(
        self,
        source: str,
        destination: str,
        block_size: str = "4M",
        temp_file: bool = False,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Ejecuta dd | pv | dd encadenado en Python, sin shell directo.

        Ejecuta todo el pipeline ante pkexec/sudo usando shlex.quote() para
        escapar cada argumento, evitando inyeccion de shell (CAND-01).
        Ejecuta dd con privilegios para poder leer/escribir dispositivos de
        bloque que requieren root.
        """
        actual_dest = f"{destination}.tmp" if temp_file else destination

        cmd_str = (
            f"dd if={shlex.quote(source)} bs={shlex.quote(block_size)} | "
            f"pv -f | dd of={shlex.quote(actual_dest)} bs={shlex.quote(block_size)}"
        )

        dd_result = self._run_privileged(["bash", "-c", cmd_str], on_output=on_output)
        if not dd_result.success:
            if temp_file:
                self._remove_temp(actual_dest)
            return dd_result

        if temp_file:
            try:
                os.replace(actual_dest, destination)
            except OSError as exc:
                self._remove_temp(actual_dest)
                return OperationResult(
                    success=False,
                    returncode=-1,
                    stdout=dd_result.stdout,
                    stderr=f"No se pudo renombrar el archivo temporal: {exc}",
                    command=dd_result.command,
                )

        sync_result = subprocess.run(["sync"], capture_output=True, text=True)
        if sync_result.returncode != 0:
            return OperationResult(
                success=False,
                returncode=sync_result.returncode,
                stdout=dd_result.stdout,
                stderr=sync_result.stderr or "sync falló",
                command=dd_result.command + " && sync",
            )
        return OperationResult(
            success=True,
            returncode=0,
            stdout=dd_result.stdout,
            stderr="",
            command=dd_result.command,
        )

    def _run_dd_compress(
        self,
        source: str,
        destination: str,
        block_size: str = "4M",
        progress_mode: str = "dd",
        temp_file: bool = False,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Crea una imagen comprimida con gzip.

        Ejecuta dd pipeado a gzip -c, escribiendo en un archivo temporal
        (si temp_file es True) y renombrando al destino final solo al éxito.
        No usa shell, evitando inyección de comandos (CAND-01).
        """
        actual_dest = f"{destination}.tmp" if temp_file else destination

        try:
            p1 = subprocess.Popen(
                ["dd", f"if={source}", f"bs={block_size}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            with open(actual_dest, "wb") as f_out:
                p2 = subprocess.Popen(
                    ["gzip", "-c"],
                    stdin=p1.stdout,
                    stdout=f_out,
                )
                p1.stdout.close()

                output_lines: list[str] = []
                assert p1.stderr is not None
                for line in iter(p1.stderr.readline, ""):
                    if not line:
                        break
                    output_lines.append(line)
                    if on_output:
                        on_output(line)

                p2.wait()
                p1.wait()

            if p2.returncode != 0 or p1.returncode != 0:
                if temp_file:
                    self._remove_temp(actual_dest)
                return OperationResult(
                    success=False,
                    returncode=p2.returncode or p1.returncode or -1,
                    stdout="".join(output_lines),
                    stderr="gzip o dd fallaron",
                    command="dd | gzip -c",
                )

            if temp_file:
                try:
                    os.replace(actual_dest, destination)
                except OSError as exc:
                    self._remove_temp(actual_dest)
                    return OperationResult(
                        success=False,
                        returncode=-1,
                        stdout="".join(output_lines),
                        stderr=f"No se pudo renombrar el archivo temporal: {exc}",
                        command="dd | gzip -c",
                    )

            sync_result = subprocess.run(["sync"], capture_output=True, text=True)
            if sync_result.returncode != 0:
                return OperationResult(
                    success=False,
                    returncode=sync_result.returncode,
                    stdout="".join(output_lines),
                    stderr=sync_result.stderr or "sync falló",
                    command="dd | gzip -c && sync",
                )
            return OperationResult(
                success=True,
                returncode=0,
                stdout="".join(output_lines),
                stderr="",
                command="dd | gzip -c",
            )
        except Exception as exc:  # noqa: BLE001 — no dejar el hilo bloqueado
            if temp_file:
                self._remove_temp(actual_dest)
            return OperationResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr=str(exc),
                command="dd | gzip -c",
            )

    def _run_dd_decompress(
        self,
        image_path: str,
        destination: str,
        block_size: str = "4M",
        progress_mode: str = "dd",
        temp_file: bool = False,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Descomprime una imagen .gz y la restaura a destination.

        Ejecuta gunzip -c pipeado a dd sin shell, evitando inyección de
        comandos (CAND-01).
        """
        actual_dest = f"{destination}.tmp" if temp_file else destination

        try:
            p1 = subprocess.Popen(
                ["gunzip", "-c", image_path],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            p2 = subprocess.Popen(
                ["dd", f"of={actual_dest}", f"bs={block_size}"],
                stdin=p1.stdout,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            p1.stdout.close()

            output_lines: list[str] = []
            assert p2.stdout is not None
            for line in iter(p2.stdout.readline, ""):
                if not line:
                    break
                output_lines.append(line)
                if on_output:
                    on_output(line)

            p2.wait()
            p1.wait()

            if p2.returncode != 0 or p1.returncode != 0:
                if temp_file:
                    self._remove_temp(actual_dest)
                return OperationResult(
                    success=False,
                    returncode=p2.returncode or p1.returncode or -1,
                    stdout="".join(output_lines),
                    stderr="gunzip o dd fallaron",
                    command="gunzip -c | dd",
                )

            if temp_file:
                try:
                    os.replace(actual_dest, destination)
                except OSError as exc:
                    self._remove_temp(actual_dest)
                    return OperationResult(
                        success=False,
                        returncode=-1,
                        stdout="".join(output_lines),
                        stderr=f"No se pudo renombrar el archivo temporal: {exc}",
                        command="gunzip -c | dd",
                    )

            sync_result = subprocess.run(["sync"], capture_output=True, text=True)
            if sync_result.returncode != 0:
                return OperationResult(
                    success=False,
                    returncode=sync_result.returncode,
                    stdout="".join(output_lines),
                    stderr=sync_result.stderr or "sync falló",
                    command="gunzip -c | dd && sync",
                )
            return OperationResult(
                success=True,
                returncode=0,
                stdout="".join(output_lines),
                stderr="",
                command="gunzip -c | dd",
            )
        except Exception as exc:  # noqa: BLE001 — no dejar el hilo bloqueado
            if temp_file:
                self._remove_temp(actual_dest)
            return OperationResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr=str(exc),
                command="gunzip -c | dd",
            )

    def clone_device(
        self,
        source: str,
        destination: str,
        block_size: str = "4M",
        progress_mode: str = "dd",
        temp_file: bool = False,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Clona source (disco o partición) a destination usando dd."""
        return self._run_dd(source, destination, block_size, progress_mode, temp_file, on_output)

    def create_image(
        self,
        source: str,
        image_path: str,
        block_size: str = "4M",
        progress_mode: str = "dd",
        compress: bool = False,
        temp_file: bool = False,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Crea una imagen (.img/.iso) de source en image_path.

        compress:
          - Si True, comprime la imagen con gzip (.img.gz / .iso.gz).
        temp_file:
          - Si True, escribe primero en <image_path>.tmp y solo renombra
            al destino final si la operación tiene éxito.
        """
        if compress:
            return self._run_dd_compress(
                source, image_path, block_size, progress_mode, temp_file, on_output
            )
        return self._run_dd(
            source, image_path, block_size, progress_mode, temp_file, on_output
        )

    def restore_image(
        self,
        image_path: str,
        destination: str,
        block_size: str = "4M",
        progress_mode: str = "dd",
        decompress: bool = False,
        temp_file: bool = False,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Restaura image_path a destination (disco o partición).

        decompress:
          - Si True, descomprime la imagen con gunzip antes de restaurar
            (para archivos .img.gz / .iso.gz creados con compresión).
        temp_file:
          - Si True, escribe primero en <destination>.tmp y solo renombra
            al destino final si la operación tiene éxito.
        """
        if decompress:
            return self._run_dd_decompress(
                image_path, destination, block_size, progress_mode, temp_file, on_output
            )
        return self._run_dd(image_path, destination, block_size, progress_mode, temp_file, on_output)

    def repair_partition(
        self,
        partition: str,
        on_output: Optional[Callable[[str], None]] = None,
    ) -> OperationResult:
        """Ejecuta ntfsfix -d sobre una partición NTFS."""
        return self._run_privileged(["ntfsfix", "-d", partition],
                                    on_output=on_output)

    def list_disks_cmd(self, on_output: Optional[Callable[[str], None]] = None) -> OperationResult:
        """Ejecuta fdisk -l para listar discos."""
        return self._run_privileged(["fdisk", "-l"], on_output=on_output)