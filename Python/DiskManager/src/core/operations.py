"""Operaciones de bajo nivel sobre discos e imágenes.

Envuelve dd, ntfsfix y comandos relacionados. Ejecuta en subprocesos para no
bloquear la GUI. Usa pkexec (PolicyKit) para elevar privilegios en entornos
gráficos, mostrando un diálogo de contraseña nativo cuando es necesario.
"""

from __future__ import annotations

import os
import shutil
import subprocess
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
        """
        if self._process is None:
            return
        try:
            self._process.terminate()
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                try:
                    self._process.kill()
                except (PermissionError, ProcessLookupError):
                    pass
                try:
                    self._process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    pass
        except (PermissionError, ProcessLookupError):
            pass
        finally:
            self._process = None
            self._running = False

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
        )

        output_lines: list[str] = []
        assert self._process.stdout is not None
        for line in iter(self._process.stdout.readline, ""):
            if not line:
                break
            output_lines.append(line)
            if on_output:
                on_output(line)

        self._process.wait()
        returncode = self._process.returncode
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
        """Ejecuta dd | pv | dd encadenado en Python, sin shell.

        Evita pasar por un interprete de comandos para no reabrir el vector
        de inyeccion de shell (CAND-01).
        """
        actual_dest = f"{destination}.tmp" if temp_file else destination

        try:
            p1 = subprocess.Popen(
                ["dd", f"if={source}"],
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            p2 = subprocess.Popen(
                ["pv"],
                stdin=p1.stdout,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            p1.stdout.close()

            p3 = subprocess.Popen(
                ["dd", f"of={actual_dest}", f"bs={block_size}"],
                stdin=p2.stdout,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )
            p2.stdout.close()

            output_lines: list[str] = []
            assert p3.stdout is not None
            for line in iter(p3.stdout.readline, ""):
                if not line:
                    break
                output_lines.append(line)
                if on_output:
                    on_output(line)

            p3.wait()
            p2.wait()
            p1.wait()

            if p3.returncode != 0:
                if temp_file:
                    self._remove_temp(actual_dest)
                return OperationResult(
                    success=False,
                    returncode=p3.returncode,
                    stdout="".join(output_lines),
                    stderr="",
                    command="dd | pv | dd",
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
                        command="dd | pv | dd",
                    )

            sync_result = subprocess.run(["sync"], capture_output=True, text=True)
            if sync_result.returncode != 0:
                return OperationResult(
                    success=False,
                    returncode=sync_result.returncode,
                    stdout="".join(output_lines),
                    stderr=sync_result.stderr or "sync falló",
                    command="dd | pv | dd && sync",
                )
            return OperationResult(
                success=True,
                returncode=0,
                stdout="".join(output_lines),
                stderr="",
                command="dd | pv | dd",
            )
        except Exception as exc:  # noqa: BLE001 — no dejar el hilo bloqueado
            if temp_file:
                self._remove_temp(actual_dest)
            return OperationResult(
                success=False,
                returncode=-1,
                stdout="",
                stderr=str(exc),
                command="dd | pv | dd",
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

        Ejecuta gunzip -c pipeado a dd sin shell, evitando inyeccion de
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
            (para archivos .img.gz / .iso.gz creados con compresion).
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

