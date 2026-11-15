# Changelog

## [Unreleased]

### Eliminado

- `src/core/mod.py`: `ModMetadata` y `Mod` duplicados de `src/core/factorio_mod.py` (norma §3 DRY, §11). `tests/unit/test_mod_metadata.py` ahora importa de `src.core.factorio_mod`.

### Cambiado

- `run.bat`: ahora soporta modo `cli` (`run.bat cli factorio <comando>`) al igual que `run.sh`, para ejecutar operaciones por terminal en Windows (RF-01, norma §56).
- `src/gui/widgets/edit_mod_tab.py`: extracción segura con prevención de path traversal y bloqueo de extensiones peligrosas (norma §25, ADR-004).
- `src/gui/widgets/edit_mod_tab.py`: textos de mensajes ahora usan `translate()` (i18n, norma §14).
- Código muerto eliminado: `_open_factorio_manager_old` en `main_window.py`, función interna `add_items` en `_populate_files_list`, `import re` duplicado dentro de tres métodos.
- CLI: opción "Desinstalar mod" añadida al menú interactivo con confirmación previa (operación destructiva, norma §25).
- `src/cli/mod_cli.py`: el menú interactivo llama `_ensure_mods_folder` antes de desinstalar y normaliza rutas completas al nombre del archivo.
- `src/plugins/factorio_group/factorio_plugin.py`: `uninstall_mod` rechaza nombres con rutas (`/`, `\`) para prevenir escritura fuera de la carpeta de mods (norma §25).
- CLI: al desinstalar, elegir "Volver al menú principal" regresa al menú interactivo en lugar de cerrar la aplicación (solo "Salir" cierra).
- CLI: tras configurar la carpeta de mods en `install`/`uninstall`, se muestran los mods instalados en esa carpeta.
- CLI: `install` verifica que el mod quedó en la carpeta de mods tras copiarlo (post-verificación).
- CLI: `uninstall` acepta nombre opcional y, si no se provee, selecciona desde lista interactiva de mods instalados; verifica que el mod ya no exista tras desinstalar.
- CLI: eliminado bloque duplicado e inalcanzable de `uninstall` en el menú interactivo.
- Plugin: `uninstall_mod(mod_name, keep_backup=False)` crea `.bak` solo si se solicita (norma §25, RF-10).
- CLI: `uninstall --keep-backup` conserva la copia de seguridad; sin el flag no se genera.
- CLI menú interactivo: pregunta "¿Conservar copia de seguridad (.bak) antes de eliminar?" tras confirmar la desinstalación.
- CLI: refactorizado para trabajar contra la interfaz genérica de plugins (`BasePlugin`) en lugar de acoplarse directamente a `FactorioPlugin`. Todos los comandos verifican capacidades con `hasattr` antes de operar, permitiendo usar cualquier juego (ej. `./run.sh cli minindustry <comando>`) sin modificar el CLI por cada juego nuevo.
- CLI: al ejecutar sin especificar juego (`./run.sh cli`), si hay varios plugins muestra un selector interactivo para elegir el juego; si hay solo uno, lo usa automáticamente.
- CLI: mensaje "[INFO] Plugin cargado: ..." se muestra ahora después de seleccionar el juego, no al iniciar el lanzador.
- Core: eliminado log "Plugin cargado" de `src/core/plugin_system.py` (se muestra solo en `main()` tras la selección).
- `src/core/mod_packager.py`: al generar el nombre del ZIP sin `mod_name` ni `mod_version`, usa el nombre de la carpeta fuente (ej. `mi-hu-h_1.0.2.zip`) en lugar de la versión del `info.json`, evitando nombres incorrectos.
- `src/plugins/factorio_group/factorio_plugin.py` y `src/gui/widgets/edit_mod_tab.py`: al extraer un mod, detecta si todos los miembros del ZIP comparten una carpeta raíz común y la elimina del path interno **solo si el nombre del destino coincide con esa carpeta**, evitando carpetas anidadas dobles; si el destino es diferente, se preserva la estructura original del ZIP.
- GUI (`src/gui/widgets/mods_explorer_panel.py`): menú contextual con clic derecho sobre la lista de mods instalados para instalar, desinstalar y renombrar mods (norma §25).
- Núcleo (`src/core/mod_updater.py`): nueva clase `ModUpdater` que consulta `https://mods.factorio.com/api/mods/{name}` para verificar versiones más recientes y descargar actualizaciones con validación SHA-1.
- CLI: comando `update` para actualizar mods desde el portal oficial de Factorio (`mod-maker factorio update <nombre>`), con selección interactiva desde lista si no se especifica nombre, y opción `--keep-backup` para conservar copia de seguridad.
- GUI: menú contextual con clic derecho sobre la lista de mods incluye opción "Actualizar mod" para verificar e instalar actualizaciones desde el portal de Factorio.
- GUI (`src/gui/main_window.py`): menú "Cuenta de Factorio" en Configuración para guardar usuario y token de Factorio (para descargar mods que requieran autenticación).
- `mod_updater.py`: si la descarga falla con 403 (requiere cuenta de Factorio), informa al usuario que puede usar `https://re146.dev/factorio/mods/en` como alternativa para descargar mods gratuitos.

## [0.2.0] - 2026-11-07

### Añadido

- **Debug Adapter (Fase 9):**
  - `src/core/debug_adapter.py`: interfaz base `DebugAdapter`, `DebugSession`, `Breakpoint`
  - `src/core/lua_debugger.py`: implementación `LuaDebugAdapter` (detección de líneas ejecutables, breakpoints, variables, output de consola)
  - `src/plugins/factorio_group/factorio_plugin.py`: integración de debug (create/start/pause/resume/stop_debug, set/remove_debug_breakpoint, get/set/remove_debug_variable, get_debug_output, debug_adapter property, is_debug_supported delegado)
  - `src/gui/dialogs/debug_console_dialog.py`: consola de depuración GUI con selector de mod, controles Iniciar/Pausar/Reanudar/Detener, consola de salida, lista de breakpoints y panel de variables
  - Tests: `tests/unit/test_debug_adapter.py` (9 tests), `tests/unit/test_lua_debugger.py` (10 tests)
- **CLI mejorado (Fase 10):**
  - `src/cli/mod_cli.py`: reescrito completamente con comandos `debug`, `variables`, `breakpoints`
  - Menú interactivo consciente del estado: opciones dinámicas según si hay sesión de depuración activa
  - Submenú de depuración unificado (Iniciar/Pausar/Reanudar/Detener/Ver salida/Variables/Breakpoints)
  - Gestión de mod duplicado al instalar (reemplazar / renombrar / cancelar)
  - Reconstruir mod con ruta de salida ZIP opcional
  - Preguntar repetir / volver al menú / salir después de cada operación
  - Validación de nombre de mod con mensaje explícito sobre espacios y caracteres especiales
  - Barras de progreso (tqdm) en operaciones largas, estilos con emojis, tabla de información de mods

### Cambiado

- `FactorioPlugin.extract()`: detección mejorada de carpeta raíz en ZIPs sin entradas de directorio explícitas (usa `os.path.commonprefix`), evitando carpetas anidadas dobles al extraer
- `FactorioPlugin.install_mod()`: lanza `ModAlreadyInstalledError` si el archivo origen y destino son el mismo, para manejarlo en la CLI
- Mensaje de validación de nombre de mod: menciona explícitamente que no se permiten espacios ni caracteres especiales

## [0.1.0] - 2026-10-24

### Añadido

- Estructura inicial del proyecto `Mod_Maker`.
- Núcleo multiplataforma: configuración (TOML), internacionalización (es/en), logging, seguridad.
- Plugin de Factorio: extraer, reconstruir, validar y leer metadatos de mods `.zip` con `info.json`.
- Interfaz gráfica base con PySide6: menús (Archivo, Juegos, Mods, Configuración, Ayuda), temas claro/oscuro explícitos, barra de estado.
- Lanzadores `run.sh` y `run.bat` para arranque sin fricción.
- Pruebas unitarias y de integración (config, i18n, seguridad, metadatos, plugin de Factorio).
- Documentación: README operativo, CHANGELOG, plantillas de ADR.
