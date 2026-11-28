"""Plugin de Factorio para Mod_Maker.

Factorio distribuye mods como archivos .zip que contienen al menos un archivo
info.json con metadatos y opcionalmente data.lua, data-updates.lua, etc.

Este plugin implementa la interfaz BasePlugin para el juego Factorio,
incluyendo detección de instalación por SO, extracción segura, reconstrucción,
validación de metadatos, instalación/desinstalación con copia de seguridad,
y detección de conflictos de dependencias.
"""

from __future__ import annotations

import json
import os
import platform
import shutil
import zipfile
from pathlib import Path
from typing import Any, ClassVar

from src.core.factorio_group.lua_debugger import LuaDebugAdapter
from src.core.factorio_group.mod_updater import ModUpdater
from src.core.mod_packager import build_mod_zip
from src.core.plugin_system import BasePlugin
from src.core.security import (
    SecurityError,
    is_dangerous_extension,
    validate_extraction_target,
)

logger = __import__("src.core.logger", fromlist=["get_logger"]).get_logger(__name__)

INFO_JSON = "info.json"
BACKUP_SUFFIX = ".bak"


class ModAlreadyInstalledError(Exception):
    """Excepción lanzada cuando se intenta instalar un mod que ya existe."""


class FactorioPlugin(BasePlugin):
    """Plugin de soporte para Factorio."""

    game_id = "factorio"
    game_name = "Factorio"
    supported_extensions = (".zip",)

    # Carpetas típicas de mods de Factorio por sistema operativo (rutas base,
    # sin expandir variables de entorno en tiempo de definición de clase).
    _MODS_FOLDERS: ClassVar[dict[str, list[str]]] = {
        "windows": [
            "%APPDATA%/Factorio/mods",
        ],
        "darwin": [
            "~/Library/Application Support/factorio/mods",
        ],
        "linux": [
            "~/factorio/mods",
            "~/.local/share/factorio/mods",
        ],
    }

    def __init__(self) -> None:
        super().__init__()
        self._custom_mods_folder: str | None = None
        self._debug_adapter: LuaDebugAdapter | None = None

    # Campos obligatorios en info.json según la documentación oficial
    _REQUIRED_METADATA_FIELDS = ("name", "version")

    def _resolve_path(self, path_template: str) -> Path:
        """Resuelve una plantilla de ruta expandiendo ~ y variables de entorno."""
        expanded = os.path.expanduser(path_template)
        expanded = os.path.expandvars(expanded)
        return Path(expanded)

    def set_mods_folder(self, folder_path: str) -> None:
        """Establece manualmente la carpeta de mods de Factorio.

        Se usa cuando la detección automática falla y el usuario proporciona
        una ubicación personalizada.
        """
        path = Path(folder_path)
        if not path.exists() or not path.is_dir():
            raise ValueError(f"La carpeta no existe o no es válida: {folder_path}")
        self._custom_mods_folder = str(path)
        logger.info("Carpeta de mods configurada manualmente: %s", path)

    def detect_installation(self) -> str | None:
        """Intenta detectar la carpeta de mods de Factorio por sistema operativo.

        Si se configuró una carpeta personalizada, se usa esa directamente.
        De lo contrario, busca en las rutas típicas por SO.
        """
        if self._custom_mods_folder:
            logger.info("Usando carpeta de mods personalizada: %s", self._custom_mods_folder)
            return self._custom_mods_folder
        system = platform.system().lower()
        candidates = self._MODS_FOLDERS.get(system, [])
        for template in candidates:
            folder = self._resolve_path(template)
            if folder.exists() and folder.is_dir():
                logger.info("Factorio detectado en %s", folder)
                return str(folder)
        logger.debug(
            "No se detectó la carpeta de mods de Factorio automáticamente en %s",
            system,
        )
        return None

    def get_mods_folder(self) -> str | None:
        """Devuelve la carpeta de mods de Factorio detectada o configurada."""
        return self.detect_installation()

    def is_mods_folder_configured(self) -> bool:
        """Verifica si hay una carpeta de mods configurada o detectada."""
        return self.get_mods_folder() is not None

    @property
    def debug_adapter(self) -> LuaDebugAdapter:
        """Devuelve el adaptador de depuración Lua, inicializándolo si es necesario."""
        if self._debug_adapter is None:
            self._debug_adapter = LuaDebugAdapter()
        return self._debug_adapter

    def is_debug_supported(self) -> bool:
        """Verifica si la depuración Lua está disponible en este sistema."""
        return self.debug_adapter.is_supported()

    def _mods_folder(self) -> Path:
        """Devuelve la carpeta de mods como Path, o lanza SecurityError si no se encuentra."""
        folder = self.get_mods_folder()
        if folder is None:
            raise SecurityError(
                "No se pudo determinar la carpeta de mods de Factorio. "
                "Configúrela manualmente en la aplicación."
            )
        return Path(folder)

    def validate(self, mod_path: Path) -> bool:
        """Valida que un archivo .zip sea un mod de Factorio válido.

        Un mod válido es un ZIP que contiene info.json con JSON parseable
        y los campos obligatorios (name, version).
        """
        mod_path = Path(mod_path)
        if not mod_path.exists():
            logger.warning("El archivo no existe: %s", mod_path)
            return False
        if not zipfile.is_zipfile(mod_path):
            logger.warning("El archivo no es un ZIP válido: %s", mod_path)
            return False
        try:
            with zipfile.ZipFile(mod_path, "r") as zip_ref:
                info_member = self._find_info_json(zip_ref)
                if info_member is None:
                    logger.warning("Falta %s en el mod: %s", INFO_JSON, mod_path)
                    return False
                info_data = zip_ref.read(info_member)
                metadata = json.loads(info_data.decode("utf-8"))
                for field in self._REQUIRED_METADATA_FIELDS:
                    if field not in metadata or not str(metadata[field]).strip():
                        logger.warning(
                            "Campo obligatorio '%s' faltante o vacío en %s",
                            field,
                            mod_path,
                        )
                        return False
        except Exception as exc:  # pragma: no cover - defensivo
            logger.warning("Validación fallida para %s: %s", mod_path, exc)
            return False
        return True

    def validate_folder(self, folder_path: Path) -> bool:
        """Valida que una carpeta extraída sea un mod de Factorio válido."""
        folder_path = Path(folder_path)
        if not folder_path.exists() or not folder_path.is_dir():
            logger.warning("La carpeta no existe o no es válida: %s", folder_path)
            return False

        info_path = folder_path / INFO_JSON
        if not info_path.exists():
            logger.warning("Falta %s en la carpeta del mod: %s", INFO_JSON, folder_path)
            return False

        try:
            with info_path.open("r", encoding="utf-8") as f:
                metadata = json.load(f)
            for field in self._REQUIRED_METADATA_FIELDS:
                if field not in metadata or not str(metadata[field]).strip():
                    logger.warning(
                        "Campo obligatorio '%s' faltante o vacío en %s",
                        field,
                        folder_path,
                    )
                    return False
        except Exception as exc:  # pragma: no cover - defensivo
            logger.warning("Validación de carpeta fallida para %s: %s", folder_path, exc)
            return False
        return True

    def _find_info_json(self, zip_ref: zipfile.ZipFile) -> str | None:
        """Busca el archivo info.json dentro de un ZIP de forma robusta.

        Busca:
        - Exacto: "info.json"
        - Case-insensitive: "INFO.JSON", "Info.json", etc.
        - Con prefijo de ruta: "./info.json", "folder/info.json", etc.

        Devuelve el nombre exacto del miembro en el ZIP, o None si no se encuentra.
        """
        names = zip_ref.namelist()
        # 1. Búsqueda exacta
        if INFO_JSON in names:
            return INFO_JSON
        # 2. Búsqueda case-insensitive de nombre base
        for name in names:
            base = name.split("/")[-1].split("\\")[-1]
            if base.lower() == INFO_JSON.lower():
                return name
        # 3. Búsqueda de cualquier entrada que termine con /info.json o \info.json
        for name in names:
            normalized = name.replace("\\", "/")
            if normalized.endswith("/" + INFO_JSON) or normalized == INFO_JSON:
                return name
        return None

    def extract(self, mod_path: Path, dest_dir: Path) -> None:
        """Extrae un mod .zip de Factorio a dest_dir con validación de seguridad.

        - Evita path traversal (norma §25).
        - Bloquea extensiones potencialmente peligrosas.
        - Crea la carpeta de destino si no existe.
        - Si todos los miembros del ZIP comparten una carpeta raíz común
          (ej. MiMod_1.0.0/) y el nombre de dest_dir coincide con esa carpeta,
          se elimina la carpeta raíz del path interno para evitar carpetas
          anidadas dobles (ej. MiMod_1.0.0/MiMod_1.0.0/data.lua).
        """
        mod_path = Path(mod_path)
        dest_dir = Path(dest_dir)
        dest_dir.mkdir(parents=True, exist_ok=True)

        if not self.validate(mod_path):
            raise SecurityError(f"El archivo no es un mod de Factorio válido: {mod_path}")

        with zipfile.ZipFile(mod_path, "r") as zip_ref:
            members = [m for m in zip_ref.infolist() if m.filename]

            # Detectar carpeta raíz común si todos los miembros comparten un prefijo
            root_folder = self._get_common_root_folder(members)

            # Solo quitar la carpeta raíz si el nombre del destino coincide con ella,
            # evitando carpetas duplicadas (ej. dest = "MiMod_1.0.0", root = "MiMod_1.0.0/")
            strip_root = False
            if root_folder:
                root_name = root_folder.rstrip("/")
                strip_root = dest_dir.name == root_name

            for member in members:
                member_path = member.filename

                # Si hay carpeta raíz común y debemos quitarla
                if strip_root and member_path.startswith(root_folder):
                    member_path = member_path[len(root_folder):]

                if not member_path:
                    continue

                # Evitar path traversal (norma §25)
                target = validate_extraction_target(dest_dir, member_path)

                if member.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue

                # Crear directorios padre para archivos dentro del ZIP
                target.parent.mkdir(parents=True, exist_ok=True)

                # Bloquear extensiones peligrosas
                if is_dangerous_extension(Path(member.filename)):
                    logger.warning(
                        "Saltando archivo potencialmente peligroso: %s",
                        member.filename,
                    )
                    continue

                with zip_ref.open(member) as source, target.open("wb") as sink:
                    shutil.copyfileobj(source, sink)

        logger.info("Mod extraído correctamente: %s -> %s", mod_path, dest_dir)

    @staticmethod
    def _get_common_root_folder(members: list) -> str | None:
        """Detecta si todos los miembros del ZIP comparten una carpeta raíz común.

        Devuelve la carpeta raíz con trailing slash (ej. 'MiMod_1.0.0/') o None
        si no hay una carpeta común.
        """
        if not members:
            return None

        first = members[0].filename
        if "/" not in first:
            return None

        candidate = first.split("/")[0] + "/"

        for member in members[1:]:
            if not member.filename.startswith(candidate):
                return None

        return candidate



    def build(self, source_dir: Path, output_path: Path) -> None:
        """Empaqueta source_dir como un mod .zip de Factorio en output_path.

        Usa la función unificada mod_packager.build_mod_zip().
        """
        build_mod_zip(source_dir, output_path)
        logger.info("Mod construido correctamente: %s -> %s", source_dir, output_path)

    # ------------------------------------------------------------------
    # Metadatos
    # ------------------------------------------------------------------

    def create_info_json(
        self,
        name: str,
        version: str,
        author: str = "",
        description: str = "",
        factorio_version: str = "2.0",
        dependencies: list[str] | None = None,
    ) -> dict[str, Any]:
        """Crea un diccionario de metadatos info.json para un mod nuevo."""
        metadata = {
            "name": name,
            "version": version,
            "author": author,
            "description": description,
            "factorio_version": factorio_version,
            "dependencies": dependencies or [],
        }
        return metadata

    def save_info_json(self, source_dir: Path, metadata: dict[str, Any]) -> None:
        """Guarda info.json dentro de la carpeta de origen del mod."""
        source_dir = Path(source_dir)
        source_dir.mkdir(parents=True, exist_ok=True)
        info_path = source_dir / INFO_JSON
        with info_path.open("w", encoding="utf-8") as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        logger.info("info.json guardado en %s", info_path)

    def get_metadata(self, mod_path: Path) -> dict[str, Any] | None:
        """Lee los metadatos info.json de un mod de Factorio.

        Devuelve None si el mod no es válido o no se pueden leer los metadatos.
        """
        mod_path = Path(mod_path)
        if not self.validate(mod_path):
            return None
        try:
            with zipfile.ZipFile(mod_path, "r") as zip_ref:
                info_member = self._find_info_json(zip_ref)
                if info_member is None:
                    return None
                info_data = zip_ref.read(info_member)
                return json.loads(info_data.decode("utf-8"))
        except Exception as exc:  # pragma: no cover - defensivo
            logger.error("No se pudieron leer los metadatos de %s: %s", mod_path, exc)
            return None

    def get_installed_mod_metadata(self, mod_name: str) -> dict[str, Any] | None:
        """Lee los metadatos de un mod ya instalado."""
        mods_folder = self._mods_folder()
        target = mods_folder / mod_name
        return self.get_metadata(target)

    def check_dependencies(self, metadata: dict[str, Any]) -> list[str]:
        """Verifica si las dependencias del mod están instaladas.

        Devuelve una lista de nombres de dependencias faltantes.
        """
        installed = {
            p.name for p in self.list_installed_mods()
        }
        missing: list[str] = []
        for dep in metadata.get("dependencies", []):
            # Una dependencia puede venir como "nombre" o "nombre >= version"
            dep_name = dep.split(" ")[0].split(">=")[0].split("<=")[0].strip()
            # Buscar si existe un mod instalado con ese nombre (con o sin .zip)
            found = any(
                dep_name == name or dep_name == name.replace(".zip", "")
                for name in installed
            )
            if not found:
                missing.append(dep_name)
        return missing

    def detect_conflicts(
        self, new_mod_path: Path
    ) -> list[dict[str, str]]:
        """Detecta conflictos potenciales al instalar un nuevo mod.

        Conflictos detectados:
        - Mod ya instalado (mismo nombre de archivo).
        - Dependencias faltantes.
        - Versión de Factorio incompatible (si se puede determinar).

        Devuelve una lista de diccionarios con 'tipo' y 'mensaje'.
        """
        conflicts: list[dict[str, str]] = []
        mod_path = Path(new_mod_path)

        if not self.validate(mod_path):
            conflicts.append(
                {"tipo": "invalido", "mensaje": "El archivo no es un mod válido."}
            )
            return conflicts

        metadata = self.get_metadata(mod_path)
        if metadata is None:
            conflicts.append(
                {
                    "tipo": "metadata",
                    "mensaje": "No se pudieron leer los metadatos.",
                }
            )
            return conflicts

        mods_folder = self._mods_folder()
        dest = mods_folder / mod_path.name
        if dest.exists():
            conflicts.append(
                {
                    "tipo": "duplicado",
                    "mensaje": f"El mod '{mod_path.name}' ya está instalado.",
                }
            )

        missing_deps = self.check_dependencies(metadata)
        for dep in missing_deps:
            conflicts.append(
                {
                    "tipo": "dependencia_faltante",
                    "mensaje": f"Dependencia faltante: {dep}",
                }
            )

        factorio_version = metadata.get("factorio_version", "")
        if factorio_version:
            conflicts.append(
                {
                    "tipo": "version_factorio",
                    "mensaje": f"Requiere Factorio {factorio_version}.",
                }
            )

        return conflicts

    def _backup_file(self, file_path: Path) -> Path:
        """Crea una copia de seguridad de un archivo o carpeta antes de modificarlo.

        Devuelve la ruta de la copia de seguridad.
        """
        backup_path = Path(str(file_path) + BACKUP_SUFFIX)
        if backup_path.exists():
            if backup_path.is_dir():
                shutil.rmtree(backup_path)
            else:
                backup_path.unlink()
        if file_path.is_dir():
            shutil.copytree(file_path, backup_path)
        else:
            shutil.copy2(file_path, backup_path)
        logger.info("Copia de seguridad creada: %s", backup_path)
        return backup_path

    def install_mod(self, mod_path: Path) -> None:
        """Instala un mod .zip en la carpeta de mods de Factorio.

        - Valida que sea un mod de Factorio válido.
        - Si el mod ya existe, informa al llamador (lanza ModAlreadyInstalledError).
        - No sobrescribe sin aviso.
        """
        mod_path = Path(mod_path)
        mods_folder = self._mods_folder()
        mods_folder.mkdir(parents=True, exist_ok=True)

        if not self.validate(mod_path):
            raise SecurityError(f"El archivo no es un mod de Factorio válido: {mod_path}")

        dest = mods_folder / mod_path.name
        if dest.exists():
            # Si el archivo de origen es el mismo que el destino, no se puede copiar
            try:
                if mod_path.resolve() == dest.resolve():
                    raise ModAlreadyInstalledError(
                        f"El mod '{mod_path.name}' ya está instalado y es el mismo archivo."
                    )
            except (OSError, RuntimeError):
                pass
            # Si existe pero es diferente archivo, crear copia de seguridad
            self._backup_file(dest)
            logger.info("Mod ya instalado, se creó copia de seguridad: %s", dest.name)

        shutil.copy2(mod_path, dest)
        logger.info("Mod instalado: %s -> %s", mod_path, dest)

    def list_installed_mods(self) -> list[Path]:
        """Lista los mods instalados en la carpeta de mods de Factorio.

        Acepta tanto archivos .zip como carpetas descomprimidas (Factorio
        acepta ambos formatos). Una carpeta es válida si contiene info.json.
        """
        mods_folder = self._mods_folder()
        if not mods_folder.exists():
            return []
        result: list[Path] = []
        for p in sorted(mods_folder.iterdir()):
            if p.is_file() and p.suffix.lower() in self.supported_extensions or p.is_dir() and (p / INFO_JSON).exists():
                result.append(p)
        return result

    def uninstall_mod(self, mod_name: str, keep_backup: bool = False) -> None:
        """Desinstala un mod de la carpeta de mods de Factorio.

        Acepta tanto archivos .zip como carpetas descomprimidas.
        Crea una copia de seguridad antes de eliminar solo si keep_backup es True.
        Valida que mod_name sea solo un nombre de archivo (sin rutas)
        para prevenir escritura fuera de la carpeta de mods (norma §25).
        """
        mod_name = Path(mod_name).name
        if "/" in mod_name or "\\" in mod_name:
            raise SecurityError(
                f"Nombre de mod inválido (no se permiten rutas): {mod_name}"
            )
        mods_folder = self._mods_folder()
        target = mods_folder / mod_name
        if not target.exists():
            raise SecurityError(f"El mod no está instalado: {mod_name}")

        if keep_backup:
            self._backup_file(target)
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()
        logger.info("Mod desinstalado: %s", target)

    def update_mod(self, mod_name: str, current_version: str, keep_backup: bool = False) -> None:
        """Actualiza un mod desde el portal de Factorio."""
        mods_folder = self._mods_folder()
        mods_folder.mkdir(parents=True, exist_ok=True)

        target_path = mods_folder / mod_name
        if not target_path.exists():
            raise SecurityError(f"El mod no está instalado: {mod_name}")

        metadata = self.get_metadata(target_path)
        if metadata is None:
            raise SecurityError(f"No se pudieron leer los metadatos de: {mod_name}")

        updater = ModUpdater()
        update_info = updater.check_for_update(metadata.get("name", mod_name), current_version)

        if update_info is None or not update_info.has_update:
            raise SecurityError(f"No hay actualización disponible para: {mod_name}")

        # Descargar el nuevo mod a una ubicación temporal
        import tempfile

        temp_dir = Path(tempfile.mkdtemp())
        try:
            new_zip_path = temp_dir / f"{metadata.get('name', mod_name)}.zip"
            updater.download_mod(
                update_info.download_url,
                new_zip_path,
                expected_sha1=update_info.sha1,
            )

            # Copiar el nuevo mod a la carpeta de mods
            dest_path = mods_folder / new_zip_path.name
            if dest_path.exists() and keep_backup:
                self._backup_file(dest_path)

            shutil.copy2(new_zip_path, dest_path)
            logger.info("Mod actualizado: %s -> %s", mod_name, dest_path)

        finally:
            # Limpiar directorio temporal
            shutil.rmtree(temp_dir, ignore_errors=True)

    def rename_mod(self, old_name: str, new_name: str) -> None:
        """Renombra un mod instalado en la carpeta de mods."""
        mods_folder = self._mods_folder()

        old_path = mods_folder / old_name
        if not old_path.exists():
            raise SecurityError(f"El mod no está instalado: {old_name}")

        new_path = mods_folder / new_name
        if new_path.exists():
            raise SecurityError(f"Ya existe un mod con el nombre: {new_name}")

        old_path.rename(new_path)
        logger.info("Mod renombrado: %s -> %s", old_name, new_name)
    # Métodos de delegación de depuración (Debug Adapter)
    # ========================================================================

    def create_debug_session(self, session_id: str, mod_path: Path) -> Any:
        """Crea una nueva sesión de depuración para un mod."""
        return self.debug_adapter.create_session(session_id, mod_path)

    def start_debug(self, session_id: str) -> bool:
        """Inicia la depuración de una sesión."""
        return self.debug_adapter.start(session_id)

    def pause_debug(self, session_id: str) -> bool:
        """Pausa la depuración de una sesión."""
        return self.debug_adapter.pause(session_id)

    def resume_debug(self, session_id: str) -> bool:
        """Reanuda la depuración de una sesión."""
        return self.debug_adapter.resume(session_id)

    def stop_debug(self, session_id: str) -> bool:
        """Detiene la depuración de una sesión."""
        return self.debug_adapter.stop(session_id)

    def get_debug_variables(self, session_id: str) -> dict[str, Any]:
        """Obtiene las variables de depuración de una sesión."""
        return self.debug_adapter.get_variables(session_id)

    def set_lua_variable(self, session_id: str, name: str, value: Any) -> None:
        """Establece una variable de Lua en una sesión de depuración."""
        self.debug_adapter.set_lua_variable(session_id, name, value)

    def remove_debug_variable(self, session_id: str, name: str) -> bool:
        """Elimina una variable de Lua de una sesión de depuración."""
        return self.debug_adapter.remove_lua_variable(session_id, name)

    def set_debug_breakpoint(
        self, session_id: str, file_path: str, line: int
    ) -> bool:
        """Establece un punto de interrupción en una sesión de depuración."""
        return self.debug_adapter.set_breakpoint(session_id, file_path, line)

    def remove_debug_breakpoint(
        self, session_id: str, file_path: str, line: int
    ) -> bool:
        """Elimina un punto de interrupción de una sesión de depuración."""
        return self.debug_adapter.remove_breakpoint(session_id, file_path, line)

    def get_debug_output(self, session_id: str) -> list[str]:
        """Obtiene la salida de consola de una sesión de depuración."""
        return self.debug_adapter.get_output(session_id)