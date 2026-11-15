# Mod_Maker

Herramienta multiplataforma para crear, editar y gestionar mods de videojuegos. Incluye soporte inicial para **Factorio** (motor personalizado en C++ con Allegro para gráficos) y está diseñada para extenderse a otros juegos mediante plugins.

## Características

- Crear mods nuevos para juegos soportados (Factorio: archivos `.zip` con `info.json`).
- Extraer contenido de mods existentes a una carpeta de trabajo editable.
- Reconstruir (reempaquetar) mods extraídos y modificados.
- Gestor de mods por juego: listar, instalar, desinstalar mods.
- **Depuración de mods (Debug Adapter):** iniciar, pausar, reanudar y detener sesiones de depuración Lua; gestionar variables y breakpoints; ver salida de consola.
- **Interfaz de línea de comandos (CLI):** operaciones por terminal con `mod-maker-<juego> <comando> [opciones]`, menú interactivo cuando no se especifica comando.
- Sistema de plugins para agregar soporte a otros juegos (Unity, Unreal, Source, PAK genérico, etc.).
- Interfaz gráfica con temas claro y oscuro explícitos.
- Internacionalización: español e inglés (idiomas adicionales mediante archivos JSON).
- Multiplataforma: Windows, macOS y Linux.

## Requisitos

- Python 3.11 o superior.
- PySide6 (se instala automáticamente con el lanzador).

## Instalación y uso (arranque sin fricción)

### Linux / macOS

```bash
cd Mod_Maker
chmod +x run.sh
./run.sh
```

### Windows

```powershell
cd Mod_Maker
run.bat
```

El lanzador `run.sh` / `run.bat` crea el entorno virtual, instala las dependencias y ejecuta la aplicación (norma §56 del sistema de ingeniería de software).

## Uso de la línea de comandos (CLI)

Además de la GUI, se puede usar la CLI para operaciones por terminal:

```bash
# Ejecutar el lanzador en modo CLI
./run.sh cli factorio <comando> [opciones]
```powershell
# En Windows con run.bat
run.bat cli factorio <comando> [opciones]
```


# O directamente con Python
python -m src.cli.mod_cli factorio <comando> [opciones]
```

Comandos disponibles:

| Comando | Descripción |
|---------|-------------|
| `create <nombre>` | Crear un mod nuevo |
| `extract <mod.zip>` | Extraer un mod a una carpeta |
| `rebuild <carpeta>` | Reconstruir un mod desde una carpeta |
| `install <mod.zip>` | Instalar un mod en la carpeta de mods |
| `uninstall <nombre>` | Desinstalar un mod |
| `list` | Listar mods instalados |
| `info <mod.zip>` | Mostrar información de un mod |
| `debug start <mod>` | Iniciar sesión de depuración |
| `debug pause <sesión>` | Pausar sesión de depuración |
| `debug resume <sesión>` | Reanudar sesión de depuración |
| `debug stop <sesión>` | Detener sesión de depuración |
| `debug list` | Listar sesiones activas |
| `variables set <sesión> <nombre> <valor>` | Establecer variable de depuración |
| `variables get <sesión> <nombre>` | Obtener valor de variable |
| `variables list <sesión>` | Listar variables de una sesión |
| `variables remove <sesión> <nombre>` | Eliminar variable |
| `breakpoints add <sesión> <archivo.lua> <línea>` | Agregar breakpoint |
| `breakpoints remove <sesión> <archivo.lua> <línea>` | Eliminar breakpoint |
| `breakpoints list <sesión>` | Listar breakpoints |

Si no se especifica comando, se muestra un menú interactivo.

## Depuración de mods

La herramienta incluye un Debug Adapter para Lua que permite:
- Iniciar, pausar, reanudar y detener sesiones de depuración.
- Establecer y eliminar puntos de interrupción en archivos `.lua`.
- Inspeccionar y modificar variables de depuración.
- Ver la salida de consola de la depuración.


## Distribución

Además del arranque con lanzador, se generan instaladores por sistema operativo:

- **Windows:** MSIX
- **macOS:** DMG
- **Linux:** AppImage / DEB

## Estructura del proyecto

```
Mod_Maker/
├── run.sh                 # Lanzador Linux/macOS
├── run.bat                # Lanzador Windows
├── requirements.txt       # Dependencias de Python
├── system-packages.txt    # Paquetes del sistema (si los hay)
├── pyproject.toml         # Configuración del proyecto
├── README.md              # Este archivo
├── CHANGELOG.md           # Registro de cambios
├── LICENSE
├── src/
│   ├── core/              # Lógica de negocio (config, mod, manager, extractor, builder, plugins, seguridad, i18n, logger)
│   ├── gui/               # Interfaz gráfica (ventana principal, temas, diálogos, widgets)
│   ├── lang/              # Traducciones (lang_es.json, lang_en.json, ...)
│   └── plugins/           # Plugins de juegos (factorio_group, unity_group, unreal_group, generic_pak)
├── data/                  # Plantillas y esquemas
├── tests/                 # Pruebas unitarias y de integración
├── docs/                  # Documentación (architecture, decisions/ADR, deployment, ...)
└── scripts/               # Scripts de utilidad
```

## Desarrollo

```bash
# Instalar dependencias de desarrollo
pip install -r requirements.txt
pip install pytest ruff mypy

# Ejecutar pruebas
pytest

# Ejecutar lint
ruff check src/ tests/

# Ejecuttype checking
mypy src/
```

## Internacionalización

Los idiomas están en `src/lang/lang_xx.json`. Para agregar un nuevo idioma:

1. Copiar `src/lang/lang_es.json` a `src/lang/lang_xx.json` (donde `xx` es el código del idioma).
2. Traducir todas las claves.
3. No es necesario modificar código (carga dinámica, norma §57).

## Seguridad

- Se valida todo tipo de entrada del usuario (rutas, nombres de archivo, metadatos).
- Se previene path traversal al extraer archivos de mods.
- Se bloquean extensiones potencialmente peligrosas (`.exe`, `.dll`, `.sh`, etc.).
- Los mods no se ejecutan; solo se gestionan como archivos de datos.

## Licencia

MIT License. Consulte el archivo `LICENSE`.
