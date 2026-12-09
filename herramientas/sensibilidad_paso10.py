"""Diseno exploratorio previo a ejecutar: semillas nuevas y escenarios congelados."""
import argparse
from copy import deepcopy
from itertools import product
import hashlib
import json
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source.diseno_experimental import catalogo, especificacion
from source.escenarios_red import leer_escenario
from source.experimentos import ejecutar_campana, guardar, cargar


def agregar_switches(c):
    """Una unidad de 16 puertos por departamento, en lugar de dos en cadena."""
    for prefijo,vlan in [('ad',10),('op',20)]:
        primero,segundo='sw-'+prefijo+'1','sw-'+prefijo+'2'
        c['switches']=[s for s in c['switches'] if s['id']!=segundo]
        sw=next(s for s in c['switches'] if s['id']==primero)
        sw['capacidad']=16
        sw['puertos']=[dict(numero=i,modo='acceso' if i<12 else 'troncal',vlans=[vlan]) for i in range(16)]
        enlaces=[]
        for e in c['enlaces']:
            dispositivos={e[k]['dispositivo'] for k in ('a','b')}
            if dispositivos=={primero,segundo}:continue
            e=deepcopy(e)
            for k in ('a','b'):
                punto=e[k];otro=e['b' if k=='a' else 'a']['dispositivo']
                if punto['dispositivo']==segundo:
                    punto.update(dispositivo=primero,puerto=punto['puerto']+6)
                elif punto['dispositivo']==primero and otro=='router1':punto['puerto']=12
            enlaces.append(e)
        c['enlaces']=enlaces
    return leer_escenario(c)


def diseno():
    originales,_=catalogo(400)
    origen={c['id']:c for c in originales}
    casos=[];factores=[]
    def agregar(id,base,**f):
        c=deepcopy(origen[base]);c['id']=id
        c['parametros']['prob_infeccion']=f.get('probabilidad',.6)
        c['parametros']['latencia']=f.get('latencia',1)
        c['escenario']['propagacion']['presupuesto_intentos']=f.get('intentos',1)
        # Mundo fijo anidado; sorteo por host independiente de los del motor.
        for p in c['escenario']['equipos']:
            u=int(hashlib.sha256(('paso10-vulnerabilidad:'+p['id']).encode()).hexdigest(),16)/2**256
            p['estado']['vulnerable']=p['id']=='ad01' or u<f.get('prevalencia',1.)
        if f.get('topologia')=='agregada':c['escenario']=agregar_switches(c['escenario'])
        c['escenario']=leer_escenario(c['escenario'])
        casos.append(c);factores.append(dict(caso=id,base=base,**f))
    for prob,prev,lat,respuesta in product([.3,.9],[.5,1.],[1,3],[False,True]):
        agregar(f'F-p{prob}-v{prev}-l{lat}-r{int(respuesta)}','E4-d3-c1' if respuesta else 'E0-ad',
                grupo='factorial',probabilidad=prob,prevalencia=prev,latencia=lat,respuesta=respuesta)
    for base in ['E0-ad','E4-d3-c1']:
        agregar('central-'+base,base,grupo='central')
        agregar('intentos3-'+base,base,grupo='presupuesto',intentos=3)
    for topologia in ['cadena','agregada']:
        agregar('S1-'+topologia,'E7-PC-S1',grupo='estructura',topologia=topologia)
    return especificacion(casos,range(20000,20020),400,'paso10-sensibilidad'),factores


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida',type=Path,default=Path('resultados/paso10/sensibilidad'))
    p.add_argument('--trabajadores',type=int,default=3)
    p.add_argument('--preparar',action='store_true')
    a=p.parse_args();spec,factores=diseno();a.salida.mkdir(parents=True,exist_ok=True)
    for nombre,valor in [('plan.json',spec),('factores.json',factores)]:
        ruta=a.salida/nombre
        if ruta.exists():
            if cargar(ruta)!=valor:raise ValueError('Diseno cambiado; usar carpeta nueva.')
        else:guardar(ruta,valor)
    if a.preparar:return
    inicio=time.perf_counter()
    def progreso(n,total,fila):
        if n%20==0 or n==total:print(f'Sensibilidad {n}/{total}: {fila["caso"]} {fila["estado"]}; {time.perf_counter()-inicio:.0f}s',flush=True)
    informe=ejecutar_campana(spec,a.salida/'campana',trabajadores=a.trabajadores,progreso=progreso)
    print(dict(completas=informe['completas'],errores=informe['errores']),flush=True)
    if informe['errores']:raise RuntimeError('Resolver errores antes de analizar.')


if __name__=='__main__':main()
