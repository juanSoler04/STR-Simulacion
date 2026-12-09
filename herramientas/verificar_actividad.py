"""Captura reproducible del paso 6; ejecutar desde la raiz del repositorio."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from source.mvp_ransomworm import RedSimpleMVP


def main():
    salida = Path('docs/evidencia/paso6/actividad.json')
    casos = []
    for corte in (False, True):
        m = RedSimpleMVP(escenario='escenarios/empresa_actividad.json', seed=42,
                         prob_infeccion=0, prob_defensa_it=0, tiempo_t=3)
        if corte:
            for _, _, datos in m.G.edges(data=True): datos['activo'] = False
        for _ in range(12): m.step()
        casos.append({'corte_fisico': corte, 'configuracion': m.G.graph['escenario'],
                      'historia': m.historia, 'eventos': m.eventos})
    a, b = [c['historia'][-1]['actividad']['metricas'] for c in casos]
    assert a['solicitudes_generadas'] == b['solicitudes_generadas'] == 336
    assert a['solicitudes_completadas'] > b['solicitudes_completadas'] == 0
    assert a['unidades_danadas_acumuladas'] == 110
    assert b['unidades_danadas_acumuladas'] == 10
    fuentes = ['source/mvp_ransomworm.py', 'source/actividad_empresarial.py', 'source/escenarios_red.py',
               'escenarios/esquema-v4.json', 'escenarios/empresa_actividad.json',
               'test/test_actividad.py', 'herramientas/verificar_actividad.py']
    resultado = {'version_modelo': m.VERSION, 'seed': 42,
                 'parametros': {'prob_infeccion': 0, 'prob_defensa_it': 0, 'tiempo_t': 3},
                 'sha256': {p: hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in fuentes},
                 'casos': casos}
    salida.parent.mkdir(parents=True, exist_ok=True)
    with salida.open('x', encoding='utf-8') as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)
    print(json.dumps({'abierta': a, 'cortada': b}, ensure_ascii=False, indent=2))


if __name__ == '__main__': main()
