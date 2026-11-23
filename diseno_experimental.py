"""Catalogo previo a resultados E0-E5/E7/E8; supuestos sinteticos explicitos."""
from copy import deepcopy
from itertools import product
from pathlib import Path
from escenarios_red import leer_escenario
from politicas_red import politica_perfil


def referencia(horizonte=200):
    c=leer_escenario(Path(__file__).resolve().parent/'escenarios/empresa_actividad.json')
    c['id']='empresa-referencia-paso9'
    for p in c['equipos']:
        p['estado']=dict(infeccion='PROPAGANDO' if p['id']=='ad01' else 'LIMPIO',
                         vulnerable=True, aislado=False, disponible=True, cifrado=False)
    ad=[p['id'] for p in c['equipos'] if p['id'].startswith('ad') and p['rol']=='estacion']
    op=[p['id'] for p in c['equipos'] if p['id'].startswith('op')]
    recursos=[dict(id='local-'+p['id'],equipo=p['id'],unidades=10,criticidad=
        5 if p['rol'] in ['servidor_archivos','dominio'] else 3 if p['rol']=='administracion' else 1,
        lectores=[p['id']],escritores=[p['id']]) for p in c['equipos']]
    tareas=[]
    for grupo,ids,servidor in [('ad',ad,'archivos01'),('op',op,'archivos02')]:
        recursos.append(dict(id='compartido-'+grupo,equipo=servidor,unidades=100,criticidad=5,
                              lectores=ids+['admin01'],escritores=ids+['admin01']))
        tareas.append(dict(id='trabajo-'+grupo,rol='estacion',origenes=ids,periodo=1,
            dependencias=[dict(destino='dominio01',servicio='dominio',operacion='servicio'),
                          dict(destino=servidor,servicio='smb',operacion='leer',recurso='compartido-'+grupo)]))
    for rol,dest,servicio in [('servidor_archivos','dominio01','dominio'),
                             ('dominio','admin01','administracion'),('administracion','archivos01','administracion')]:
        tareas.append(dict(id='trabajo-'+rol,rol=rol,periodo=1,
                           dependencias=[dict(destino=dest,servicio=servicio,operacion='servicio')]))
    c['actividad']=dict(horizonte=horizonte,recursos=recursos,tareas=tareas)
    c['propagacion'].update(dict(presupuesto_descubrimiento=3,presupuesto_intentos=1,preferencia_local=.8,
        conocimiento_inicial=[dict(origen=p['id'],direcciones=[ip for ip in ['192.168.30.2','192.168.30.3']
            if ip != p['interfaces'][0]['ip'].split('/')[0]]) for p in c['equipos']]))
    c['politica']=politica_perfil('permisivo')
    c['defensa'].update(dict(activo=False,horizonte=horizonte,cobertura=.8,prob_observacion=.8,
        falsas_alertas=.01,ventana=3,umbral=4,capacidad=1,prioridad='fifo',respuesta='pc',espera=8,
        s1=False,umbral_switch=4,limpiar=True,demora_limpieza=1,restaurar=True,demora_restauracion=2,
        parchear=False,parcheo_inicial=0,prioridad_parcheo='aleatoria',campanas=[],
        intervenciones=[dict(tipo=t,demora=3,duracion=8) for t in ['pc','puerto','segmento','switch']],
        criticidades=[dict(equipo=p['id'],criticidad=5 if p['rol'] in ['servidor_archivos','dominio'] else
                          3 if p['rol']=='administracion' else 1) for p in c['equipos']]))
    return leer_escenario(c)


def politica_necesaria(e2=False):
    p=politica_perfil('empresa')
    p['nombre']='roles-entre-segmentos'+('-e2' if e2 else '')
    p['reglas'].insert(0,dict(id='mismo-departamento',accion='permitir',origen={},destino={},departamentos_distintos=False))
    p['reglas'].append(dict(id='dominio-administracion',accion='permitir',origen={'roles':['dominio']},
        destino={'equipos':['admin01']},servicios=['administracion']))
    if e2: p['reglas'].insert(0,politica_perfil('restringir_estaciones')['reglas'][0])
    return p


def catalogo(horizonte=200):
    base=referencia(horizonte)
    casos=[]; filas=[]
    def agregar(id,experimento,**cambios):
        c=deepcopy(base)
        paciente=cambios.pop('paciente','ad01')
        for p in c['equipos']: p['estado']['infeccion']='PROPAGANDO' if p['id']==paciente else 'LIMPIO'
        if 'politica' in cambios: c['politica']=cambios.pop('politica')
        c['defensa'].update(cambios.pop('defensa',{}))
        p=dict(prob_infeccion=.6,tiempo_t=20,latencia=1,propaga_cifrado=False)
        p.update(cambios)
        caso=dict(id=id,escenario=leer_escenario(c),parametros=p)
        casos.append(caso); filas.append(dict(experimento=experimento,caso=id))
        return id
    agregar('E0-ad','E0')
    for paciente in ['op01','archivos01','admin01']: agregar('E0-'+paciente,'E0',paciente=paciente)
    for orden,cob in product(['aleatoria','criticidad'],[.25,.5,.75,1]):
        agregar(f'E1-{orden}-{int(cob*100)}','E1',defensa=dict(parcheo_inicial=cob,prioridad_parcheo=orden))
    filas.append(dict(experimento='E1',caso='E0-ad',nivel='cobertura-0'))
    agregar('E2','E2',politica=politica_perfil('restringir_estaciones'))
    agregar('E3-roles','E3',politica=politica_necesaria())
    agregar('E3-roles-e2','E3',politica=politica_necesaria(True))
    for demora,capacidad in product([1,3,5],[1,3]):
        agregar(f'E4-d{demora}-c{capacidad}','E4',defensa=dict(activo=True,capacidad=capacidad,
            intervenciones=[dict(tipo=t,demora=demora,duracion=8) for t in ['pc','puerto','segmento','switch']]))
    existentes={(0,0,0):'E0-ad',(1,0,0):'E1-aleatoria-75',(0,1,0):'E2',(0,0,1):'E4-d3-c1'}
    for parche,e2,respuesta in product([0,1],repeat=3):
        factores=(parche,e2,respuesta)
        id=existentes.get(factores)
        if id is None:
            id=f'E5-p{parche}-e{e2}-r{respuesta}'
            agregar(id,'E5',politica=politica_perfil('restringir_estaciones' if e2 else 'permisivo'),
                    defensa=dict(activo=bool(respuesta),parcheo_inicial=.75 if parche else 0))
        filas.append(dict(experimento='E5',caso=id,factores=list(factores)))
    agregar('E7-PC-S1','E7',defensa=dict(activo=True,s1=True))
    filas.extend([dict(experimento='E7',caso='E0-ad',nivel='sin-respuesta'),
                  dict(experimento='E7',caso='E4-d3-c1',nivel='solo-PC')])
    for prioridad in ['fifo','criticidad','conectividad','combinada']:
        agregar('E8-'+prioridad,'E8',politica=politica_necesaria(),defensa=dict(activo=True,prioridad=prioridad))
    agregar('control-sin-infeccion','control',paciente=None)
    agregar('control-prob-0','control',prob_infeccion=0)
    agregar('control-prob-1','control',prob_infeccion=1)
    return casos,filas


def especificacion(casos,semillas,horizonte,id):
    return dict(version=1,id=id,horizonte=horizonte,semillas=list(semillas),casos=deepcopy(casos))
