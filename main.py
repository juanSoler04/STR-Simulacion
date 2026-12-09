"""Entrada unica de la simulacion: interfaz o corridas por consola."""
import argparse
from importlib import import_module
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        'modo', nargs='?', default='gui',
        choices=('gui', 'simular', 'comparar', 'experimentos', 'actualizaciones'),
        help='gui por defecto; cada modo de consola admite --help',
    )
    argumentos = list(sys.argv[1:] if argv is None else argv)
    # La ayuda posterior al modo pertenece a su comando.
    args = parser.parse_args(argumentos[:1])
    opciones = argumentos[1:]
    if args.modo == 'gui':
        parser.parse_args(argumentos)
        from source.gui_ransomworm import main as iniciar_gui
        return iniciar_gui()
    modulos = {
        'simular': 'source.mvp_ransomworm',
        'comparar': 'source.comparacion_automatica',
        'experimentos': 'herramientas.ejecutar_experimentos',
        'actualizaciones': 'herramientas.comparar_actualizaciones',
    }
    anterior = sys.argv
    try:
        sys.argv = [anterior[0], *opciones]
        return import_module(modulos[args.modo]).main()
    finally:
        sys.argv = anterior


if __name__ == '__main__':
    raise SystemExit(main())
