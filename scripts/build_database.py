# -*- coding: utf-8 -*-
"""
Orquestador: crea y puebla la base de datos sintética en el orden correcto.

Uso:
    python scripts/build_database.py
"""

import subprocess
import sys
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent

# El orden importa: tablas -> compras -> errores (dependen de compras) -> CX (depende de ambos).
PASOS = [
    "create_tables.py",
    "generate_compras.py",
    "generate_errores.py",
    "generate_cx.py",
]


def main():
    for script in PASOS:
        ruta = SCRIPTS_DIR / script
        print(f"\n▶ Ejecutando {script} ...")
        resultado = subprocess.run([sys.executable, str(ruta)])
        if resultado.returncode != 0:
            print(f"✖ Falló {script}. Abortando.", file=sys.stderr)
            sys.exit(resultado.returncode)
    print("\n✅ Base de datos generada correctamente.")


if __name__ == "__main__":
    main()
