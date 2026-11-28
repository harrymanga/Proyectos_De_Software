"""Actualización de mods desde el portal oficial de Factorio.

Consulta https://mods.factorio.com/api para verificar si hay versiones
más recientes de un mod instalado y, opcionalmente, descargar la actualización.

Si el usuario no tiene cuenta de Factorio o el acceso está denegado (403),
se intenta descargar desde https://re146.dev/factorio/mods/en como alternativa.

Norma §12 (dependencias): solo usa urllib (estándar de Python), sin dependencias externas.
Norma §25 (seguridad): valida SHA-1 de descarga cuando está disponible,
evita escritura fuera de la carpeta de mods.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from src.core.config import ConfigManager
from src.core.logger import get_logger
from src.core.security import SecurityError, is_path_within

logger = get_logger(__name__)

MOD_PORTAL_API_BASE = "https://mods.factorio.com/api/mods"
RE146_DOWNLOAD_BASE = "https://mods-storage.re146.dev"
RE146_WEB_BASE = "https://re146.dev/factorio/mods/en"
USER_AGENT = "Mod_Maker/1.0 (https://github.com/handerson/Mod_Maker)"


def version_key(v: str) -> tuple[int, ...]:
    """Convierte una versión semántica en tupla comparable para ordenamiento."""
    parts = str(v).split(".")
    return tuple(int(p) if p.isdigit() else 0 for p in parts)


class ModUpdateError(Exception):
    """Error al verificar o descargar actualizaciones de mods."""


class ModUpdateInfo:
    """Información sobre una actualización disponible para un mod."""

    def __init__(
        self,
        mod_name: str,
        current_version: str,
        latest_version: str,
        download_url: str | None,
        file_name: str,
        changelog: str | None = None,
        sha1: str | None = None,
        requires_auth: bool = False,
        download_url_fallback: str | None = None,
    ) -> None:
        self.mod_name = mod_name
        self.current_version = current_version
        self.latest_version = latest_version
        self.download_url = download_url
        self.download_url_fallback = download_url_fallback
        self.file_name = file_name
        self.changelog = changelog
        self.sha1 = sha1
        self.requires_auth = requires_auth
        self.has_update = version_key(latest_version) > version_key(current_version)


class ModUpdater:
    """Comprueba y descarga actualizaciones de mods desde el portal de Factorio."""

    def __init__(self, username: str | None = None, token: str | None = None) -> None:
        """Inicializa el actualizador con credenciales opcionales.

        Si no se proporcionan credenciales, se leen desde la configuración
        del usuario (~/.mod_maker/config.toml). También lee el modo de
        actualización (factorio_api o re146_dev).
        """
        config = ConfigManager()
        account = config.get_factorio_account()
        if username is None:
            username = account.get("username", "")
        if token is None:
            token = account.get("token", "")
        self.username = username
        self.token = token

        # Leer modo de actualización desde configuración
        self.update_mode = config.get("factorio_account", "update_mode", "factorio_api")

    def _build_download_url(self, download_url: str) -> str:
        """Construye la URL completa de descarga, opcionalmente con credenciales."""
        full_url = f"https://mods.factorio.com{download_url}"
        if self.username and self.token:
            query = urlencode({"username": self.username, "token": self.token})
            separator = "&" if "?" in full_url else "?"
            full_url += f"{separator}{query}"
        return full_url

    def _build_re146_url(self, mod_name: str, version: str) -> str:
        """Construye la URL de descarga directa desde re146.dev."""
        return f"{RE146_DOWNLOAD_BASE}/{mod_name}/{version}.zip"

    def _fetch_json(self, url: str) -> dict[str, Any]:
        """Realiza una solicitud GET y devuelve el JSON parseado."""
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                if resp.status != 200:
                    raise ModUpdateError(
                        f"El servidor respondió con código {resp.status}"
                    )
                data = json.loads(resp.read().decode("utf-8"))
                return data
        except urllib.error.HTTPError as exc:
            if exc.code == 403:
                raise ModUpdateError(
                    "Acceso denegado (403). El mod requiere cuenta de Factorio "
                    "con el juego comprado. Pruebe con https://re146.dev/factorio/mods/en"
                ) from exc
            raise ModUpdateError(f"Error HTTP {exc.code}: {exc}") from exc
        except urllib.error.URLError as exc:  # pragma: no cover - red
            raise ModUpdateError(f"No se pudo conectar al portal de mods: {exc}") from exc
        except json.JSONDecodeError as exc:  # pragma: no cover - defensivo
            raise ModUpdateError(f"Respuesta inválida del portal de mods: {exc}") from exc

    def check_for_update(
        self,
        mod_name: str,
        current_version: str,
    ) -> ModUpdateInfo | None:
        """Comprueba si hay una versión más reciente del mod en el portal.

        Consulta el portal de Factorio para obtener la lista de releases y
        determina la última versión disponible, independientemente del modo
        de actualización configurado.
        """
        url = f"{MOD_PORTAL_API_BASE}/{mod_name}"
        try:
            data = self._fetch_json(url)
        except ModUpdateError as exc:
            # Si es error 403, el mod requiere autenticación; retornar info
            # con requires_auth=True para ofrecer re146.dev como alternativa.
            if "403" in str(exc) or "Acceso denegado" in str(exc):
                return ModUpdateInfo(
                    mod_name=mod_name,
                    current_version=current_version,
                    latest_version="0.0.0",
                    download_url=None,
                    file_name=f"{mod_name}.zip",
                    changelog=None,
                    sha1=None,
                    requires_auth=True,
                    download_url_fallback=self._build_re146_url(mod_name, current_version),
                )
            logger.warning(
                "No se pudo consultar actualización para %s: %s", mod_name, exc
            )
            return None

        releases = data.get("releases") or []
        if not releases:
            logger.warning("El mod %s no tiene releases publicados", mod_name)
            return None

        # Ordenar releases por versión semántica descendente para obtener la más reciente
        latest = max(releases, key=lambda r: version_key(r.get("version", "0.0.0")))
        latest_version = latest.get("version", "0.0.0")
        sha1 = latest.get("sha1")

        download_url: str | None = None
        requires_auth = False
        if latest.get("download_url"):
            full_url = self._build_download_url(latest["download_url"])
            if self.username and self.token:
                download_url = full_url
                requires_auth = True
            else:
                # Sin credenciales para Factorio. Si el modo es re146_dev,
                # usar re146.dev directamente (no requiere credenciales).
                if self.update_mode == "re146_dev":
                    download_url = self._build_re146_url(mod_name, latest_version)
                    requires_auth = False
                else:
                    download_url = None
                    requires_auth = True

        info_json = latest.get("info_json") or {}
        changelog = info_json.get("changelog")

        return ModUpdateInfo(
            mod_name=mod_name,
            current_version=current_version,
            latest_version=latest_version,
            download_url=download_url,
            file_name=latest.get("file_name", f"{mod_name}_{latest_version}.zip"),
            changelog=changelog,
            sha1=sha1,
            requires_auth=requires_auth,
            download_url_fallback=self._build_re146_url(mod_name, latest_version),
        )

    def download_mod(
        self,
        download_url: str,
        output_path: Path,
        base_dir: Path | None = None,
        expected_sha1: str | None = None,
    ) -> Path:
        """Descarga un mod desde una URL y opcionalmente verifica su SHA-1.

        Si se proporciona base_dir, output_path debe quedar dentro de él
        para evitar escritura fuera del directorio permitido (norma §25).
        """
        # Validar que el destino esté dentro del directorio permitido
        if base_dir is not None and not is_path_within(base_dir, output_path):
            raise SecurityError(
                f"Ruta de salida fuera del directorio permitido: {output_path}"
            )
        logger.info(f"Descargando desde: {download_url}")
        logger.info(f"Descargando a: {output_path}")
        logger.info(f"Directorio base: {base_dir}")
        logger.info(f"SHA1 esperado: {expected_sha1}")

        req = urllib.request.Request(download_url, headers={"User-Agent": USER_AGENT})

        logger.info(f"solicitud: {req}")

        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                if resp.status not in (200, 302):
                    raise ModUpdateError(
                        f"Descarga falló con código {resp.status}"
                    )
                data = resp.read()
        except urllib.error.HTTPError as exc:
            if exc.code == 403:
                raise ModUpdateError(
                    "Acceso denegado (403). El mod requiere cuenta de Factorio "
                    "con el juego comprado. Pruebe con https://re146.dev/factorio/mods/en"
                ) from exc
            raise ModUpdateError(f"Descarga falló con código {exc.code}") from exc
        except urllib.error.URLError as exc:  # pragma: no cover - red
            raise ModUpdateError(f"No se pudo descargar el mod: {exc}") from exc

        # Verificar SHA-1 si se proporciona
        if expected_sha1:
            actual_sha1 = hashlib.sha1(data).hexdigest()
            if actual_sha1.lower() != expected_sha1.lower():
                raise ModUpdateError(
                    f"SHA-1 no coincide: esperado {expected_sha1}, obtenido {actual_sha1}"
                )

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(data)
        logger.info("Mod descargado: %s", output_path)
        return output_path

    def update_mod(
        self,
        mod_name: str,
        current_version: str,
        mods_folder: Path,
        keep_backup: bool = False,
        update_info: ModUpdateInfo | None = None,
    ) -> ModUpdateInfo | None:
        """Actualiza un mod descargando e instalando la última versión.

        Si se proporciona update_info, se usa directamente sin volver a
        consultar el portal (evita consultas duplicadas y errores 404).
        """
        # Si no se proporciona update_info, consultar el portal
        if update_info is None:
            update_info = self.check_for_update(mod_name, current_version)
            if not update_info or not update_info.has_update:
                return None
        elif not update_info.has_update:
            return None

        # Determinar qué URL usar para descargar
        download_url = update_info.download_url
        if update_info.requires_auth and update_info.download_url_fallback:
            # Si requiere autenticación y no tenemos credenciales, usar re146.dev
            download_url = update_info.download_url_fallback
        elif not download_url and update_info.download_url_fallback:
            # Sin URL principal pero con fallback, usar el fallback
            download_url = update_info.download_url_fallback

        if download_url is None:
            raise ModUpdateError("No hay URL de descarga disponible para el mod")

        # Mostrar el link de descarga al usuario
        logger.info(f"Link de descarga: {download_url}")

        # Descargar e instalar
        try:
            self._download_and_install(
                mod_name, current_version, download_url, mods_folder, keep_backup, update_info
            )
        except ModUpdateError:
            raise

        return update_info

    def _download_and_install(
        self,
        mod_name: str,
        current_version: str,
        download_url: str,
        mods_folder: Path,
        keep_backup: bool,
        update_info: ModUpdateInfo,
    ) -> None:
        """Descarga e instala un mod dado su información de actualización.

        El archivo se escribe directamente dentro de mods_folder (el
        directorio de destino). Se valida que la ruta de salida quede
        dentro de mods_folder para evitar escritura fuera de ella
        (norma §25).
        """
        mods_folder = Path(mods_folder)
        mods_folder.mkdir(parents=True, exist_ok=True)

        target_path = mods_folder / update_info.file_name

        # Validar que el destino esté dentro del directorio de mods
        if not is_path_within(mods_folder, target_path):
            raise SecurityError(
                f"Ruta de destino fuera del directorio de mods: {target_path}"
            )

        # Copia de seguridad antes de sobrescribir
        if target_path.exists() and keep_backup:
            backup_path = Path(str(target_path) + ".bak")
            shutil.copy2(target_path, backup_path)
            logger.info("Copia de seguridad creada: %s", backup_path)

        self.download_mod(
            download_url,
            target_path,
            base_dir=mods_folder,
            expected_sha1=update_info.sha1,
        )

        logger.info("Mod actualizado: %s -> %s", mod_name, update_info.latest_version)
