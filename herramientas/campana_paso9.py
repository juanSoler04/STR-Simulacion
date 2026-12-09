"""Piloto y evaluacion con catalogo congelado, progreso y revision de truncamiento."""
import argparse
import csv
from pathlib import Path
import statistics
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source.diseno_experimental import catalogo, especificacion, referencia
from source.experimentos import RAIZ, guardar, cargar, ejecutar_campana


def revisar(informe,salida):
    grupos={}
    for fila in informe['corridas']:
        g=grupos.setdefault(fila['caso'],dict(caso=fila['caso'],completas=0,errores=0,
            infeccion_presente=0,propagacion_tardia=0,latentes_finales=0,truncamiento_propagacion=0,recuperacion_pendiente=0,
            comprometidos=[],trabajo=[],brote=[]))
        if fila['estado']!='completa':g['errores']+=1;continue
        carpeta=salida/fila['ruta'];r=fila['resumen'];serie=cargar(carpeta/'serie.json')
        g['completas']+=1;g['infeccion_presente']+=r['infectados']>0
        tardia=r['comprometidos_acumulados']>serie[max(0,len(serie)-21)]['comprometidos_acumulados']
        latentes=r['infectados']>r['propagadores']
        g['propagacion_tardia']+=tardia
        g['latentes_finales']+=latentes
        g['truncamiento_propagacion']+=tardia or latentes
        pendientes=cargar(carpeta/'pendientes.json')
        g['recuperacion_pendiente']+=bool(pendientes['eventos'] or pendientes['defensa']['cola'] or pendientes['defensa']['bloqueos'])
        g['comprometidos'].append(r['fraccion_comprometida']);g['trabajo'].append(r['fraccion_trabajo']);g['brote'].append(r['brote_extenso'])
    filas=[]
    for g in grupos.values():
        g['comprometidos_min']=g['comprometidos_max']=None
        for nombre in ['comprometidos','trabajo','brote']:
            valores=g.pop(nombre)
            g[nombre+'_media']=statistics.mean(valores) if valores else None
            g[nombre+'_desvio']=statistics.stdev(valores) if len(valores)>1 else None
            if nombre=='comprometidos' and valores:g['comprometidos_min'],g['comprometidos_max']=min(valores),max(valores)
        filas.append(g)
    return filas


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fase',choices=['piloto','final'],required=True)
    p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--revision-piloto',type=Path)
    p.add_argument('--trabajadores',type=int,default=3)
    args=p.parse_args();salida=args.salida
    horizonte=200
    if args.fase=='final':
        if not args.revision_piloto:p.error('La fase final requiere --revision-piloto.')
        revision=cargar(args.revision_piloto)
        if sum(f['errores'] for f in revision):p.error('Hay errores de piloto sin resolver.')
        if any(f['truncamiento_propagacion']/f['completas']>.05 for f in revision):horizonte=400
    casos,filas=catalogo(horizonte)
    salida.mkdir(parents=True,exist_ok=True)
    protocolo=salida/'protocolo.json'
    plan=dict(fase=args.fase,horizonte=horizonte,catalogo=filas,modelo=9,
        semillas_piloto=list(range(1000,1030)),semillas_final_primarias=list(range(10000,10385)),
        semillas_final_exploratorias=list(range(10000,10030)),
        primarias=['E0-ad','E4-d3-c1'],regla_horizonte='400 si >5% con nuevos compromisos ultimos20 o latentes; si no 200',
        respuesta_fija='d3-c1; punto medio de demora y capacidad minima, sin optimizar por beneficio observado',
        precision='385 en E0/E4 principal; 30 exploratorias en las demas; no prometer precision de 5 puntos en estas')
    if protocolo.exists():
        if cargar(protocolo)!=plan:raise ValueError('Protocolo distinto; otra salida requerida.')
    else:guardar(protocolo,plan)
    guardar(salida/'referencia.json',referencia(horizonte)) if not (salida/'referencia.json').exists() else None
    inicio=time.perf_counter()
    def progreso(n,total,fila):
        if n%15==0 or n==total:print(f'{args.fase}: {n}/{total} completas/procesadas; ultimo={fila["caso"]} {fila["estado"]}; {time.perf_counter()-inicio:.1f}s',flush=True)
    informes=[]
    lotes=[('matriz',casos,list(range(1000,1030)))] if args.fase=='piloto' else [
        ('principal',[c for c in casos if c['id'] in plan['primarias']],list(range(10000,10385))),
        ('exploratoria',[c for c in casos if c['id'] not in plan['primarias']],list(range(10000,10030)))]
    revisiones=[]
    for nombre,configuraciones,semillas in lotes:
        destino=salida/nombre
        spec=especificacion(configuraciones,semillas,horizonte,'paso9-'+args.fase+'-'+nombre)
        if not (salida/(nombre+'-plan.json')).exists():guardar(salida/(nombre+'-plan.json'),spec)
        informe=ejecutar_campana(spec,destino,trabajadores=args.trabajadores,progreso=progreso)
        informes.append(informe);revisiones.extend(revisar(informe,destino))
    if not (salida/'revision.json').exists():guardar(salida/'revision.json',revisiones)
    if not (salida/'resumen.csv').exists():
        with (salida/'resumen.csv').open('x',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(revisiones[0]));w.writeheader();w.writerows(revisiones)
    guardar(salida/f'cierre-{len(list(salida.glob("cierre-*.json")))+1:04d}.json',dict(
        completas=sum(i['completas'] for i in informes),errores=sum(i['errores'] for i in informes),
        segundos=time.perf_counter()-inicio,horizonte=horizonte))
    print('Fase cerrada.',flush=True)


if __name__=='__main__':main()
