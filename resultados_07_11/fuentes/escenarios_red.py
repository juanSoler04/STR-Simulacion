"""Esquema versionado y validacion integral de escenarios, sin dependencias extra."""
from copy import deepcopy
from ipaddress import IPv4Interface, IPv4Network, IPv4Address
import json
import math
from pathlib import Path
import networkx as nx
from politicas_red import migrar_v1, validar_referencias
from defensor import configuracion_defensa, validar_defensa
from actividad_empresarial import validar_actividad
from propagacion import configuracion_predeterminada, validar_propagacion

ESQUEMA = Path(__file__).with_name('escenarios') / 'esquema-v1.json'
ESQUEMA_V2 = ESQUEMA.with_name('esquema-v2.json')
ESQUEMA_V3 = ESQUEMA.with_name('esquema-v3.json')
ESQUEMA_V4 = ESQUEMA.with_name('esquema-v4.json')
ESQUEMA_V5 = ESQUEMA.with_name('esquema-v5.json')
ESQUEMA_V6 = ESQUEMA.with_name('esquema-v6.json')


def _forma(valor, regla, raiz, ruta='$'):
    """Valida el subconjunto de JSON Schema usado por nuestro esquema v1.

    No es un validador general: la semantica IPv4 y las referencias de red
    se comprueban posteriormente. No requiere jsonschema para ejecutar Mesa.
    """
    if '$ref' in regla:
        regla = raiz['$defs'][regla['$ref'].split('/')[-1]]
    tipo = regla.get('type')
    tipos = tipo if isinstance(tipo, list) else [tipo]
    valido = any({'object': type(valor) is dict, 'array': type(valor) is list,
                  'string': type(valor) is str, 'integer': type(valor) is int,
                  'number': type(valor) is int or (type(valor) is float and math.isfinite(valor)),
                  'boolean': type(valor) is bool, 'null': valor is None}.get(t, False) for t in tipos)
    if not valido:
        raise ValueError(f'{ruta}: tipo esperado {tipo}.')
    if 'const' in regla and valor != regla['const']:
        raise ValueError(f'{ruta}: version no soportada.')
    if 'enum' in regla and valor not in regla['enum']:
        raise ValueError(f'{ruta}: valor fuera de enumeracion.')
    if tipo == 'object':
        if set(regla.get('required', [])) - set(valor):
            raise ValueError(f'{ruta}: faltan campos obligatorios.')
        props = regla['properties']
        if set(valor) - set(props):
            raise ValueError(f'{ruta}: campos desconocidos {set(valor) - set(props)}.')
        for clave, dato in valor.items():
            _forma(dato, props[clave], raiz, f'{ruta}.{clave}')
    elif tipo == 'array':
        if not regla.get('minItems', 0) <= len(valor) <= regla.get('maxItems', float('inf')):
            raise ValueError(f'{ruta}: cantidad de elementos invalida.')
        if regla.get('uniqueItems') and len({json.dumps(v, sort_keys=True) for v in valor}) != len(valor):
            raise ValueError(f'{ruta}: elementos duplicados.')
        for i, dato in enumerate(valor):
            _forma(dato, regla['items'], raiz, f'{ruta}[{i}]')
    elif tipo in ('integer', 'number'):
        if not regla.get('minimum', -float('inf')) <= valor <= regla.get('maximum', float('inf')):
            raise ValueError(f'{ruta}: numero fuera de rango.')
    elif tipo == 'string' and len(valor.strip()) < regla.get('minLength', 0):
        raise ValueError(f'{ruta}: texto vacio.')


def leer_escenario(origen):
    if isinstance(origen, (str, Path)):
        with Path(origen).open(encoding='utf-8-sig') as archivo:
            origen = json.load(archivo)
    return validar_escenario(origen)


