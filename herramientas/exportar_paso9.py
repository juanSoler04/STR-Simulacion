"""Verifica corridas del paso 9 y conserva indices y tablas pequenas versionables."""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil
import statistics
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source.experimentos import cargar, guardar, verificar_completa, huella
from source.diseno_experimental import catalogo


def exportar(raiz,salida):
    salida.mkdir(parents=True,exist_ok=True)
    registros=[];indice=[];semillas={'piloto':set(),'final':set()};vistos=set()
    casos,_=catalogo()
    esperados={c['id'] for c in casos}
    fases=[('piloto','matriz'),('final','principal'),('final','exploratoria')]
    for fase,lote in fases:
        carpeta=raiz/fase/lote
        campaña=cargar(carpeta/'manifiesto.json')
        reportes=sorted((carpeta/'reportes').glob('*.json'))
        informe=cargar(reportes[-1])
        if informe['errores']:raise ValueError('La campaña contiene errores sin resolver.')
        for f in informe['corridas']:
            intento=carpeta/f['ruta']
            if not verificar_completa(intento,f['id'],campaña['hash_campana']):
                raise ValueError('Intento incompleto.')
            c=cargar(intento/'configuracion.json');r=cargar(intento/'resumen.json')
            serie=cargar(intento/'serie.json');p=cargar(intento/'pendientes.json')
            clave=(f['caso'],f['semilla'])
            if clave in vistos:raise ValueError('Replica duplicada entre fases o lotes.')
            vistos.add(clave);semillas[fase].add(f['semilla'])
            tardia=r['comprometidos_acumulados']>serie[max(0,len(serie)-21)]['comprometidos_acumulados']
            latente=r['infectados']>r['propagadores']
            fila=dict(fase=fase,lote=lote,caso=f['caso'],semilla=f['semilla'],id=f['id'],
                horizonte=c['horizonte'],version_modelo=c['version_modelo'],
                **{k:v for k,v in r.items() if v is None or type(v) in (bool,int,float,str)},
                infeccion_residual=r['infectados']>0,propagacion_tardia=tardia,
                latencia_pendiente=latente,truncamiento_propagacion=tardia or latente,
                recuperacion_pendiente=bool(p['eventos'] or p['defensa']['cola'] or p['defensa']['bloqueos']))
            if r['solicitudes_generadas'] != 28*c['horizonte']:raise ValueError('Demanda desigual.')
            if f['caso']=='control-sin-infeccion' and (r['comprometidos_acumulados'] or r['fraccion_trabajo']!=1):
                raise ValueError('Falla el control sin infeccion.')
            if f['caso']=='control-prob-0' and r['comprometidos_acumulados']!=1:
                raise ValueError('Falla el control de probabilidad cero.')
            registros.append(fila)
            indice.append(dict(fase=fase,lote=lote,caso=f['caso'],semilla=f['semilla'],id=f['id'],
                ruta=intento.as_posix(),hash_campana=campaña['hash_campana'],
                sha256_manifiesto=hashlib.sha256((intento/'manifiesto.json').read_bytes()).hexdigest()))
        print(f'Verificados {fase}/{lote}: {informe["completas"]}',flush=True)
    if semillas['piloto'] & semillas['final']:raise ValueError('Semillas piloto y final superpuestas.')
    if len(registros)!=2690:raise ValueError(f'Faltan corridas: {len(registros)}/2690')
    for fase in ['piloto','final']:
        if {r['caso'] for r in registros if r['fase']==fase} != esperados:
            raise ValueError('Los casos no coinciden con el catalogo.')
        horizonte=200 if fase=='piloto' else cargar(raiz/fase/'protocolo.json')['horizonte']
        if {r['horizonte'] for r in registros if r['fase']==fase} != {horizonte}:
            raise ValueError('Horizonte distinto del protocolo.')
        for caso in esperados:
            n=385 if fase=='final' and caso in ['E0-ad','E4-d3-c1'] else 30
            inicio=1000 if fase=='piloto' else 10000
            if {r['semilla'] for r in registros if r['fase']==fase and r['caso']==caso} != set(range(inicio,inicio+n)):
                raise ValueError('Semillas distintas del protocolo.')
    resumen=[]
    for fase in ['piloto','final']:
        for caso in sorted({r['caso'] for r in registros if r['fase']==fase}):
            grupo=[r for r in registros if r['fase']==fase and r['caso']==caso]
            esperado=385 if fase=='final' and caso in ['E0-ad','E4-d3-c1'] else 30
            if len(grupo)!=esperado:raise ValueError('Numero de replicas incorrecto.')
            fila=dict(fase=fase,caso=caso,n=len(grupo),horizonte=grupo[0]['horizonte'])
            for k in ['fraccion_comprometida','fraccion_trabajo','brote_extenso',
                      'dano_ponderado_acumulado','sanos_afectados_ticks','alertas_falsas']:
                v=[r[k] for r in grupo]
                fila[k+'_media']=statistics.mean(v);fila[k+'_desvio']=statistics.stdev(v)
            for k in ['infeccion_residual','propagacion_tardia','latencia_pendiente',
                      'truncamiento_propagacion','recuperacion_pendiente']:
                fila[k]=sum(r[k] for r in grupo)
            resumen.append(fila)
    for nombre,filas in [('corridas.csv',registros),('resumen.csv',resumen)]:
        with (salida/nombre).open('x',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(filas[0]));w.writeheader();w.writerows(filas)
    guardar(salida/'indice_datos.json',dict(corridas=indice,
        sha256_exportador=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    guardar(salida/'validacion_campana.json',dict(completas=2690,errores=0,
        piloto=990,final=1700,configuraciones=33,semillas_disjuntas=True,
        integridad_verificada=True,demanda_constante=True,
        horizontes={fase:sorted({r['horizonte'] for r in registros if r['fase']==fase}) for fase in semillas},
        truncamiento_final=sum(r['truncamiento_propagacion'] for r in registros if r['fase']=='final'),
        recuperacion_pendiente_final=sum(r['recuperacion_pendiente'] for r in registros if r['fase']=='final'),
        hash_registros=huella(registros)))
    for fase in ['piloto','final']:
        for nombre in ['protocolo.json','revision.json','resumen.csv','cierre-0001.json']:
            shutil.copyfile(raiz/fase/nombre,salida/(fase+'-'+nombre))
    print('Exportacion completa: 2690 corridas, hashes y controles verificados.',flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raiz',type=Path,default=Path('resultados/paso9'))
    p.add_argument('--salida',type=Path,default=Path('docs/evidencia/paso9'))
    a=p.parse_args();exportar(a.raiz,a.salida)
