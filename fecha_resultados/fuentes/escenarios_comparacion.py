"""Comparación de estaciones en una, dos o cuatro subredes enrutadas."""
from escenarios_red import leer_escenario
from actualizaciones import configurar_actualizaciones
from defensor import defensa_desactivada


def escenario_empresarial(redes, horizonte=200, cantidad_pcs=100):
    if type(redes) is not int or redes not in (1, 2, 4):
        raise ValueError('Usá 1, 2 o 4 redes.')
    if type(cantidad_pcs) is not int or not 2<=cantidad_pcs<=100:
        raise ValueError('La cantidad de PCs debe estar entre 2 y 100.')
    c=dict(version=1,id=f'{cantidad_pcs}pc-{redes}redes',departamentos=['empresa'],
           vlans=[],equipos=[],switches=[],routers=[],enlaces=[])
    router=dict(id='router1',capacidad=8,enrutamiento=True,puertos=[],rutas=[],
                permisos=[dict(entrada=a,salida=b) for a in range(1,redes+1)
                          for b in range(1,redes+1) if a!=b])
    def conectar(a,pa,b,pb):
        c['enlaces'].append(dict(a=dict(dispositivo=a,puerto=pa),b=dict(dispositivo=b,puerto=pb)))
    numero=0
    for red in range(1,redes+1):
        puertos=[]
        switch=f'switch{red}'
        cantidad=cantidad_pcs//redes + (red<=cantidad_pcs%redes)
        c['vlans'].append(dict(id=red,nombre=f'Red {red}',subred=f'10.0.{red}.0/24'))
        router['puertos'].append(dict(numero=red-1,vlan=red,ip=f'10.0.{red}.1/24'))
        router['rutas'].append(dict(destino=f'10.0.{red}.0/24',puerto=red-1))
        for local in range(cantidad):
            nombre=f'pc{numero+1:02}'
            c['equipos'].append(dict(id=nombre,departamento='empresa',
                interfaces=[dict(ip=f'10.0.{red}.{local+2}/24',vlan=red,gateway=f'10.0.{red}.1')],
                estado=dict(infeccion='PROPAGANDO' if numero==0 else 'LIMPIO',vulnerable=True)))
            puertos.append(dict(numero=local,modo='acceso',vlans=[red]))
            conectar(nombre,0,switch,local)
            numero+=1
        puertos.append(dict(numero=cantidad_pcs,modo='acceso',vlans=[red]))
        conectar('router1',red-1,switch,cantidad_pcs)
        c['switches'].append(dict(id=switch,capacidad=max(48,2**cantidad_pcs.bit_length()),puertos=puertos))
    c['routers']=[router]
    c=leer_escenario(c)
    for p in c['equipos']:
        p.update(rol='estacion',servicios=['smb'])
    # Rangos ciegos de busqueda: incluyen direcciones vacias, no un inventario de PCs.
    # El mismo espacio se explora en las tres distribuciones para comparar presupuestos.
    c['propagacion'].update(presupuesto_descubrimiento=3,presupuesto_intentos=1,preferencia_local=.8,
        redes_descubrimiento=['10.0.0.0/21'],conocimiento_inicial=[])
    c['defensa']=defensa_desactivada(c['defensa'])
    c['defensa']['horizonte']=horizonte
    c['actividad']=dict(horizonte=horizonte,
        recursos=[dict(id='local-'+p['id'],equipo=p['id'],unidades=10,criticidad=1,
                       lectores=[p['id']],escritores=[p['id']]) for p in c['equipos']],
        tareas=[dict(id='trabajo-'+p['id'],rol='estacion',origenes=[p['id']],periodo=1,
                     dependencias=[dict(destino=c['equipos'][(i+1)%cantidad_pcs]['id'],servicio='smb',operacion='servicio')])
                for i,p in enumerate(c['equipos'])])
    return leer_escenario(configurar_actualizaciones(c,.7))


def casos_empresariales(horizonte=200,cantidad_pcs=100):
    return [dict(id=f'{cantidad_pcs}pc-{n}redes',escenario=escenario_empresarial(n,horizonte,cantidad_pcs),
                 parametros=dict(prob_infeccion=.6,tiempo_t=20,latencia=1,propaga_cifrado=False,
                                 proporcion_desactualizadas=.7))
            for n in (1,2,4)]


def casos_100_pc(horizonte=200):
    return casos_empresariales(horizonte,100)


def escenario_30_pc(redes,horizonte=200):
    """Compatibilidad con archivos y controles anteriores; no se precarga en GUI."""
    return escenario_empresarial(redes,horizonte,30)


def casos_30_pc(horizonte=200):
    return casos_empresariales(horizonte,30)