def dominios_vlan(config):
    """Componentes L2 de configuracion; ignora fallas temporales al validar."""
    grafo = nx.Graph()
    for pc in config['equipos']:
        interfaz = pc['interfaces'][0]
        grafo.add_node((pc['id'], 0, interfaz['vlan']))
    for router in config['routers']:
        for p in router['puertos']:
            grafo.add_node((router['id'], p['numero'], p['vlan']))
    for sw in config['switches']:
        for p in sw['puertos']:
            for vlan in p['vlans']:
                grafo.add_edge((sw['id'], p['numero'], vlan), (sw['id'], 'interno', vlan))
    for enlace in config['enlaces']:
        a, b = enlace['a'], enlace['b']
        for vlan in (v['id'] for v in config['vlans']):
            na = (a['dispositivo'], a['puerto'], vlan)
            nb = (b['dispositivo'], b['puerto'], vlan)
            if na in grafo and nb in grafo:
                grafo.add_edge(na, nb)
    return {n: i for i, componente in enumerate(nx.connected_components(grafo)) for n in componente}


def validar_escenario(config):
    if not isinstance(config, dict) or type(config.get('version')) is not int or config['version'] not in (1, 2, 3, 4, 5, 6):
        raise ValueError('Version de escenario no soportada; se admite 1 a 6.')
    archivo = {1: ESQUEMA, 2: ESQUEMA_V2, 3: ESQUEMA_V3, 4: ESQUEMA_V4, 5: ESQUEMA_V5, 6: ESQUEMA_V6}[config['version']]
    esquema = json.loads(archivo.read_text(encoding='utf-8'))
    _forma(config, esquema, esquema)
    config = migrar_v1(config) if config['version'] == 1 else deepcopy(config)
    validar_referencias(config)
    departamentos = set(config['departamentos'])
    vlans = {}
    for vlan in config['vlans']:
        if vlan['id'] in vlans:
            raise ValueError('ID VLAN duplicado.')
        red = IPv4Network(vlan['subred'], strict=True)
        if red.prefixlen > 30:
            raise ValueError('Solo se admiten subredes IPv4 hasta /30.')
        vlans[vlan['id']] = red
    dispositivos, puertos, interfaces = {}, {}, {}

    def dispositivo(datos, tipo):
        nombre = datos['id']
        if nombre in dispositivos:
            raise ValueError(f'Dispositivo duplicado: {nombre}.')
        dispositivos[nombre] = tipo
        return nombre

    def puerto(nombre, numero, valores):
        if (nombre, numero) in puertos:
            raise ValueError(f'Puerto repetido: {nombre}:{numero}.')
        if not set(valores) <= set(vlans):
            raise ValueError('Referencia VLAN inexistente.')
        puertos[nombre, numero] = set(valores)

    def interfaz(nombre, numero, datos):
        vlan = datos['vlan']
        if vlan not in vlans:
            raise ValueError('VLAN de interfaz inexistente.')
        ip = IPv4Interface(datos['ip'])
        if ip.network != vlans[vlan] or ip.ip in (ip.network.network_address, ip.network.broadcast_address):
            raise ValueError(f'IP o subred incompatible: {nombre}:{numero}.')
        interfaces[nombre, numero] = (vlan, ip)
        puerto(nombre, numero, [vlan])

    for pc in config['equipos']:
        nombre = dispositivo(pc, 'computadora')
        if pc['departamento'] not in departamentos:
            raise ValueError('Departamento inexistente.')
        interfaz(nombre, 0, pc['interfaces'][0])
    for sw in config['switches']:
        nombre = dispositivo(sw, 'switch')
        for p in sw['puertos']:
            if p['numero'] >= sw['capacidad'] or (p['modo'] == 'acceso' and len(p['vlans']) != 1):
                raise ValueError('Capacidad o pertenencia de acceso invalida.')
            puerto(nombre, p['numero'], p['vlans'])
    for router in config['routers']:
        nombre = dispositivo(router, 'router')
        redes = []
        for p in router['puertos']:
            if p['numero'] >= router['capacidad']:
                raise ValueError('Puerto excede capacidad del router.')
            interfaz(nombre, p['numero'], p)
            red = interfaces[nombre, p['numero']][1].network
            if any(red.overlaps(otra) for otra in redes):
                raise ValueError('Redes superpuestas en interfaces del mismo router.')
            redes.append(red)
        prefijos = set()
        for ruta in router['rutas']:
            red = IPv4Network(ruta['destino'], strict=True)
            if str(red) in prefijos or (nombre, ruta['puerto']) not in interfaces:
                raise ValueError('Ruta duplicada o interfaz de salida inexistente.')
            prefijos.add(str(red))
            salida = interfaces[nombre, ruta['puerto']][1]
            salto = ruta.get('siguiente_salto')
            if salto is None and not red.subnet_of(salida.network):
                raise ValueError('Ruta directa incompatible con interfaz de salida.')
            if salto is not None:
                ip = IPv4Address(salto)
                if ip not in salida.network or ip in (salida.ip, salida.network.network_address, salida.network.broadcast_address):
                    raise ValueError('Siguiente salto fuera de red o invalido.')
        vlans_router = {p['vlan'] for p in router['puertos']}
        for permiso in router['permisos']:
            if not {permiso['entrada'], permiso['salida']} <= vlans_router:
                raise ValueError('Permiso de transito refiere VLAN ajena al router.')

    usados, parejas = set(), set()
    for enlace in config['enlaces']:
        a, b = enlace['a'], enlace['b']
        extremos = [(e['dispositivo'], e['puerto']) for e in (a, b)]
        if any(e not in puertos for e in extremos):
            raise ValueError('Enlace refiere dispositivo o puerto no configurado.')
        if extremos[0][0] == extremos[1][0]:
            raise ValueError('No se admiten autoenlaces.')
        pareja = frozenset(e[0] for e in extremos)
        if usados.intersection(extremos) or pareja in parejas:
            raise ValueError('Puerto ocupado o enlace paralelo/duplicado.')
        usados.update(extremos)
        parejas.add(pareja)
        if not puertos[extremos[0]].intersection(puertos[extremos[1]]):
            raise ValueError('Enlace sin VLAN comun.')
        for extremo, otro in ((extremos[0], extremos[1]), (extremos[1], extremos[0])):
            if dispositivos[extremo[0]] != 'switch' and puertos[extremo] != puertos[otro]:
                # Un troncal puede llevar otras VLAN; solo la VLAN del endpoint se entrega.
                if not puertos[extremo] <= puertos[otro]:
                    raise ValueError('VLAN de interfaz no transportada por enlace.')

    dominios = dominios_vlan(config)
    direcciones = {}
    for extremo, (vlan, ip) in interfaces.items():
        dominio = dominios[(*extremo, vlan)]
        clave = (dominio, str(ip.ip))
        if clave in direcciones:
            raise ValueError('IP duplicada dentro del mismo dominio L2, incluidos gateways.')
        direcciones[clave] = extremo
    for pc in config['equipos']:
        datos = pc['interfaces'][0]
        if datos.get('gateway') is not None:
            ip = IPv4Address(datos['gateway'])
            vlan, interfaz_pc = interfaces[pc['id'], 0]
            dominio = dominios[pc['id'], 0, vlan]
            gateway = direcciones.get((dominio, str(ip)))
            if (ip not in interfaz_pc.network or gateway is None
                    or dispositivos[gateway[0]] != 'router'):
                raise ValueError('Gateway no es una interfaz de router en el dominio local.')
    for router in config['routers']:
        for ruta in router['rutas']:
            if ruta.get('siguiente_salto') is not None:
                vlan = interfaces[router['id'], ruta['puerto']][0]
                dominio = dominios[router['id'], ruta['puerto'], vlan]
                otro = direcciones.get((dominio, ruta['siguiente_salto']))
                if otro is None or dispositivos[otro[0]] != 'router':
                    raise ValueError('Siguiente salto no es un router del dominio de salida.')
    if config['version'] == 2:
        config['version'] = 3
        config['propagacion'] = configuracion_predeterminada(config)
    validar_propagacion(config)
    if config['version'] == 3:
        config['version'] = 4
        config['actividad'] = {'horizonte': 0, 'recursos': [], 'tareas': []}
    validar_actividad(config)
    if config['version'] == 4:
        config['version'] = 5
        config['defensa'] = configuracion_defensa()
    if config['version'] == 5:
        config['version'] = 6
        config['defensa']['prioridad_parcheo'] = 'aleatoria'
    validar_defensa(config)
    return config
