"""Campana reproducible usando las fuentes congeladas junto a los resultados."""
from pathlib import Path
import sys
RAIZ=Path(__file__).resolve().parent
sys.path.insert(0,str(RAIZ/'fuentes'))
import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
import csv
import importlib.metadata
import json
import math
import os
import time
from comparacion_automatica import preparar_casos, ejecutar_prueba, resumir
from experimentos import materializar


def guardar(ruta,dato):
    temporal=ruta.with_suffix('.tmp')
    temporal.write_text(json.dumps(dato,ensure_ascii=False,separators=(',',':')),encoding='utf-8')
    temporal.replace(ruta)


def correr(tarea,continuacion=True):
    prueba,semilla,horizonte=tarea
    inicio=time.perf_counter()
    m,config=materializar(prueba['caso'],semilla,horizonte)
    n=m.num_nodos
    automaticas=sorted(nombre for nombre,p in m.equipos().items() if p.actualizacion_automatica)
    serie=[]
    compacta=[]
    tick_terminal=None
    def observar():
        pcs=list(m.equipos().values())
        f=dict(tick=m.tick,comprometidas=len(m.actividad.comprometidos),
               actualizadas=sum(not p.vulnerabilidades['worm'] for p in pcs))
        serie.append(f)
        compacta.append(dict(**f,cifradas=sum(p.cifrado for p in pcs),
            propagando=sum(m._puede_emitir(e) for e in m.instantanea().values()),
            ultima_version=m.ultima_version_so,
            ultima_vulnerable=m.versiones_so[m.ultima_version_so]['worm']))
    observar()
    for t in range(1,horizonte+1):
        # Cuando todos los infectados estan cifrados ya no hay nuevos compromisos,
        # con propaga_cifrado=False, sin defensa y sin eventos programados.
        # El SO sigue avanzando con las MISMAS reglas y fuentes aleatorias.
        if tick_terminal is not None:
            m.tick_efectivo=t
            m._avanzar_sistemas_operativos(t)
            m.tick=t
        else:
            m.step()
            if (continuacion and not m.propaga_cifrado and not m.programados
                    and not m.defensor.config['activo']
                    and all(not p.tiene_infeccion or p.cifrado for p in m.equipos().values())):
                tick_terminal=t
        observar()
    def cruce(fraccion):
        return next((f['tick'] for f in serie if f['comprometidas']>=math.ceil(n*fraccion)),None)
    f=dict(porcentaje_auto=prueba['porcentaje_auto'],redes=prueba['redes'],semilla=semilla,
           equipos=n,automaticas=len(automaticas),cobertura_real=100*len(automaticas)/n,
           comprometidas_finales=serie[-1]['comprometidas'],fraccion_comprometida=serie[-1]['comprometidas']/n,
           cifradas_finales=sum(p.cifrado for p in m.equipos().values()),
           actualizadas_finales=serie[-1]['actualizadas'],
           actualizaciones=sum(e['tipo']=='actualizacion_so' for e in m.eventos),
           t25=cruce(.25),t50=cruce(.5),horizonte=horizonte)
    r=dict(resumen=f,serie=serie,equipos_automaticos=automaticas,configuracion=config)
    return dict(resultado=r,serie_ampliada=compacta,
                ultimas_versiones=m.versiones_so,tick_terminal=tick_terminal,
                segundos=time.perf_counter()-inicio)


def ruta_corrida(prueba,semilla):
    return RAIZ/'corridas'/f"auto-{prueba['porcentaje_auto']:g}_redes-{prueba['redes']}_semilla-{semilla}.json"


