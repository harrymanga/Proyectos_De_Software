Revisión del proyecto Mod_Maker

He explorado el repositorio completo en  
/run/media/handerson/0CD2ACE7D2ACD66C/Carreras/Programacion/GitHub/Proyectos_De_Software/Python/Mod_Maker,  
leído configuración, documentación, ADR, código fuente, tests y ejecutado la suite de pruebas. A  
continuación el informe consolidado.

1.  Resumen ejecutivo

Mod_Maker es una herramienta multiplataforma (Python 3.11+ / PySide6) para crear, editar, extraer,  
reconstruir y gestionar mods de Factorio (.zip con info.json), con arquitectura núcleo + plugins extensible  
a otros juegos (Unity, Unreal, PAK genérico). Incluye GUI con temas claro/oscuro, CLI interactiva,  
internacionalización es/en, depuración Lua (Debug Adapter), gestor de mods, actualizador desde el portal de  
Factorio y validación de seguridad (path traversal, extensiones peligrosas).

┌────────────────────────────────┬─────────────────────────────────────────────────────────────────────────┐
│ Métrica │ Valor │
├────────────────────────────────┼─────────────────────────────────────────────────────────────────────────┤
│ Lenguaje │ Python 3.11+ │
├────────────────────────────────┼─────────────────────────────────────────────────────────────────────────┤
│ Versión del proyecto │ 0.1.0 (pyproject.toml) │
├────────────────────────────────┼─────────────────────────────────────────────────────────────────────────┤
│ Licencia │ MIT │
├────────────────────────────────┼─────────────────────────────────────────────────────────────────────────┤
│ Tests │ 97 totales: 95 pasan, 2 fallan │
├────────────────────────────────┼─────────────────────────────────────────────────────────────────────────┤
│ Líneas aprox. de código fuente │ ~7 000 (sin tests ni venv) │
├────────────────────────────────┼─────────────────────────────────────────────────────────────────────────┤
│ Juegos soportados │ Factorio (plugin completo); Unity/Unreal/generic_pak = placeholders │
│ │ vacíos │
├────────────────────────────────┼─────────────────────────────────────────────────────────────────────────┤
│ Idiomas │ español (default), inglés │
└────────────────────────────────┴─────────────────────────────────────────────────────────────────────────┘

Estado general: funcional y bien estructurado, pero con dos tests rotos, importaciones puente/redirecciones  
confusas, carpetas de juego vacías y distribución (instaladores MSIX/DMG/AppImage) no implementada (RF-07  
del plan).

────────────────────────────────────────────────────────────────────────────────

2.  Estructura del proyecto

```
Mod_Maker/
├── run.sh / run.bat              # Lanzadores (arranque sin fricción, crea .venv e instala deps)
├── pyproject.toml                # Empaquetado setuptools, entry points, ruff, mypy
├── requirements.txt              # PySide6==6.12.0, toml, Pillow, rich, pyfiglet, questionary, colorama,
tqdm
├── system-packages.txt           # Vacío (comentarios solamente)
├── README.md, CHANGELOG.md, PLAN_MOD_MAKER.md, LICENSE
├── conftest.py                   # Inserta src/ en sys.path para pytest
├── src/
│   ├── core/                     # Núcleo multiplataforma (config, i18n, logger, security, mod_packager,
debug_adapter, lua_debugger, mod_updater, worker, plugin_system, factorio_group)
│   ├── cli/                      # CLI (main_cli, menu, parsers, helpers, commands/*, factorio_group vacío)
│   ├── gui/                      # PySide6 (main_window, dialogs, widgets, themes, factorio_group con
diálogos)
│   ├── lang/                     # i18n (lang_es.json, lang_en.json; factorio_group vacío)
│   └── plugins/                  # base_plugin + factorio_group/factorio_plugin (completo); otros vacíos
├── data/templates/               # info_json_example.json, esquema JSON
├── tests/unit/ y tests/integration/
└── docs/decisions/               # ADR-001..004
```

Nota: hay un .venv/ (entorno virtual ya creado) y **pycache** por todas partes. No hay .gitignore ni  
configuración de CI (no se encontró .github/, .pre-commit-config.yaml, etc.). El lanzador run.sh/run.bat  
gestiona el venv por fuera de CI.

────────────────────────────────────────────────────────────────────────────────

3.  Stack tecnológico (coherente con ADR-002)

