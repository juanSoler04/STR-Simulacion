"""Construccion de redes desde inventarios validados y direcciones explicitas."""
from copy import deepcopy
from ipaddress import IPv4Interface
import mesa
import networkx as nx
from escenarios_red import leer_escenario
from modelo_agentes import ComputadoraAgent, Router, Switch


def escenario_sencillo(num_computadoras=5):
    """Caso didactico configurable; conserva nombres y puertos de versiones previas."""
    config = dict(version=1, id=f'demo-{num_computadoras}', departamentos=['demo'],
                  vlans=[dict(id=1, nombre='demo', subred='192.168.1.0/24')],
                  equipos=[], switches=[], routers=[dict(id='router1', capacidad=8,
                    puertos=[dict(numero=0, ip='192.168.1.1/24', vlan=1)],
                    rutas=[dict(destino='192.168.1.0/24', puerto=0)], permisos=[],
                    enrutamiento=True)], enlaces=[])
    def enlace(a, pa, b, pb):
        config['enlaces'].append(dict(a=dict(dispositivo=a, puerto=pa),
                                       b=dict(dispositivo=b, puerto=pb)))
    for numero in range(1, num_computadoras + 1):
        config['equipos'].append(dict(id=f'computadora{numero}', departamento='demo',
            interfaces=[dict(ip=f'192.168.1.{numero+1}/24', vlan=1, gateway='192.168.1.1')],
            estado=dict(infeccion='PROPAGANDO' if numero == 1 else 'LIMPIO',
                        vulnerable=numero in (2, 3))))
    for indice in range((num_computadoras + 5) // 6):
        nombre = f'switch{indice+1}'
        config['switches'].append(dict(id=nombre, capacidad=8, puertos=[
            dict(numero=p, modo='troncal' if p in (6, 7) else 'acceso', vlans=[1])
            for p in range(8)]))
        if indice == 0:
            enlace('router1', 0, nombre, 6)
        else:
            enlace(f'switch{indice}', 7, nombre, 6)
        for p in range(6):
            numero = indice * 6 + p + 1
            if numero <= num_computadoras:
                enlace(nombre, p, f'computadora{numero}', 0)
    return config


def crear_red_desde_escenario(modelo, escenario, tiempo_t=3):
    # Toda validacion ocurre antes de crear agentes o dispositivos.
    config = leer_escenario(escenario)
    grafo = nx.Graph(direccionamiento='estatico', escenario=deepcopy(config))
    switches, routers, pcs = {}, {}, {}
    for datos in config['equipos']:
        interfaz = datos['interfaces'][0]
        direccion = IPv4Interface(interfaz['ip'])
        pc = ComputadoraAgent(modelo, str(direccion.ip), str(direccion.netmask))
        pc.gateway = interfaz.get('gateway')
        pc.vlan = interfaz['vlan']
        pc.departamento = datos['departamento']
        pc.rol = datos['rol']
        pc.servicios = set(datos['servicios'])
        pc.firewall = deepcopy(datos['firewall'])
        pc.tiempo_t = tiempo_t
        pcs[datos['id']] = pc
        grafo.add_node(datos['id'], tipo='computadora', activo=datos.get('activo', True), dispositivo=pc)
    for datos in config['switches']:
        sw = Switch(datos['id'], grafo, datos['capacidad'])
        sw.vlan_puertos = {}
        for p in datos['puertos']:
            sw.configurar_vlan(p['numero'], p['modo'],
                vlan=p['vlans'][0] if p['modo'] == 'acceso' else None,
                vlans=p['vlans'] if p['modo'] == 'troncal' else None)
        grafo.nodes[sw.nombre]['activo'] = datos.get('activo', True)
        switches[sw.nombre] = sw
    for datos in config['routers']:
        router = Router(datos['id'], grafo, datos['capacidad'])
        router.vlan_puertos = {}
        for p in datos['puertos']:
            router._redes[p['numero']] = IPv4Interface(p['ip'])
            router.configurar_vlan(p['numero'], vlan=p['vlan'])
        router.rutas = deepcopy(datos['rutas'])
        router.permisos = {(p['entrada'], p['salida']) for p in datos['permisos']}
        router.enrutamiento = datos['enrutamiento']
        grafo.nodes[router.nombre]['activo'] = datos.get('activo', True)
        routers[router.nombre] = router
    for enlace in config['enlaces']:
        a, b = enlace['a'], enlace['b']
        da = grafo.nodes[a['dispositivo']]['dispositivo']
        db = grafo.nodes[b['dispositivo']]['dispositivo']
        if isinstance(da, Switch):
            da.conectar(b['dispositivo'], puerto=a['puerto'],
                        puerto_destino=b['puerto'] if isinstance(db, Switch) else None)
        elif isinstance(db, Switch):
            db.conectar(a['dispositivo'], puerto=b['puerto'])
        else:
            grafo.add_edge(a['dispositivo'], b['dispositivo'], puertos={})
        arista = grafo.edges[a['dispositivo'], b['dispositivo']]
        arista['puertos'] = {a['dispositivo']: a['puerto'], b['dispositivo']: b['puerto']}
        arista['activo'] = enlace.get('activo', True)
    grid = mesa.space.NetworkGrid(grafo)
    for nombre, pc in pcs.items():
        grid.place_agent(pc, nombre)
    return grafo, grid, switches, routers


def crear_red_sencilla(modelo, num_computadoras=5, tiempo_t=3):
    return crear_red_desde_escenario(modelo, escenario_sencillo(num_computadoras), tiempo_t)
