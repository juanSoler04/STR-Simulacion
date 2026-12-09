"""La entrada publica funciona desde un directorio externo."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


RAIZ = Path(__file__).resolve().parents[1]


class EntradaTests(unittest.TestCase):
    def test_simular_desde_otra_carpeta(self):
        with tempfile.TemporaryDirectory() as carpeta:
            resultado = subprocess.run(
                [sys.executable, '-B', str(RAIZ / 'main.py'), 'simular',
                 '--escenario', str(RAIZ / 'escenarios/empresa_base.json'), '--ticks', '1'],
                cwd=carpeta, capture_output=True, text=True, timeout=60,
            )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn('Tick  1', resultado.stdout)

    def test_gui_desde_otra_carpeta(self):
        codigo = '''import runpy
import tkinter as tk
original = tk.Tk
def crear():
    root = original()
    root.withdraw()
    root.after(200, root.destroy)
    return root
tk.Tk = crear
runpy.run_path(MAIN, run_name="__main__")
'''.replace('MAIN', repr(str(RAIZ / 'main.py')))
        # run_path no agrega la carpeta del script a sys.path como python main.py.
        codigo = f'import sys; sys.path.insert(0, {str(RAIZ)!r})\n' + codigo
        with tempfile.TemporaryDirectory() as carpeta:
            resultado = subprocess.run(
                [sys.executable, '-B', '-c', codigo], cwd=carpeta,
                capture_output=True, text=True, timeout=60,
            )
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
