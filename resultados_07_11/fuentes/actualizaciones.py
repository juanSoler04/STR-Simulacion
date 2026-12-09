"""Estado de parcheo previo a la infección, independiente de la topología."""
from copy import deepcopy
from hashlib import sha256
from math import ceil, isfinite


def configurar_actualizaciones(escenario, proporcion):
    if isinstance(proporcion,bool) or not isinstance(proporcion,(int,float)) or not isfinite(proporcion) or not 0<=proporcion<=1:
        raise ValueError('La proporción de PCs desactualizadas debe estar entre 0 y 1.')
    c=deepcopy(escenario)
    sanos=[p for p in c['equipos'] if p['estado']['infeccion'] not in {'LATENTE','PROPAGANDO'}]
    orden=sorted(sanos,key=lambda p:(sha256(('actualizaciones:'+p['id']).encode()).hexdigest(),p['id']))
    desactualizados={p['id'] for p in orden[:ceil(proporcion*len(orden))]}
    for p in c['equipos']:
        # El paciente cero ya estaba comprometido; se declara desactualizado.
        p['estado']['vulnerable']=p['id'] in desactualizados or p['estado']['infeccion'] in {'LATENTE','PROPAGANDO'}
    return c
