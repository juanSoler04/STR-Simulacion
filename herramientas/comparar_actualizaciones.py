"""Pruebas de 100 PCs con porcentajes exactos de actualización y matriz de resultados."""
import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor, as_completed
from copy import deepcopy
import csv
import hashlib
import importlib.metadata
import json
from math import nextafter
from pathlib import Path
import sys

RAIZ=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(RAIZ))
import numpy as np
from source.actualizaciones import configurar_actualizaciones
from source.escenarios_comparacion import casos_100_pc
from source.experimentos import materializar, huella
from source.mvp_ransomworm import RedSimpleMVP


def preparar_casos(horizonte):
    casos=[]
    for porcentaje in (15,30,45):
        for redes,original in zip((1,2,4),casos_100_pc(horizonte)):
            c=deepcopy(original)
            # Excluir al paciente cero del parcheo; porcentaje sobre las 100 PCs.
            proporcion=nextafter((99-porcentaje)/99,0)
            c['escenario']=configurar_actualizaciones(c['escenario'],proporcion)
            c['parametros']['proporcion_desactualizadas']=None
            assert sum(not p['estado']['vulnerable'] for p in c['escenario']['equipos'])==porcentaje
            c['id']=f'100pc-{redes}redes-actualizadas-{porcentaje}'
            casos.append(dict(caso=c,redes=redes,porcentaje=porcentaje))
    return casos


def ejecutar_prueba(tarea):
    c=tarea['caso'];T=tarea['horizonte'];semilla=tarea['semilla']
    m,config=materializar(c,semilla,T)
    n=m.num_nodos
    susceptibles=sum(not p.actualizada for p in m.equipos().values())
    assert n==100 and n-susceptibles==tarea['porcentaje']
    acumulados=[len(m.actividad.comprometidos)]
    terminal=None
    for _ in range(T):
        m.step()
        acumulados.append(len(m.actividad.comprometidos))
        # Continuación exacta de C(t): todos los infectados ya están cifrados,
        # no pueden emitir y no hay respuesta ni eventos futuros que los reactiven.
        if (not m.propaga_cifrado and not m.programados and
                all(not p.tiene_infeccion or p.cifrado for p in m.equipos().values())):
            terminal=m.tick
            acumulados.extend([acumulados[-1]]*(T-m.tick))
            break
    assert len(acumulados)==T+1 and acumulados[-1]<=susceptibles
    assert not any(e['tipo'] in {'alerta','atencion','campana_parcheo'} for e in m.eventos)
    for nombre,p in m.equipos().items():
        assert not p.actualizada or p.comprometido_en is None
    def cruce(umbral):return next((t for t,cantidad in enumerate(acumulados) if cantidad>=umbral),None)
    fila=dict(porcentaje_actualizadas=tarea['porcentaje'],redes=tarea['redes'],semilla=semilla,
        horizonte=T,actualizadas=n-susceptibles,susceptibles=susceptibles,
        t25=cruce(25),t50=cruce(50),t_todas_susceptibles=cruce(susceptibles),t100=cruce(100),
        comprometidas_finales=acumulados[-1],pico_nuevos=max(np.diff(acumulados).tolist()),
        ultimo_compromiso=max((t for t in range(1,T+1) if acumulados[t]>acumulados[t-1]),default=0),
        continuacion_constante_desde=terminal,hash_configuracion=huella(config))
    return dict(resumen=fila,comprometidos_por_tick=acumulados)


