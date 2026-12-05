"""
Simuladores interactivos de señales.

Para ejecutar:
    python main.py

Se abre una sola ventana con el menú principal. Desde cualquier simulador
se regresa al menú con el botón «⌂ Menú principal».
"""

import os
import sys

# Permite ejecutar main.py desde cualquier carpeta
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from aplicacion import Aplicacion


def main():
    Aplicacion("menu").ejecutar()


if __name__ == "__main__":
    main()
