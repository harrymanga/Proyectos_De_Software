# appimage-builder

![Python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)
![License](https://img.shields.io/badge/license-MIT-green)

Crea AppImages de forma automatizada, por CLI (Typer + Rich) o con un wizard
GUI de 7 pasos (PySide6 + MVVM). Soporta proyectos **Python**, **nativos**
(Rust, Go, CMake, Meson, Make) y **binarios precompilados** (incluido modo
árbol para apps portables con datos relativos).

## Instalación

```bash
pip install -e ".[dev,gui,build]"
```

O con los scripts por plataforma (ver `docs/usage.md`):

```bash
scripts/build-linux.sh
powershell -ExecutionPolicy Bypass -File scripts\build-windows.ps1
```

## Uso rápido

```bash
# CLI (por defecto)
./run.sh --cli [args...]   # crea .venv, instala el proyecto y ejecuta la CLI

# GUI (wizard de 7 pasos)
./run.sh --gui [args...]   # crea .venv, instala el proyecto y ejecuta la GUI

# Sin flag: por defecto se ejecuta la CLI (compatibilidad)
./run.sh --help            # muestra la ayuda de la CLI
```

En Windows:

```bat
rem CLI (por defecto)
run.bat --cli [args...]

rem GUI (wizard de 7 pasos)
run.bat --gui [args...]

rem Sin flag: por defecto se ejecuta la CLI
run.bat --help
```

Equivalente manual (con el proyecto instalado con `pip install -e .`):

```bash
# CLI
cd tu-proyecto
appimage-builder init                         # detecta y escribe [tool.appimage-builder]
appimage-builder init --appdir AppDir         # genera AppRun, .desktop, AppStream e icono sin construir
appimage-builder build                        # dist/<nombre>-<arch>.AppImage
appimage-builder validate --appdir AppDir     # valida el resultado
appimage-builder doctor                       # diagnostica el entorno

# GUI
appimage-builder-gui [proyecto/]              # wizard de 7 pasos: detecta, configura y construye
appimage-builder-gui [proyecto/]              # Paso 1: botón "Generar plantillas (AppRun, .desktop…)"
# Generar plantillas de AppDir (sin construir el AppImage)

Puedes generar los archivos base de un AppDir (AppRun, .desktop, metainfo e icono)
sin ejecutar el build completo:

```bash
# CLI
appimage-builder init --appdir AppDir

# GUI
appimage-builder-gui [proyecto/]
# Paso 1: clic en "Generar plantillas (AppRun, .desktop…)" y elige carpeta destino.
```

Esto crea `AppRun`, `<nombre>.desktop`, `<nombre>.metainfo.xml` y `<nombre>.png`
usando el nombre real de la carpeta del proyecto. Los archivos del proyecto
(binarios, DLLs, recursos) se empaquetan después con `appimage-builder build`.


Sin red, usa las herramientas vendorizadas en `tools/`:

```bash
appimage-builder build -p ./MiApp \
  --linuxdeploy ./tools/linuxdeploy-x86_64.AppImage \
  --appimagetool ./tools/appimagetool-x86_64.AppImage
```

Un AppImage puede exponer CLI y GUI a la vez (`--gui-entry-point`):

```bash
mi-app --version   # CLI
mi-app --gui       # GUI
```

## Documentación

- `docs/usage.md` — guía completa (comandos, configuración, hooks, GUI, troubleshooting)
- `docs/release.md` — versionado, CI y releases
- `tools/README.md` — herramientas offline vendorizadas
- `CHANGELOG.md` — cambios (detalle interno en `docs/interno/SESSION.md`)

## Desarrollo

```bash
python -m pytest tests/ -q            # 78 tests (marcadores: unit, integration, gui, slow)
python -m pytest tests/ -m "not slow" -q --cov --cov-report=term --cov-fail-under=60
ruff check src/ tests/ && ruff format --check src/ tests/
python -m mypy -p appimage_builder    # ratchet: bajar a 0 errores (ver CI typing)
tox                                   # matriz py311/py312 + lint
tox -e cov                            # coverage ratchet >=60%
tox -e typing                         # mypy
pre-commit install                    # hooks ruff + large-files
```

Estructura: `src/appimage_builder/` → `core/` (lógica compartida),
`cli/`, `gui/` (wizard MVVM), `builders/`, `bundler/`, `runtime/`,
`validators/`, `utils/`.

## Licencia

MIT — ver `LICENSE`.
