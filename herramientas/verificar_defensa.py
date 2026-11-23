"""Controles del paso 7; no reemplazan la campana estadistica E7/E8 del paso 9."""
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from escenarios_red import leer_escenario
from mvp_ransomworm import RedSimpleMVP


def capturar(nombre, config, ticks, defensa):
    m = RedSimpleMVP(escenario=config, seed=42, prob_infeccion=0,
                     tiempo_t=20, defensa=defensa)
    for _ in range(ticks): m.step()
    for t in range(1, ticks + 1):
        assert sum(e['tipo'] == 'atencion' and e['tick'] == t for e in m.eventos) <= m.defensor.config['capacidad']
    return dict(nombre=nombre, configuracion=m.G.graph['escenario'],
                parametros=dict(seed=42, prob_infeccion=0, tiempo_t=20),
                historia=m.historia, eventos=m.eventos)


def main():
    c = leer_escenario('escenarios/minimos/propagacion_conocida.json')
    # Trabajo legitimo concurrente para producir tres alertas
    # observacionalmente identicas entre politicas, sin etiquetas de infeccion.
    for p in c['equipos']: p['estado']['infeccion'] = 'LIMPIO'
    c['equipos'][2]['rol'] = 'administracion'
    c['actividad'] = dict(horizonte=6, recursos=[], tareas=[dict(id='servicio',rol='estacion',periodo=1,
        dependencias=[dict(destino='computadora3', servicio='smb', operacion='servicio')]),
        dict(id='administrador',rol='administracion',periodo=1,
        dependencias=[dict(destino='computadora1', servicio='smb', operacion='servicio')])])
    base = dict(prob_observacion=1, falsas_alertas=0, umbral=1, capacidad=1,
        horizonte=6, espera=4, criticidades=[dict(equipo='computadora3',criticidad=5)])
    casos = [capturar(p, c, 6, {**base, 'prioridad':p})
             for p in ['fifo','criticidad','conectividad','combinada']]
    primeros = {x['nombre']: next(e['objetivo'] for e in x['eventos'] if e['tipo']=='atencion') for x in casos}
    assert primeros['fifo'] == 'computadora1'
    assert primeros['criticidad'] == primeros['combinada'] == 'computadora3'
    # S1 por destinos distintos: el paciente contacta dos destinos en t=1.
    s = leer_escenario('escenarios/minimos/propagacion_conocida.json')
    control = capturar('S1', s, 6, {**base,'s1':True,'umbral':99,'umbral_switch':2})
    eventos = control['eventos']
    inicio = next(e for e in eventos if e['tipo']=='inicio_intervencion')
    assert any(e['tipo']=='fin_intervencion' and e['tick']==inicio['fin'] for e in eventos)
    assert control['historia'][2]['auditoria_defensa']['sanos_afectados_ticks'] == 2
    casos.append(control)
    for archivo in ['empresa_defensa.json','empresa_cuarentena_switch.json']:
        cfg = leer_escenario(Path('escenarios') / archivo)
        casos.append(capturar(archivo, cfg, 12, cfg['defensa']))
    fuentes = ['mvp_ransomworm.py','defensor.py','actividad_empresarial.py','escenarios_red.py',
               'gui_ransomworm.py','escenarios/esquema-v5.json','test/test_defensor.py',
               'herramientas/verificar_defensa.py','escenarios/empresa_defensa.json',
               'escenarios/empresa_cuarentena_switch.json']
    salida = Path('docs/evidencia/paso7/defensa.json')
    salida.parent.mkdir(parents=True, exist_ok=True)
    with salida.open('x', encoding='utf-8') as f:
        json.dump(dict(version_modelo=7, sha256={p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
                  for p in fuentes}, casos=casos), f, ensure_ascii=False, indent=2)
    print(json.dumps(dict(primeras_atenciones=primeros, casos=len(casos)), indent=2))


if __name__ == '__main__': main()
