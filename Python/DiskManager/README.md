# DiskManager

GUI interactiva para clonar discos, crear imágenes (`.img` / `.iso`) y reparar particiones en Linux.

## Requisitos

- Linux (Arch/Manjaro, Debian/Ubuntu, Fedora, openSUSE…)
- Python 3.8+
- PyQt6 (se instala automáticamente)
- Privilegios de `sudo` para operaciones de escritura en `/dev/sd*`
- Paquetes del sistema (declarados en `system-packages.txt`):
  - `util-linux` (`fdisk`, `lsblk`)
  - `coreutils` (`dd`)
  - `ntfs-3g` (`ntfsfix`)
  - `pv` (barra de progreso en clonación)

## Uso paso a paso

```bash
# 1. Entrar al directorio del proyecto
cd /ruta/a/DiskManager

# 2. Lanzar la aplicación (crea .venv, instala dependencias y ejecuta)
chmod +x run.sh
./run.sh
```

### Flujo dentro de la GUI

1. **Refrescar discos**: detecta todos los dispositivos de bloque con `lsblk` / `fdisk -l`.
2. **Seleccionar origen**: disco o partición de origen en el combo "Origen".
3. **Seleccionar destino**: disco o partición de destino en el combo "Destino".
4. **Tamaño de bloque**: selección de valores predefinidos recomendados (por defecto `4M`):

   | Valor | Uso recomendado |
   |---|---|
   | 512 bytes | Sector clásico / MBR. Lento para transferencias grandes. |
   | 4K (4096) | Predeterminado seguro, alineado con páginas de memoria y sectores físicos. Buen equilibrio. |
   | 16K (16384) | Transferencias mixtas pequeñas y medianas. |
   | 64K (65536) | Punto óptimo para discos duros y muchos SSD. |
   | 256K–1M | Lecturas/escrituras secuenciales grandes (imágenes, copias de seguridad) en SSD y matrices rápidas. |
   | 4M–16M | Copia de archivos muy grandes a través de NVMe o SAN rápidos. Cuidado con RAM y OOM en sistemas restringidos. |
5. **Ejecutar**: se muestra un diálogo de confirmación obligatorio antes de cualquier escritura.
6. **Log**: la salida del comando se muestra en tiempo real en el panel inferior.

### Operaciones disponibles

| Botón | Acción | Comando subyacente |
|---|---|---|
| Clonar disco | Origen → Destino | `sudo dd if=ORIGEN of=DESTINO bs=4M status=progress && sync` (progreso seleccionable: Ninguno / dd / pv) |
| Crear imagen | Disco/partición → `.img`/`.iso` | `sudo dd if=ORIGEN of=ARCHIVO bs=4M status=progress && sync` (progreso seleccionable: Ninguno / dd / pv) |
| Restaurar imagen | `.img`/`.iso` → Destino | `sudo dd if=ARCHIVO of=DESTINO bs=4M status=progress && sync` (progreso seleccionable: Ninguno / dd / pv) |
| Reparar disco | Partición NTFS | `sudo ntfsfix -d /dev/sdXN` |

## Qué esperar

- Al iniciar, se escanean los discos y se listan en una tabla. El disco del sistema (donde está `/`) aparece marcado y **bloqueado para escritura**.
- Antes de cualquier operación que escriba en un dispositivo, aparece un diálogo de confirmación advertiendo que los datos se perderán irreversiblemente.
- Durante la operación, el log muestra el progreso de `dd` en tiempo real.
- Al terminar, aparece un mensaje de éxito o error.

## Si algo falla

| Problema | Solución |
|---|---|
| `No se requieren privilegios de administrador` | Ejecute con `sudo ./run.sh` o asegúrese de que el usuario esté en el grupo `sudo`/`wheel`. |
| `comando no encontrado: pv` | Instale `pv`: `sudo pacman -S pv` (Arch) / `sudo apt install pv` (Debian/Ubuntu) / `sudo dnf install pv` (Fedora). |
| `PyQt6 no encontrado` | El `run.sh` lo instala automáticamente en `.venv`. Si falla, instale manualmente: `pip install PyQt6`. |
| `No se detectaron dispositivos de bloque` | Ejecute con privilegios suficientes para leer `/dev/*` y `/proc/mounts`. |
| La GUI no arranca | Verifique que tenga un servidor gráficos (X11/Wayland) ejecutándose. |

## Punto de entrada

- Lanzador: `run.sh` (recomendado, crea entorno y dependencias)
- Directo: `python3 -m src.main` (desde la raíz del proyecto, con `.venv` activado)

## Archivo temporal y compresión

- **Archivo temporal**: al marcar "Usar archivo temporal", la imagen se escribe primero en `<destino>.tmp` y solo se renombra al nombre final si la operación termina con éxito. Esto evita dejar archivos `.img`/`.iso` parciales o corruptos si se cancela la operación o falla el disco.
- **Compresión**: al marcar "Comprimir con gzip", la imagen se guarda comprimida con `gzip` (archivo `.img.gz` / `.iso.gz`), reduciendo el espacio de uso en disco. La compresión solo está disponible al crear imagen.

### Flujo de escritura segura

1. Se escribe primero en un archivo temporal (`.tmp`).
2. Si `dd`/`gzip` termina con éxito, se renombra al nombre final con `os.replace()` (operación atómica).
3. Si el usuario cancela o falla la operación, el archivo temporal se elimina y no queda un destino parcial.

## Punto de entrada
## Tests

El proyecto incluye tests automatizados en `tests/`. Ejecutar con pytest desde la raíz del proyecto:

```bash
cd /ruta/a/DiskManager
source .venv/bin/activate
pytest tests/
```

Los tests cubren:
- Internacionalización (idiomas, fallbacks, parámetros, claves completas).
- Detección de discos y funciones del sistema (`is_root`, `get_system_disk`).
- Regresión de seguridad: inyección de shell en operaciones de disco, validación de
  reparación de partición (disco del sistema y particiones montadas), y manejo de
  excepciones en el hilo de operación (`tests/test_regresion.py`).

## Idiomas

- Español (por defecto) e inglés.
- Cambiar desde la barra superior: Idioma → Español / English.
- Agregar un idioma: crear `src/lang/lang_<codigo>.json` (cero cambios de código).

## Seguridad

- Nunca se permite escribir en el disco del sistema.
- Origen y destino no pueden ser el mismo dispositivo.
- Los dispositivos montados se rechazan para operaciones de escritura, incluida la reparación.
- Se requiere confirmación explícita antes de cualquier `dd` o `ntfsfix` que escriba.
- Las operaciones de disco ya **no usan `shell=True`**: las rutas y el tamaño de bloque se pasan como argumentos separados a `dd`, eliminando el vector de inyección de comandos con privilegios de root.
- La operación "Reparar disco" ahora pasa por la misma validación de seguridad y diálogo de confirmación que clonar/crear/restaurar.
