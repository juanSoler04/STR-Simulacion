"""Politicas dirigidas de inicio de conexiones abstractas, sin trafico real."""
from copy import deepcopy
from dataclasses import dataclass

ROLES = ('estacion', 'servidor_archivos', 'dominio', 'administracion')
PERFILES = ('permisivo', 'restringir_estaciones', 'separar_departamentos', 'empresa')


def politica_perfil(nombre):
    """Devuelve reglas materializadas; no modifica inventario, rutas o firewall."""
    if nombre not in PERFILES:
        raise ValueError(f'Perfil desconocido: {nombre}.')
    estaciones = {'roles': ['estacion']}
    bloqueo = dict(id='bloquear-smb-estaciones', accion='denegar',
                   origen=estaciones, destino=estaciones, servicios=['smb'])
    separacion = dict(id='separar-departamentos', accion='denegar',
                      origen={}, destino={}, departamentos_distintos=True)
    reglas = []
    if nombre == 'restringir_estaciones':
        reglas = [bloqueo]
    elif nombre == 'separar_departamentos':
        reglas = [separacion]
    elif nombre == 'empresa':
        reglas = [
            dict(id='administracion-autorizada', accion='permitir',
                 origen={'roles': ['administracion']}, destino={}, servicios=['administracion']),
            dict(id='acceso-archivos', accion='permitir', origen={'roles': ['estacion', 'administracion']},
                 destino={'roles': ['servidor_archivos']}, servicios=['smb']),
            dict(id='acceso-dominio', accion='permitir', origen={'roles': ['estacion', 'administracion', 'servidor_archivos']},
                 destino={'roles': ['dominio']}, servicios=['dominio']),
        ]
    return deepcopy(dict(nombre=nombre, predeterminada='denegar' if nombre == 'empresa' else 'permitir',
                         reglas=reglas))


def migrar_v1(config):
    """Compatibilidad identificada: todos estaciones, SMB y reglas permisivas."""
    config = deepcopy(config)
    config['version'] = 2
    config['catalogo_servicios'] = ['smb', 'dominio', 'administracion']
    config['politica'] = politica_perfil('permisivo')
    for pc in config['equipos']:
        pc.update(rol='estacion', servicios=['smb'],
                  firewall=dict(predeterminada='permitir', reglas=[]))
    return config


def validar_referencias(config):
    """Complementa el esquema: selectores y servicios deben referir al inventario."""
    ids = {p['id'] for p in config['equipos']}
    dominios = dict(equipos=ids, roles=set(ROLES), departamentos=set(config['departamentos']),
                    vlans={v['id'] for v in config['vlans']})
    servicios = set(config['catalogo_servicios'])

    def selector(datos):
        for campo, valores in datos.items():
            if not set(valores) <= dominios[campo]:
                raise ValueError(f'Selector refiere {campo} inexistentes.')

    def reglas(politica, host=False):
        vistos = set()
        for regla in politica['reglas']:
            if regla['id'] in vistos:
                raise ValueError('ID de regla duplicado en una tabla.')
            vistos.add(regla['id'])
            if 'servicios' in regla and not set(regla['servicios']) <= servicios:
                raise ValueError('Regla refiere servicio no declarado.')
            if host:
                selector(regla['remoto'])
            else:
                selector(regla['origen'])
                selector(regla['destino'])

    reglas(config['politica'])
    for pc in config['equipos']:
        if not set(pc['servicios']) <= servicios:
            raise ValueError('El endpoint ofrece un servicio no declarado.')
        reglas(pc['firewall'], host=True)


def _coincide(selector, pc):
    valores = dict(equipos=pc.pos, roles=pc.rol, departamentos=pc.departamento, vlans=pc.vlan)
    return all(valores[campo] in permitidos for campo, permitidos in selector.items())


def _global(politica, origen, destino, servicio):
    for regla in politica['reglas']:
        if 'servicios' in regla and servicio not in regla['servicios']:
            continue
        if not _coincide(regla['origen'], origen) or not _coincide(regla['destino'], destino):
            continue
        if ('departamentos_distintos' in regla
                and (origen.departamento != destino.departamento) != regla['departamentos_distintos']):
            continue
        return regla['accion'] == 'permitir', regla['id']
    return politica['predeterminada'] == 'permitir', 'predeterminada'


def _host(pc, remoto, direccion, servicio):
    for regla in pc.firewall['reglas']:
        if regla['direccion'] != direccion or not _coincide(regla['remoto'], remoto):
            continue
        if 'servicios' in regla and servicio not in regla['servicios']:
            continue
        return regla['accion'] == 'permitir', regla['id']
    return pc.firewall['predeterminada'] == 'permitir', 'predeterminada'


@dataclass(frozen=True)
class ResultadoContacto:
    permitido: bool
    motivo: str
    origen: str
    destino: str
    servicio: str
    contexto: str
    regla: str | None = None
    ida: tuple = ()
    vuelta: tuple = ()


def consultar_contacto(modelo, origen, destino, servicio, contexto='legitimo'):
    """Consulta pura de una solicitud con retorno atomico, sin abrir sesiones.

    Global y host controlan el INICIO dirigido. La respuesta de esta misma
    solicitud no vuelve a evaluar reglas de inicio inversas, pero requiere
    retorno de red. No hay un contexto 'respuesta' capaz de saltar controles.
    El proposito no cambia las reglas; solo explicita persistencia tras cifrado.
    """
    if contexto not in ('ataque', 'legitimo'):
        raise ValueError('Contexto debe ser ataque o legitimo.')
    if not isinstance(servicio, str) or not servicio:
        raise ValueError('El servicio debe ser un identificador no vacio.')
    caminos = {}

    def resultado(permitido, motivo, regla=None):
        return ResultadoContacto(permitido, motivo, origen, destino, servicio, contexto,
                                 regla=regla, **caminos)

    pcs = modelo.equipos()
    if origen not in pcs or destino not in pcs:
        return resultado(False, 'endpoint_inexistente')
    if origen == destino:
        return resultado(False, 'mismo_equipo')
    if servicio not in modelo.catalogo_servicios:
        return resultado(False, 'servicio_desconocido')
    a, b = pcs[origen], pcs[destino]
    for lado, nombre, pc in [('origen', origen, a), ('destino', destino, b)]:
        if not modelo.G.nodes[nombre].get('activo', True):
            return resultado(False, lado + '_inactivo')
        if not pc.disponible:
            return resultado(False, lado + '_indisponible')
        if pc.aislado:
            return resultado(False, lado + '_aislado')
        if pc.cifrado and not (lado == 'origen' and contexto == 'ataque' and modelo.propaga_cifrado):
            return resultado(False, lado + '_cifrado')
    red = modelo.consultar_red(origen, destino)
    caminos.update(ida=red.ida, vuelta=red.vuelta)
    if not red.permitido:
        return resultado(False, red.motivo)
    permitido, regla = _global(modelo.politica, a, b, servicio)
    if not permitido:
        return resultado(False, 'regla_denegada', regla)
    for pc, remoto, direccion in [(a, b, 'salida'), (b, a, 'entrada')]:
        permitido, regla_host = _host(pc, remoto, direccion, servicio)
        if not permitido:
            return resultado(False, 'firewall_' + direccion, regla_host)
    if servicio not in b.servicios:
        return resultado(False, 'servicio_cerrado')
    return resultado(True, 'permitido', regla)
