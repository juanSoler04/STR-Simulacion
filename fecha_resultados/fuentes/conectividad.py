"""Entrega L2 y rutas IPv4 abstractas con verificacion de ida y retorno."""
from collections import deque
from dataclasses import dataclass
from ipaddress import IPv4Address, IPv4Network


@dataclass(frozen=True)
class ResultadoRed:
    permitido: bool
    motivo: str
    ida: tuple = ()
    vuelta: tuple = ()


def _vlans(grafo, nombre, puerto):
    datos = grafo.nodes[nombre]
    obj = datos.get('dispositivo')
    if datos['tipo'] == 'computadora':
        return {obj.vlan} if puerto == 0 and obj else set()
    config = obj.vlan_puertos.get(puerto, {}) if obj else {}
    return set(config.get('vlans', [config['vlan']] if 'vlan' in config else []))


def camino_local(grafo, origen, destino, vlan):
    """Los extremos son (dispositivo, puerto); solo switches reenvian L2."""
    a, b = origen[0], destino[0]
    if (a not in grafo or b not in grafo or not grafo.nodes[a].get('activo', True)
            or not grafo.nodes[b].get('activo', True)):
        return ()
    cola, vistos = deque([(a, (a,))]), {a}
    while cola:
        actual, camino = cola.popleft()
        for vecino in sorted(grafo.neighbors(actual)):
            enlace = grafo.edges[actual, vecino]
            if vecino in vistos or not enlace.get('activo', True) or not grafo.nodes[vecino].get('activo', True):
                continue
            puertos = enlace.get('puertos', {})
            pa = puertos.get(actual, 0 if grafo.nodes[actual]['tipo'] == 'computadora' else None)
            pb = puertos.get(vecino, 0 if grafo.nodes[vecino]['tipo'] == 'computadora' else None)
            if actual == a and pa != origen[1]:
                continue
            if vlan not in _vlans(grafo, actual, pa) or vlan not in _vlans(grafo, vecino, pb):
                continue
            if vecino == b and pb == destino[1]:
                return camino + (vecino,)
            if grafo.nodes[vecino]['tipo'] == 'switch':
                vistos.add(vecino)
                cola.append((vecino, camino + (vecino,)))
    return ()


def _buscar_router(grafo, ip, vlan, desde):
    for nombre, datos in sorted(grafo.nodes(data=True)):
        if datos['tipo'] != 'router':
            continue
        router = datos['dispositivo']
        for puerto, interfaz in enumerate(router._redes):
            if interfaz and str(interfaz.ip) == ip and vlan in _vlans(grafo, nombre, puerto):
                camino = camino_local(grafo, desde, (nombre, puerto), vlan)
                if camino:
                    return nombre, puerto, camino
    return None


def _ruta_router(grafo, nombre, entrada, destino, vistos):
    if nombre in vistos:
        return (), 'bucle_rutas'
    vistos = vistos | {nombre}
    router = grafo.nodes[nombre]['dispositivo']
    if not grafo.nodes[nombre].get('activo', True) or not router.enrutamiento:
        return (), 'router_inactivo'
    pc = grafo.nodes[destino]['dispositivo']
    candidatas = [r for r in router.rutas if IPv4Address(pc.ip) in IPv4Network(r['destino'])]
    if not candidatas:
        return (), 'sin_ruta'
    ruta = max(candidatas, key=lambda r: IPv4Network(r['destino']).prefixlen)
    salida = ruta['puerto']
    red_entrada, red_salida = router._redes[entrada], router._redes[salida]
    if red_entrada is None or red_salida is None:
        return (), 'interfaz_sin_configurar'
    vlan_entrada = router.vlan_puertos[entrada]['vlan']
    vlan_salida = router.vlan_puertos[salida]['vlan']
    if (vlan_entrada, vlan_salida) not in router.permisos:
        return (), 'transito_denegado'
    salto = ruta.get('siguiente_salto')
    if salto is None:
        if pc.vlan != vlan_salida or IPv4Address(pc.ip) not in red_salida.network:
            return (), 'destino_fuera_de_segmento'
        camino = camino_local(grafo, (nombre, salida), (destino, 0), vlan_salida)
        return (camino, 'permitido' if camino else 'sin_camino_local')
    siguiente = _buscar_router(grafo, salto, vlan_salida, (nombre, salida))
    if siguiente is None:
        return (), 'siguiente_salto_inaccesible'
    otro, puerto, camino = siguiente
    resto, motivo = _ruta_router(grafo, otro, puerto, destino, vistos)
    return (camino + resto[1:], 'permitido') if resto else ((), motivo)


def _ida(grafo, origen, destino):
    pc = grafo.nodes[origen]['dispositivo']
    objetivo = grafo.nodes[destino]['dispositivo']
    if not grafo.nodes[origen].get('activo', True) or not grafo.nodes[destino].get('activo', True):
        return (), 'equipo_inactivo'
    if IPv4Address(objetivo.ip) in pc._interfaz.network:
        if pc.vlan != objetivo.vlan:
            return (), 'vlan_distinta'
        camino = camino_local(grafo, (origen, 0), (destino, 0), pc.vlan)
        return camino, 'permitido' if camino else 'sin_camino_local'
    if pc.gateway is None:
        return (), 'sin_gateway'
    gateway = _buscar_router(grafo, pc.gateway, pc.vlan, (origen, 0))
    if gateway is None:
        return (), 'gateway_inaccesible'
    nombre, puerto, camino = gateway
    resto, motivo = _ruta_router(grafo, nombre, puerto, destino, set())
    return (camino + resto[1:], 'permitido') if resto else ((), motivo)


def consultar_red(grafo, origen, destino):
    """Conexion abstracta completa. Los filtros de servicio se agregan en paso 4."""
    for nombre in (origen, destino):
        if nombre not in grafo or grafo.nodes[nombre].get('tipo') != 'computadora':
            return ResultadoRed(False, 'endpoint_inexistente')
    if origen == destino:
        return ResultadoRed(False, 'mismo_equipo')
    ida, motivo = _ida(grafo, origen, destino)
    if not ida:
        return ResultadoRed(False, motivo)
    vuelta, motivo = _ida(grafo, destino, origen)
    if not vuelta:
        return ResultadoRed(False, 'retorno_' + motivo, ida)
    return ResultadoRed(True, 'permitido', ida, vuelta)
