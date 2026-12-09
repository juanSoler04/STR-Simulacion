r"""Captura reproducible del MVP actual, sin importar Tkinter.

Ejecutar desde la raiz: .\.venv\Scripts\python.exe herramientas/registrar_base.py
No sobrescribe una captura existente; usar --salida para otra captura.
"""

import argparse
from collections import Counter
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from source.mvp_ransomworm import RedSimpleMVP


def historial():
    modelo = RedSimpleMVP(seed=42)
    filas = []
    for tick in range(11):
        estados = {str(a.pos): a.state for a in modelo.agents}
        filas.append({"tick": tick, "equipos": estados,
                      "conteos": dict(Counter(estados.values()))})
        if tick < 10:
            modelo.step()
    return filas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path,
                        default=RAIZ / 'docs/evidencia/paso0/base')
    args = parser.parse_args()
    args.salida.mkdir(parents=True, exist_ok=False)

    def guardar(nombre, valor):
        (args.salida / nombre).write_text(valor, encoding='utf-8')

    def git(*argumentos):
        return subprocess.check_output(['git', *argumentos], cwd=RAIZ).decode('utf-8')

    guardar('git-status.txt', git('status', '--short', '--untracked-files=all'))
    guardar('cambios-tracked.patch', git('diff', '--binary', 'HEAD'))
    archivos = [*RAIZ.glob('*.py'), *RAIZ.joinpath('source').rglob('*.py'), *RAIZ.glob('requirements*.txt'),
                RAIZ / '.gitignore', *sorted((RAIZ / 'test').glob('*.py')),
                *sorted((RAIZ / 'escenarios').rglob('*.json'))]
    hashes = {}
    for archivo in archivos:
        relativo = archivo.relative_to(RAIZ)
        destino = args.salida / 'fuentes' / relativo
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(archivo, destino)
        hashes[relativo.as_posix()] = hashlib.sha256(archivo.read_bytes()).hexdigest()
    primero = historial()
    assert primero == historial(), 'Historial no reproducible'
    assert all(sum(f['conteos'].values()) == 5 for f in primero)
    assert 'tkinter' not in sys.modules, 'El modelo importa Tkinter'
    guardar('historial.json', json.dumps(primero, indent=2, ensure_ascii=False))
    modelo_actual = RedSimpleMVP(seed=42)
    for _ in range(10):
        modelo_actual.step()
    guardar('historial-atributos.json', json.dumps(modelo_actual.historia, indent=2, ensure_ascii=False))
    guardar('entorno.json', json.dumps({
        'python': sys.version, 'ejecutable': sys.executable,
        'base_prefix': sys.base_prefix, 'plataforma': platform.platform(),
        'revision_git': git('rev-parse', 'HEAD').strip(),
        'version_modelo': RedSimpleMVP.VERSION,
        'version_aleatoria': RedSimpleMVP.VERSION_ALEATORIA,
        'configuracion_propagacion': modelo_actual.propagador.config,
        'paquetes_instalados': sorted(
            f'{d.metadata["Name"]}=={d.version}'
            for d in importlib.metadata.distributions()),
        'sha256_fuentes': hashes,
        'configuracion': dict(seed=42, num_nodos=5, prob_vulnerabilidad=0.4,
                              prob_infeccion=0.6, prob_defensa_it=0.2, tiempo_t=3,
                              latencia=1, propaga_cifrado=False),
        'ticks': 10, 'repeticiones_identicas': 2, 'importa_tkinter': False,
    }, indent=2, ensure_ascii=False))
    print(f'Base guardada en {args.salida}; dos historiales identicos, poblacion 5.')


if __name__ == '__main__':
    main()
