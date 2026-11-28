#!/usr/bin/env python3
"""
Script de prueba independiente para descargar un mod usando ModUpdater.download_mod().

Uso:
    python3 test_descarga_mod.py
"""

import sys
from pathlib import Path

# Agregar el directorio del proyecto al path
import sys
sys.path.insert(0, '/run/media/handerson/0CD2ACE7D2ACD66C/Carreras/Programacion/GitHub/Proyectos_De_Software/Python/Mod_Maker')

from src.core.factorio_group.mod_updater import ModUpdater

# ============================================================================
# CONFIGURACIÓN DE PRUEBA
# ============================================================================

# URL de descarga (como se genera en el código real)
DOWNLOAD_URL = "https://mods-storage.re146.dev/DiscoScience/2.1.0.zip"

# Ruta de destino (como se proporciona por el usuario)
OUTPUT_PATH = Path("/home/handerson/Descargas/Test/sad")

# Directorio base para validación de path traversal
BASE_DIR = Path("/home/handerson/Descargas/Test")

# SHA-1 esperado (None si no se conoce)
EXPECTED_SHA1 = None

# ============================================================================

def main():
    print("=" * 70)
    print("PRUEBA DE DESCARGA DE MOD - Mod_Maker")
    print("=" * 70)
    print()
    
    print(f"URL de descarga: {DOWNLOAD_URL}")
    print(f"Ruta de salida: {OUTPUT_PATH}")
    print(f"Directorio base: {BASE_DIR}")
    print(f"SHA-1 esperado: {EXPECTED_SHA1}")
    print()
    
    # Crear el directorio padre si no existe
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    print(f"Directorio padre creado/verificado: {OUTPUT_PATH.parent}")
    
    # Mostrar si el destino ya existe
    if OUTPUT_PATH.exists():
        if OUTPUT_PATH.is_dir():
            print(f"ADVERTENCIA: El destino '{OUTPUT_PATH}' es un DIRECTORIO existente")
            print(f"   Esto causará IsADirectoryError al escribir")
        elif OUTPUT_PATH.is_file():
            print(f"ADVERTENCIA: El destino '{OUTPUT_PATH}' es un ARCHIVO existente")
        else:
            print(f"El destino '{OUTPUT_PATH}' existe pero no es archivo ni directorio")
    else:
        print(f"El destino '{OUTPUT_PATH}' no existe (se creará durante la descarga)")
    
    print()
    print("=" * 70)
    print("INICIANDO DESCARGA")
    print("=" * 70)
    
    # Crear instancia del updater
    updater = ModUpdater()
    
    try:
        result = updater.download_mod(
            download_url=DOWNLOAD_URL,
            output_path=OUTPUT_PATH,
            base_dir=BASE_DIR,
            expected_sha1=EXPECTED_SHA1,
        )
        
        print()
        print("=" * 70)
        print("DESCARGA EXITOSA")
        print("=" * 70)
        print(f"Archivo guardado en: {result}")
        print(f"Tamaño: {result.stat().st_size} bytes")
        print(f"Existe: {result.exists()}")
        
    except Exception as exc:
        print()
        print("=" * 70)
        print("ERROR EN LA DESCARGA")
        print("=" * 70)
        print(f"Tipo de error: {type(exc).__name__}")
        print(f"Mensaje: {exc}")
        print()
        print("Detalles del error:")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()
