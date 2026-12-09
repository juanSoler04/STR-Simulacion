"""Reproduce controles del mecanismo abstracto v5; conserva capturas anteriores."""
import argparse
from copy import deepcopy
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from source.escenarios_red import leer_escenario
from source.mvp_ransomworm import RedSimpleMVP


def capturar(nombre, config, **opciones):
    parametros = dict(seed=42, prob_infeccion=1, prob_defensa_it=0,
                      tiempo_t=10, latencia=1, propaga_cifrado=False)
    parametros.update(opciones)
    m = RedSimpleMVP(escenario=config, **parametros)
    for _ in range(4):
        m.step()
    for registro in [e for e in m.eventos if e['tipo'] == 'presupuesto_propagacion']:
        eventos = [e for e in m.eventos if e['tick'] == registro['tick'] and e.get('origen') == registro['origen']]
        for tipo, campo in [('descubrimiento', 'descubrimientos'), ('intento', 'intentos')]:
            assert len([e for e in eventos if e['tipo'] == tipo]) == registro[campo]
            assert registro[campo] <= registro['limite_' + ('descubrimiento' if tipo == 'descubrimiento' else 'intentos')]
    assert all(len(f['equipos']) == m.num_nodos for f in m.historia)
    return dict(nombre=nombre, configuracion=m.G.graph['escenario'], parametros=parametros,
                historia=m.historia, eventos=m.eventos, programados=m.programados)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path,
                        default=RAIZ / 'docs/evidencia/paso5/propagacion.json')
    args = parser.parse_args()
    directorio = RAIZ / 'escenarios/minimos'
    descubrimiento = leer_escenario(directorio / 'descubrimiento_limitado.json')
    conocido = leer_escenario(directorio / 'propagacion_conocida.json')
    protegido = deepcopy(descubrimiento)
    protegido['equipos'][1]['estado']['vulnerable'] = False
    limpio = deepcopy(descubrimiento)
    limpio['equipos'][0]['estado']['infeccion'] = 'LIMPIO'
    casos = [capturar('descubrimiento-y-exito', descubrimiento),
             capturar('probabilidad-cero', descubrimiento, prob_infeccion=0),
             capturar('protegido', protegido), capturar('sin-infectado', limpio),
             capturar('cache-explicita', conocido),
             capturar('destino-inexistente', leer_escenario(directorio / 'destino_inexistente.json')),
             capturar('empresa-permisiva', leer_escenario(RAIZ / 'escenarios/empresa_propagacion.json'))]
    assert casos[0]['historia'][2]['equipos']['pc-b']['infeccion'] == 'LATENTE'
    assert all(not any(e['tipo'] == 'compromiso' for e in c['eventos']) for c in casos[1:4])
    assert all(e['motivo'] == 'destino_inexistente' for e in casos[5]['eventos'] if e['tipo'] == 'intento')
    fuentes = ['source/mvp_ransomworm.py', 'source/propagacion.py', 'source/politicas_red.py', 'source/modelo_agentes.py',
               'source/conectividad.py', 'source/escenarios_red.py', 'source/topologia.py', 'source/gui_ransomworm.py',
               'test/test_propagacion.py', 'test/test_fases.py', 'test/test_politicas.py',
               'test/test_gui.py', 'test/test_escenarios.py', 'test/ayudas.py',
               'escenarios/esquema-v1.json', 'escenarios/esquema-v2.json', 'escenarios/esquema-v3.json',
               'escenarios/minimos/propagacion_conocida.json', 'escenarios/minimos/descubrimiento_limitado.json',
               'escenarios/minimos/destino_inexistente.json', 'escenarios/empresa_propagacion.json',
               'herramientas/verificar_propagacion.py']
    datos = dict(version_modelo=RedSimpleMVP.VERSION, version_aleatoria=RedSimpleMVP.VERSION_ALEATORIA,
                 python=sys.version, dependencias={p: importlib.metadata.version(p) for p in ['Mesa', 'networkx']},
                 revision_git=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=RAIZ).decode().strip(),
                 casos=casos, fuentes_sha256={n: hashlib.sha256((RAIZ / n).read_bytes()).hexdigest() for n in fuentes})
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open('x', encoding='utf-8') as stream:
        json.dump(datos, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(f'{len(casos)} casos y presupuestos verificados; evidencia guardada en {args.salida}.')


if __name__ == '__main__':
    main()