┌───────────────────┬────────────────────────────────────────┬─────────────────────────────────────────────┐
│ Capa │ Tecnología │ Decisión │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ Lenguaje │ Python 3.11+ │ pyproject requires-python = ">=3.11" │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ GUI │ PySide6 6.12.0 │ src/gui/main_window.py, temas QSS │
│ │ │ explícitos │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ Empaquetado │ setuptools + entry points │ factorio-mod-maker y mod-maker scripts │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ Config │ TOML (~/.mod_maker/config.toml) │ src/core/config.py │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ i18n │ JSON dinámico (src/lang/lang_xx.json) │ src/core/i18n.py, singleton i18n │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ Seguridad │ pathlib.resolve + lista de extensiones │ src/core/security.py │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ I/O no bloqueante │ QRunnable / QThreadPool │ src/core/worker.py │
├───────────────────┼────────────────────────────────────────┼─────────────────────────────────────────────┤
│ Tests │ pytest │ 97 tests │
└───────────────────┴────────────────────────────────────────┴─────────────────────────────────────────────┘

────────────────────────────────────────────────────────────────────────────────

4.  Funcionalidad por área

### Núcleo (src/core/)

- config.py — ConfigManager con sección factorio_account (username/token), clear_pycache(), getters  
  tipificados.
- i18n.py — I18nManager con carga dinámica, fallback es→en, translate(), validate_keys().
- logger.py — logger a archivo (~/.mod_maker/logs/mod_maker.log) + consola INFO.
- security.py — is_path_within, validate_extraction_target, is_dangerous_extension, validate_mod_name,  
  DANGEROUS_EXTENSIONS = {.exe,.dll,.so,.dylib,.bat,.sh,.ps1,.cmd}.
- mod_packager.py — build_mod_zip() unificado (norma DRY §3), valida info.json, campos requeridos, envuelve  
  siempre en carpeta contenedora, bloquea extensiones peligrosas.
- plugin_system.py — PluginSystem descubre plugins en src/plugins/, instancia la subclase de BasePlugin,  
  list_plugins()/get_plugin().
- debug_adapter.py / lua_debugger.py — DebugAdapter, DebugSession, Breakpoint, LuaDebugAdapter (detección de
  líneas ejecutables Lua, breakpoints, variables, output; infraestructura base sin conexión real a  
  mobdebug).
- mod_updater.py — ModUpdater consulta https://mods.factorio.com/api/mods/{name}, descarga con verificación  
  SHA-1, fallback re146.dev ante 403, requires_auth.
- factorio_group/factorio_mod.py — ModMetadata, FactorioMod, PrototypeItem, PrototypeTechnology, patrón de  
  nombre ^[a-z0-9][a-z0-9-]*[a-z0-9]$.
- factorio_group/factorio_mod_validator.py — FactorioValidator, SUPPORTED_FACTORIO_VERSIONS =  
  ("1.1","2.0","2.1"), validate_metadata, validate_zip.
- Puentes (DEPRECATED/redirección): src/core/factorio_mod.py, src/core/factorio_validator.py,  
  src/core/factorio_export.py re-exportan desde factorio_group/ y plugins/factorio_group/. src/core/mod.py  
  fue eliminado (no commiteado).

### Plugin Factorio (src/plugins/factorio_group/factorio_plugin.py, ~590 líneas)

FactorioPlugin(GamePlugin) con game_id = "factorio":

- Detección de carpeta de mods por SO (Windows %APPDATA%/Factorio/mods, macOS ~/Library/..., Linux  
  ~/factorio/mods y ~/.local/share/factorio/mods).
- validate, validate_folder, get_metadata, extract (detección de carpeta raíz común, prevención path  
  traversal, bloqueo extensiones), build (vía build_mod_zip), install_mod (con ModAlreadyInstalledError,  
  copia .bak), uninstall_mod(keep_backup=False), list_installed_mods, detect_conflicts (duplicados,  
  dependencias faltantes), check_dependencies.
- Depuración: debug_adapter property, is_debug_supported, delega a LuaDebugAdapter.

### CLI (src/cli/)

- mod_cli.py → main_cli.py:main() — selecciona juego (selector interactivo si varios plugins), crea parser,  
  ejecuta comando o menú interactivo.
- main_cli.py — COMMAND_HANDLERS con  
  create/extract/rebuild/install/uninstall/update/list/info/debug/variables/breakpoints*. Llama  
  clear_pycache() al inicio, logo ASCII con pyfiglet.
- menu.py — _interactive_menu(plugin, plugin_system, game_id) con submenú de depuración unificado, gestión  
  de duplicados al instalar, barras de progreso tqdm, confirmación en operaciones destructivas.
