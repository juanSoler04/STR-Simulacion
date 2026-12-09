"""Verifica suite, Tk y arranque desde otra carpeta; guarda evidencia reproducible."""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import re
import subprocess
import sys
import tempfile

RAIZ=Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida',type=Path,default=RAIZ/'docs/evidencia/gui')
    a=p.parse_args();a.salida.mkdir(parents=True,exist_ok=True)
    with (a.salida/'pruebas-completas.txt').open('w',encoding='utf-8') as f:
        r=subprocess.run([sys.executable,'-m','unittest','discover','-s','test','-v'],cwd=RAIZ,stdout=f,stderr=subprocess.STDOUT)
    pruebas=(a.salida/'pruebas-completas.txt').read_text(encoding='utf-8')
    if r.returncode:
        print(pruebas[-5000:]);raise SystemExit(r.returncode)
    codigo=f"""import sys
sys.path.insert(0,{str(RAIZ)!r})
import tkinter as tk
from source.gui_ransomworm import SimulacionGUI
root=tk.Tk();root.withdraw();app=SimulacionGUI(root)
app.caso_variable.set('E4-d3-c1');app.horizonte_variable.set('6')
assert app.cargar_experimento()
for _ in range(6):app.step()
assert app.tick==6 and not app.running
assert app.model.num_nodos==28
app.close()
print('Tk y catalogo correctos desde una carpeta externa.')
"""
    with tempfile.TemporaryDirectory() as carpeta:
        resultado=subprocess.run([sys.executable,'-c',codigo],cwd=carpeta,capture_output=True,text=True)
    (a.salida/'arranque-externo.txt').write_text(resultado.stdout+resultado.stderr,encoding='utf-8')
    if resultado.returncode:raise RuntimeError(resultado.stderr)
    entradas=['source/gui_ransomworm.py','source/gui_paneles.py','source/experimentos.py','source/diseno_experimental.py',
              'test/test_gui.py','requirements-gui.txt','herramientas/verificar_gui.py']
    cfg=Path(sys.prefix)/'pyvenv.cfg'
    evidencia=dict(pruebas=int(re.search(r'Ran (\d+) tests',pruebas).group(1)),resultado='OK',
        python=platform.python_version(),interprete=sys.executable,
        entorno_sin_paquetes_del_sistema=cfg.exists() and 'include-system-site-packages = false' in cfg.read_text(),
        dependencias={d.metadata['Name']:d.version for d in importlib.metadata.distributions()},
        arranque_desde_carpeta_externa=True,paridad_gui_cli='7 artefactos cientificos identicos; prueba E7',
        revision_visual='No incluida en este verificador; inspeccion de escritorio separada.',
        fuentes_sha256={n:hashlib.sha256((RAIZ/n).read_bytes()).hexdigest() for n in entradas})
    (a.salida/'validacion.json').write_text(json.dumps(evidencia,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(pruebas=evidencia['pruebas'],resultado='OK',arranque_externo=True,
        entorno_aislado=evidencia['entorno_sin_paquetes_del_sistema']),ensure_ascii=False))


if __name__=='__main__':main()
