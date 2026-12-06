@echo off
REM run.bat — Punto de entrada único en Windows: crea .venv, instala y ejecuta.
REM Uso:
REM   run.bat [--cli|--gui] [args de appimage-builder]
REM   --cli  : ejecuta la interfaz de línea de comandos (por defecto)
REM   --gui  : ejecuta el wizard GUI (PySide6)
cd /d "%~dp0"
set MODE=cli
set ARGS=

:parse
if "%~1"=="" goto done
if "%~1"=="--cli" (
    set MODE=cli
    shift
    goto parse
)
if "%~1"=="--gui" (
    set MODE=gui
    shift
    goto parse
)
set ARGS=%ARGS% %~1
shift
goto parse

:done
if not exist ".venv\Scripts\python.exe" (
    where py >nul 2>&1
    if %errorlevel%==0 ( py -3 -m venv .venv ) else ( python -m venv .venv )
)
".venv\Scripts\python.exe" -m pip install -q --upgrade pip
".venv\Scripts\python.exe" -m pip install -q -e .

if "%MODE%"=="gui" (
    ".venv\Scripts\appimage-builder-gui.exe" %ARGS%
) else (
    ".venv\Scripts\appimage-builder.exe" %ARGS%
)