- parsers.py — subparsers para todos los comandos.
- helpers.py — print_error/info/ok/header/table, _ask_continue_or_return.
- commands/*.py — un módulo por comando.

### GUI (src/gui/)

- main_window.py — MainWindow tipo IDE (explorador izquierdo + pestañas derecho), WorkerThread (QThread)  
  para I/O, menús (Archivo/Juegos/Mods/Configuración/Ayuda), temas claro/oscuro,  
  _show_factorio_account_dialog() (credenciales Factorio), _ensure_mods_folder().
- dialogs/* — crear/extraer/reconstruir/exportar/editar mod, consola debug, editor Lua, game path, factorio  
  manager, new item, sprite sheet, tweaks.
- widgets/* — edit_mod_tab, extract_mod_tab, rebuild_mod_tab, mods_explorer_panel (menú contextual clic  
  derecho: instalar/extraer/actualizar/desinstalar/renombrar), mod_operations_panel, lua_completer.
- themes/dark.qss, light.qss — temas explícitos (RF-02).
- factorio_group/ — factorio_manager_dialog.py, game_path_dialog.py.

### Internacionalización

lang_es.json y lang_en.json completos (incluye claves dialog.mod.update etc.). Los directorios  
lang/factorio_group/, unity_group/, unreal_group/, generic_pak/ existen pero están vacíos.

────────────────────────────────────────────────────────────────────────────────

5.  Estado de las pruebas

Ejecuté pytest tests/:

```
2 failed, 95 passed in 0.28s
```

Tests que fallan (tests/unit/test_factorio_validator.py):

┌─────────────────────────────────────┬──────────┬─────────────────────────────────────────────────────────┐
│ Test │ Fallo │ Causa probable │
├─────────────────────────────────────┼──────────┼─────────────────────────────────────────────────────────┤
│ test_validate_metadata_invalid_fact │ assert │ FactorioValidator.validate_metadata no rechaza │
│ orio_version │ False │ factorio_version = "99.0" aunque │
│ │ │ SUPPORTED_FACTORIO_VERSIONS = ("1.1","2.0","2.1") │
├─────────────────────────────────────┼──────────┼─────────────────────────────────────────────────────────┤
│ test_validate_metadata_forbidden_ch │ assert │ validate_metadata no rechaza nombre "Bad/Name" con │
│ ars │ False │ carácter prohibido │
└─────────────────────────────────────┴──────────┴─────────────────────────────────────────────────────────┘

Esto es una regresión real: el validador declara versiones soportadas y un patrón de nombre, pero  
validate_metadata() no las aplica. Los otros 95 tests pasan, incluyendo seguridad, packager, factorio plugin
(integración), debug adapter, lua debugger, config, i18n, syntax highlighter, tweak generator, mod template,
prototype generator.

El informe de auditoría previo (2026-11-13) reportaba 97 pasando; ahora hay 2 rotos, lo que indica  
regressión posterior o tests agregados que aún no pasan.

────────────────────────────────────────────────────────────────────────────────

6.  Brechas: plan vs código implementado

Comparando PLAN_MOD_MAKER.md, el Informe_de_Auditoría_Mod_Maker.md y el código actual:

### Crítico / funcional

1.  Dos tests rotos en el validador de Factorio (versión y caracteres prohibidos no se validan). Afecta RF-11
    (validación de entradas).
2.  Archivos puente/redirecciones en src/core/: factorio_mod.py, factorio_validator.py, factorio_export.py  
    son re-exports; mod.py eliminado. Genera confusión sobre la fuente de verdad (auditoría §4).
3.  main_cli.py:104 usa create_parser(juego_id) — la variable se llama juego_id pero el parámetro es game_id;
    funciona por coincidencia de nombre local, pero es frágil y poco claro.

### Medio / mantenibilidad

4.  Carpetas placeholder vacías: gui/factorio_group/, cli/factorio_group/, lang/factorio_group/, y  
    gui/cli/lang/plugins para unity_group, unreal_group, generic_pak están vacías (**init**.py solo). Son  
    aceptables para MVP solo-Factorio, pero incumplen la estructura del plan §6.2.
5.  Sin .gitignore ni CI: no hay protección contra commitear .venv/, **pycache**, .pyc; no hay pipeline de  
    pruebas/lint automatizado.
6.  Sin instaladores (MSIX/DMG/AppImage): incumple RF-07 (distribución). El README los promete pero no  
    existen scripts de build.
7.  lua_debugger.py es infraestructura base: no hay conexión real a un debugger Lua remoto (mobdebug); las  
    operaciones start/pause/resume/stop devuelven True simulado. Documentado como tal, pero debe quedar claro
    para el usuario.

### Bajo / documentación

8.  ADR-001..004 existen pero con contenido genérico (no se verificó profundidad real; auditoría §6.2).
9.  Changelog [Unreleased] describe cambios ya en código (update, backup, CLI refactorizado, etc.) —  
    coherente, pero falta un tag/versión de release.
10. system-packages.txt vacío — incoherente con PySide6 en sistemas donde Qt no esté instalado (el lanzador  
    no instala paquetes de sistema).

────────────────────────────────────────────────────────────────────────────────

7.  Fortalezas y debilidades

### Fortalezas

- Arquitectura modular núcleo + plugins con dependencias acíclicas (ADR-001, norma §10).
- Seguridad bien pensada: path traversal, extensiones peligrosas, validación de nombres de mod.
- i18n dinámica es/en sin cambios de código para agregar idiomas.
- 95 de 97 tests pasando, cobertura de núcleo, seguridad, packager, plugin Factorio, debug.
- Lanzadores run.sh/run.bat con venv automático (arranque sin fricción, RF-01).
- CLI y GUI paralelas con mismos comandos; CLI desacoplada de Factorio vía hasattr (soporta cualquier juego  
  sin tocar CLI).

### Debilidades críticas

- 2 tests rotos en test_factorio_validator.py (validador no aplica sus propias reglas).
- Redirecciones/puentes en src/core/ que ocultan la fuente de verdad.
- Sin CI, sin .gitignore, sin instaladores de distribución.
- Placeholders de juegos vacíos que falsifican soporte multijuego.

────────────────────────────────────────────────────────────────────────────────

8.  Recomendaciones prioritarias

┌────────────┬───────────────────────────────────────┬──────────────────────────────────┬──────────────────┐
│ Prioridad │ Acción │ Archivo(s) │ Riesgo si no se │
│ │ │ │ hace │
├────────────┼───────────────────────────────────────┼──────────────────────────────────┼──────────────────┤
│ 1 │ Implementar validación de │ src/core/factorio_group/factorio │ RF-11 │
│ (crítico) │ factorio_version contra │ _mod_validator.py │ incumplido; mods │
│ │ SUPPORTED_FACTORIO_VERSIONS y │ │ con metadatos │
│ │ caracteres prohibidos en nombre en │ │ inválidos pasan │
│ │ FactorioValidator.validate_metadata │ │ validación │
├────────────┼───────────────────────────────────────┼──────────────────────────────────┼──────────────────┤
│ 1 │ Corregir los 2 tests rotos o el │ tests/unit/test_factorio_validat │ Suite roja en CI │
│ (crítico) │ validador (uno de los dos debe ceder) │ or.py / validador │ │
├────────────┼───────────────────────────────────────┼──────────────────────────────────┼──────────────────┤
│ 2 │ Eliminar archivos puente o │ src/core/factorio_mod.py, │ Confusión de │
│ │ documentarlos como re-exports; │ factorio_validator.py, │ mantenimiento │
│ │ unificar importaciones hacia │ factorio_export.py │ (auditoría §4) │
│ │ src/core/factorio_group/ y │ │ │
│ │ src/plugins/factorio_group/ │ │ │
├────────────┼───────────────────────────────────────┼──────────────────────────────────┼──────────────────┤
│ 2 │ Añadir .gitignore (.venv/, │ raíz │ Commitear basura │
│ │ **pycache**/, *.pyc, .mod_maker/) │ │ de entorno │
├────────────┼───────────────────────────────────────┼──────────────────────────────────┼──────────────────┤
│ 3 │ Añadir CI mínima (GitHub Actions: │ .github/workflows/ │ Sin detección de │
│ │ pytest + ruff + mypy) │ │ regresiones │
├────────────┼───────────────────────────────────────┼──────────────────────────────────┼──────────────────┤
│ 3 │ Completar o eliminar los placeholders │ gui/, cli/, lang/, plugins/ │ Estructura falsa │
│ │ vacíos de unity/unreal/generic_pak │ │ del plan §6.2 │
├────────────┼───────────────────────────────────────┼──────────────────────────────────┼──────────────────┤
│ 4 │ Implementar empaquetado de │ scripts/build │ RF-07 incumplido │
│ │ instaladores (PyInstaller/Nuitka + │ │ │
│ │ MSIX/DMG/AppImage) o quitar la │ │ │
│ │ promesa del README │ │ │
└────────────┴───────────────────────────────────────┴──────────────────────────────────┴──────────────────┘

────────────────────────────────────────────────────────────────────────────────

9.  Conclusión

Mod_Maker es un proyecto sólido en sus cierres de arquitectura (núcleo + plugins, seguridad, i18n, CLI/GUI  
paralelas, tests) y cercano a un MVP funcional para Factorio. Los únicos bloqueos funcionales reales son los
dos tests rotos del validador de Factorio y las redirecciones de src/core/ que dificultan el mantenimiento.  
Todo lo restante (instaladores, CI, juegos adicionales) es trabajo de extensión/plataforma, no bloquea el  
uso actual.

Si el objetivo es llevar el proyecto a un estado "listo para usar", el orden correcto es: (1) reparar el  
validador y los tests, (2) limpiar los puentes de src/core/, (3) agregar .gitignore y CI mínima. Con eso, el
MVP de Factorio queda estable.