def validar():
    cfg=json.loads((RAIZ/'configuracion.json').read_text(encoding='utf-8'))
    casos=preparar_casos([0,50,100],cfg['horizonte'],cfg['parametros'])
    comprobaciones=[]
    for porcentaje,redes,semilla in [(0,1,42),(50,2,43),(100,4,44)]:
        p=next(p for p in casos if p['porcentaje_auto']==porcentaje and p['redes']==redes)
        rapido=correr((p,semilla,cfg['horizonte']))
        referencia=ejecutar_prueba(p,semilla,cfg['horizonte'])
        assert rapido['resultado']==referencia, (porcentaje,redes,'diferencias con motor completo')
        validacion=dict(porcentaje_auto=porcentaje,redes=redes,semilla=semilla,horizonte=cfg['horizonte'],
                        iguales=True,tick_terminal=rapido['tick_terminal'],segundos=rapido['segundos'])
        comprobaciones.append(validacion)
        print('VALIDADO',validacion,flush=True)
        (RAIZ/'corridas').mkdir(exist_ok=True)
        guardar(ruta_corrida(p,semilla),rapido)
    guardar(RAIZ/'validacion.json',comprobaciones)


def ejecutar():
    cfg=json.loads((RAIZ/'configuracion.json').read_text(encoding='utf-8'))
    assert (RAIZ/'validacion.json').exists(), 'Ejecutar --validar antes de la campana.'
    (RAIZ/'corridas').mkdir(exist_ok=True)
    casos=preparar_casos(cfg['niveles'],cfg['horizonte'],cfg['parametros'])
    pendientes=[];completadas=0;total=len(casos)*len(cfg['semillas'])
    for p in casos:
        for semilla in cfg['semillas']:
            ruta=ruta_corrida(p,semilla)
            if ruta.exists():
                r=json.loads(ruta.read_text(encoding='utf-8'))
                assert r['resultado']['resumen']['horizonte']==cfg['horizonte']
                completadas+=1
            else:pendientes.append((p,semilla,cfg['horizonte']))
    inicio=time.perf_counter()
    guardar(RAIZ/'progreso.json',dict(completadas=completadas,total=total,estado='ejecutando'))
    with ProcessPoolExecutor(max_workers=cfg['trabajadores']) as pool:
        futuros={pool.submit(correr,t):t for t in pendientes}
        for futuro in as_completed(futuros):
            tarea=futuros[futuro]
            r=futuro.result()
            guardar(ruta_corrida(tarea[0],tarea[1]),r)
            completadas+=1
            guardar(RAIZ/'progreso.json',dict(completadas=completadas,total=total,estado='ejecutando',
                segundos=time.perf_counter()-inicio,ultima=r['resultado']['resumen']))
            print(f'{completadas}/{total} | {time.perf_counter()-inicio:.1f}s',flush=True)
    resultados=[json.loads(ruta_corrida(p,s).read_text(encoding='utf-8')) for p in casos for s in cfg['semillas']]
    filas=[r['resultado']['resumen'] for r in resultados]
    resumen=resumir([r['resultado'] for r in resultados])
    def csv_escribir(nombre,filas):
        with (RAIZ/nombre).open('w',encoding='utf-8-sig',newline='') as archivo:
            w=csv.DictWriter(archivo,fieldnames=list(filas[0]));w.writeheader();w.writerows(filas)
    csv_escribir('resultados_corridas.csv',filas)
    csv_escribir('resumen.csv',resumen)
    with (RAIZ/'series_por_tick.csv').open('w',encoding='utf-8-sig',newline='') as archivo:
        w=csv.DictWriter(archivo,fieldnames=['porcentaje_auto','redes','semilla',*resultados[0]['serie_ampliada'][0]])
        w.writeheader()
        for r in resultados:
            f=r['resultado']['resumen']
            w.writerows(dict(porcentaje_auto=f['porcentaje_auto'],redes=f['redes'],semilla=f['semilla'],**s)
                        for s in r['serie_ampliada'])
    guardar(RAIZ/'manifiesto.json',dict(configuracion=cfg,corridas=len(filas),
        version_python=sys.version,dependencias={d:importlib.metadata.version(d) for d in ['Mesa','networkx','numpy','matplotlib']},
        metodo='30 semillas pareadas; asignacion automatica exacta y anidada. Continuacion de SO tras cese irreversible de propagacion, validada contra ejecucion completa.',
        segundos=time.perf_counter()-inicio))
    guardar(RAIZ/'progreso.json',dict(completadas=total,total=total,estado='completo',segundos=time.perf_counter()-inicio))
    print('CSV COMPLETOS',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--validar',action='store_true');args=p.parse_args()
    if args.validar:validar()
    else:ejecutar()