def estadisticas(resultados):
    grupos=defaultdict(list)
    for r in resultados:grupos[r['resumen']['porcentaje_actualizadas'],r['resumen']['redes']].append(r['resumen'])
    salida=[]
    for (porcentaje,redes),filas in sorted(grupos.items()):
        f=dict(porcentaje_actualizadas=porcentaje,redes=redes,n=len(filas),susceptibles=100-porcentaje)
        for campo in ('t25','t50','t_todas_susceptibles','t100'):
            observados=[r[campo] for r in filas if r[campo] is not None]
            f[campo+'_alcanzan']=len(observados)
            f[campo+'_censurados']=len(filas)-len(observados)
            f[campo+'_mediana_condicional']=float(np.median(observados)) if observados else None
        x=[r['comprometidas_finales'] for r in filas]
        for nombre,q in [('p25',.25),('mediana',.5),('p75',.75)]:
            f['comprometidas_'+nombre]=float(np.quantile(x,q))
        f['comprometidas_media']=float(np.mean(x))
        f['comprometidas_maximo']=max(x)
        f['pico_nuevos_mediana']=float(np.median([r['pico_nuevos'] for r in filas]))
        salida.append(f)
    return salida


def graficar(resumen,salida,horizonte):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    plt.rcParams.update({'font.family':'DejaVu Sans'})
    fig=plt.figure(figsize=(17,16),facecolor='white')
    ax=fig.add_axes([0,0,1,1]);ax.set_axis_off();ax.set_xlim(0,1);ax.set_ylim(0,1)
    navy='#152d46';teal='#166979';gray='#526171'
    ax.text(.045,.965,'Propagación de ransomworm · 100 PCs',fontsize=25,fontweight='bold',color=navy)
    n=resumen[0]['n']
    ax.text(.045,.938,f'{n} semillas por prueba · Horizonte: {horizonte} ticks · Motor v{RedSimpleMVP.VERSION}',fontsize=13,color=gray)
    xs=[.045,.415,.60,.785,.96];alto=.032;y=.907
    def fila(celdas,color='white',encabezado=False,negrita=False):
        nonlocal y
        ax.add_patch(Rectangle((xs[0],y-alto),xs[-1]-xs[0],alto,facecolor=color,edgecolor='none'))
        for j,txt in enumerate(celdas):
            ax.text(xs[j]+.012 if j==0 else (xs[j]+xs[j+1])/2,y-alto/2,txt,
                ha='left' if j==0 else 'center',va='center',fontsize=11.8,
                color='white' if encabezado else navy,fontweight='bold' if encabezado or negrita else 'normal')
        y-=alto
    def numero(x):return f'{x:g}'.replace('.',',')
    def tiempo(r,k):
        cuenta=r[k+'_alcanzan'];med=r[k+'_mediana_condicional']
        return f'{numero(med)} t  |  {cuenta}/{n}' if cuenta else f'No alcanzado  |  0/{n}'
    fila(['Dato de la prueba','1 red · 100 PCs','2 redes · 50 + 50','4 redes · 25 por red'],navy,True)
    for porcentaje in (15,30,45):
        filas=[next(r for r in resumen if r['porcentaje_actualizadas']==porcentaje and r['redes']==redes) for redes in (1,2,4)]
        fila([f'{porcentaje}% actualizadas · {100-porcentaje} susceptibles','','',''],teal,True)
        fila(['Tiempo para 25 PCs comprometidas',*[tiempo(r,'t25') for r in filas]],'#f0f4f8')
        fila(['Tiempo para 50 PCs (mitad de la red)',*[tiempo(r,'t50') for r in filas]])
        fila([f'Tiempo para las {100-porcentaje} susceptibles',*[tiempo(r,'t_todas_susceptibles') for r in filas]],'#f0f4f8')
        fila(['Tiempo para las 100 PCs (toda la red)',*['Imposible por parcheo']*3])
        fila([f'Comprometidas al tick {horizonte}: mediana [P25–P75]',*[f"{numero(r['comprometidas_mediana'])} [{numero(r['comprometidas_p25'])}–{numero(r['comprometidas_p75'])}] PCs" for r in filas]],'#e7eff5',negrita=True)
        fila(['Mayor alcance observado',*[f"{r['comprometidas_maximo']}/100 PCs" for r in filas]])
    nota_y=y-.026
    notas=[
        'Cómo leer tiempos: mediana solo entre corridas que alcanzaron el objetivo | cantidad que lo alcanzó / total de corridas.',
        'No alcanzado = ninguna corrida llegó dentro del horizonte. No se reemplazan estos casos por cero ni por 400.',
        'El paciente cero cuenta como comprometido desde t=0 y permanece desactualizado. Las actualizadas no se infectan por esta falla.',
        'Mismas PCs parcheadas y mismas semillas entre topologías; porcentajes exactos sobre las 100 PCs.',
        'Parámetros: p=0,60 por intento · 3 consultas/tick · 1 intento/tick · preferencia local=0,8 · latencia=1 · cifrado a los 20 ticks.',
        'Sin antivirus. Router permisivo entre subredes. Al cifrarse, cada PC deja de propagar; puede quedar parte de la red sin comprometer.',
        'Si todos los infectados ya se cifraron, C(t) permanece constante hasta el horizonte. No es limpieza ni recuperación.',
        'Resultados exploratorios del modelo: varían los sorteos de propagación, no la ubicación de los parches. Un tick no equivale a minutos reales.'
    ]
    for i,linea in enumerate(notas):ax.text(.045,nota_y-i*.021,linea,fontsize=10,color=gray,va='top')
    fig.savefig(salida/'comparacion_topologias.png',dpi=180)
    fig.savefig(salida/'comparacion_topologias.pdf')
    plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--replicas',type=int,default=30)
    p.add_argument('--horizonte',type=int,default=400)
    p.add_argument('--trabajadores',type=int,default=6)
    args=p.parse_args()
    if args.replicas<1 or args.horizonte<1 or args.trabajadores<1:p.error('Valores positivos requeridos.')
    args.salida.mkdir(parents=True,exist_ok=False)
    casos=preparar_casos(args.horizonte)
    tareas=[dict(**c,semilla=s,horizonte=args.horizonte) for c in casos for s in range(42,42+args.replicas)]
    resultados=[]
    with ProcessPoolExecutor(max_workers=args.trabajadores) as pool:
        futuros=[pool.submit(ejecutar_prueba,t) for t in tareas]
        for futuro in as_completed(futuros):
            resultados.append(futuro.result())
            if len(resultados)%10==0:print(f'Corridas completas: {len(resultados)}/{len(tareas)}',flush=True)
    resultados.sort(key=lambda r:(r['resumen']['porcentaje_actualizadas'],r['resumen']['redes'],r['resumen']['semilla']))
    resumen=estadisticas(resultados)
    def escribir(nombre,datos):
        with (args.salida/nombre).open('w',encoding='utf-8-sig',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(datos[0]));w.writeheader();w.writerows(datos)
    escribir('corridas.csv',[r['resumen'] for r in resultados]);escribir('resumen.csv',resumen)
    (args.salida/'series.json').write_text(json.dumps(resultados,separators=(',',':')),encoding='utf-8')
    fuentes={str(f.relative_to(RAIZ)):hashlib.sha256(f.read_bytes()).hexdigest() for f in [*RAIZ.glob('*.py'), *RAIZ.joinpath('source').rglob('*.py'),Path(__file__).resolve()]}
    manifiesto=dict(version_modelo=RedSimpleMVP.VERSION,horizonte=args.horizonte,
        replicas_por_celda=args.replicas,semillas=list(range(42,42+args.replicas)),casos=casos,
        metodo='Medianas condicionales y conteos de logro; continuación exacta de C(t) tras cifrado de todos los infectados.',
        fuentes_sha256=fuentes,dependencias={d:importlib.metadata.version(d) for d in ('Mesa','networkx','numpy','matplotlib')})
    (args.salida/'manifiesto.json').write_text(json.dumps(manifiesto,ensure_ascii=False,indent=2),encoding='utf-8')
    graficar(resumen,args.salida,args.horizonte)
    print(json.dumps(resumen,ensure_ascii=False,indent=2),flush=True)


if __name__=='__main__':main()
