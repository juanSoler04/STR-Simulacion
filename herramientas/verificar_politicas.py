"""Guarda evidencia del paso 4; no sobrescribe una captura previa."""
import argparse
from dataclasses import asdict
import hashlib
import importlib.metadata
import json
from pathlib import Path
import subprocess
import sys

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from source.mvp_ransomworm import RedSimpleMVP
from source.politicas_red import PERFILES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path,
                        default=RAIZ / 'docs/evidencia/paso4/contactos.json')
    args = parser.parse_args()
    archivo = RAIZ / 'escenarios/empresa_servicios.json'
    consultas = [('ad01', 'ad02', 'smb'), ('ad01', 'op01', 'smb'),
                 ('ad01', 'archivos01', 'smb'), ('ad01', 'dominio01', 'dominio'),
                 ('admin01', 'op01', 'administracion'), ('ad01', 'op01', 'administracion')]
    perfiles = []
    for perfil in PERFILES:
        m = RedSimpleMVP(escenario=archivo, perfil=perfil)
        perfiles.append(dict(perfil=perfil, configuracion=m.G.graph['escenario'],
            consultas=[asdict(m.consultar_contacto(*c)) for c in consultas]))
    m = RedSimpleMVP(escenario=RAIZ / 'escenarios/minimos/servicios_smb.json',
                     prob_infeccion=1, prob_defensa_it=0,
                     propagacion=dict(presupuesto_descubrimiento=2, presupuesto_intentos=2,
                         redes_descubrimiento=['192.168.1.3/32','192.168.1.4/32'],conocimiento_inicial=[]))
    solicitud = asdict(m.evaluar_solicitud('computadora1', 'computadora3', 'smb'))
    m.step()
    assert m.equipos()['computadora3'].infeccion == 'LIMPIO'
    m.step()
    assert m.equipos()['computadora2'].infeccion == 'LIMPIO'
    assert m.equipos()['computadora3'].infeccion == 'LATENTE'
    assert m.consultar_red('computadora1', 'computadora2').permitido
    prueba = dict(configuracion=m.G.graph['escenario'], semilla=m.semilla,
                  parametros=dict(prob_infeccion=1, prob_defensa_it=0, tiempo_t=3, latencia=1),
                  solicitud_legitima=solicitud, historia=m.historia, eventos=m.eventos)
    fuentes = ['source/mvp_ransomworm.py', 'source/modelo_agentes.py', 'source/politicas_red.py',
               'source/conectividad.py', 'source/escenarios_red.py', 'source/topologia.py', 'source/gui_ransomworm.py',
               'test/test_politicas.py', 'test/test_fases.py', 'test/test_gui.py',
               'test/test_escenarios.py', 'escenarios/esquema-v1.json', 'escenarios/esquema-v2.json',
               'escenarios/empresa_servicios.json', 'escenarios/minimos/servicios_smb.json',
               'herramientas/verificar_politicas.py']
    datos = dict(version_modelo=m.VERSION, version_aleatoria=m.VERSION_ALEATORIA,
                 python=sys.version, dependencias={p: importlib.metadata.version(p) for p in ['Mesa', 'networkx']},
                 revision_git=subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=RAIZ).decode().strip(),
                 perfiles=perfiles, aceptacion=prueba,
                 fuentes_sha256={p: hashlib.sha256((RAIZ / p).read_bytes()).hexdigest() for p in fuentes})
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open('x', encoding='utf-8') as stream:
        json.dump(datos, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(f'Evidencia guardada: {args.salida}. Cuatro perfiles y aceptacion verificados.')


if __name__ == '__main__':
    main()
