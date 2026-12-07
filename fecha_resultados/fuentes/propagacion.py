"""Descubrimiento y propagacion abstractos con informacion local acotada."""
from copy import deepcopy
from dataclasses import asdict
from functools import lru_cache
from ipaddress import IPv4Address, IPv4Network, collapse_addresses

MAX_DIRECCIONES = 4096


@lru_cache(maxsize=32768)
def _direccion_local(ip,subred):
    """Clasificación IPv4 inmutable; no consulta estados ni consume sorteos."""
    return IPv4Address(ip) in IPv4Network(subred)


def configuracion_predeterminada(escenario):
    # Ventana sintetica acotada, declarada sin consultar los hosts o sus estados.
    redes = {IPv4Network(p['interfaces'][0]['ip'], strict=False) for p in escenario['equipos']}
    ventanas = list(redes)
    return dict(mecanismo='worm', servicio='smb', presupuesto_descubrimiento=3,
                presupuesto_intentos=1, preferencia_local=0.8,
                redes_descubrimiento=[str(r) for r in collapse_addresses(ventanas)],
                conocimiento_inicial=[])


def validar_propagacion(escenario):
    """Tipos validados por esquema v3; aqui limites, direcciones y referencias."""
    config = escenario['propagacion']
    redes, total = [], 0
    for dato in config['redes_descubrimiento']:
        red = IPv4Network(dato, strict=True)
        if any(red.overlaps(otra) for otra in redes):
            raise ValueError('Los rangos de descubrimiento no pueden superponerse.')
        total += red.num_addresses if red.prefixlen >= 31 else red.num_addresses - 2
        if total > MAX_DIRECCIONES:
            raise ValueError(f'Descubrimiento admite hasta {MAX_DIRECCIONES} direcciones candidatas.')
        redes.append(red)
    if config['servicio'] not in escenario['catalogo_servicios']:
        raise ValueError('Servicio de propagacion no declarado.')
    pcs = {p['id']: p for p in escenario['equipos']}
    vistos = set()
    for entrada in config['conocimiento_inicial']:
        origen = entrada['origen']
        if origen not in pcs or origen in vistos:
            raise ValueError('Origen de conocimiento inexistente o repetido.')
        vistos.add(origen)
        propia = pcs[origen]['interfaces'][0]['ip'].split('/')[0]
        ips = [str(IPv4Address(ip)) for ip in entrada['direcciones']]
        if propia in ips or len(ips) != len(set(ips)):
            raise ValueError('Conocimiento inicial duplicado o referido a la IP propia.')


def seleccionar_destinos(direcciones, subred, presupuesto, preferencia_local, sorteo, proceso, tick, origen):
    """Politica fija pura: no recibe agentes, servicios ni estados ocultos.

    Sin reemplazo dentro del tick; OR entre alternativas de una clase y
    preferencia probabilistica por clase local/remota, con alternativa si vacia.
    """
    red = IPv4Network(subred)
    clave_red=str(red)
    locales = sorted({ip for ip in direcciones if _direccion_local(ip,clave_red)})
    remotos = sorted(set(direcciones) - set(locales))
    elegidos = []
    for indice in range(min(presupuesto, len(locales) + len(remotos))):
        if locales and remotos:
            grupo = locales if sorteo(proceso + '_local', tick, origen, indice) < preferencia_local else remotos
        else:
            grupo = locales or remotos
        posicion = int(sorteo(proceso + '_destino', tick, origen, indice) * len(grupo))
        elegidos.append(grupo.pop(posicion))
    return elegidos


class PropagacionVulnerabilidad:
    def __init__(self, modelo, config):
        self.modelo = modelo
        self.config = deepcopy(config)
        self.conocidos, self.consultados = {}, {}
        self.candidatos = frozenset(str(ip) for red in config['redes_descubrimiento']
                                   for ip in IPv4Network(red).hosts())
        self._direcciones_fijas=None
        if modelo.optimizar_red:
            self._direcciones_fijas={}
            for n,p in modelo.equipos().items():
                self._direcciones_fijas.setdefault(p.ip,[]).append(n)
        for origen in modelo.equipos():
            self.reiniciar(origen)

    def reiniciar(self, origen):
        # Solo dispone de su configuracion IP y gateway. Ningun endpoint conocido.
        self.conocidos[origen] = set()
        self.consultados[origen] = set()

    def instantanea(self):
        return {n: dict(puerta_enlace=self.modelo.equipos()[n].gateway,
                        conocidos=sorted(self.conocidos[n]), consultados=sorted(self.consultados[n]))
                for n in sorted(self.conocidos)}

    def hay_acciones(self, origen):
        propia = self.modelo.equipos()[origen].ip
        return bool((self.config['presupuesto_intentos'] and (self.conocidos[origen] - {propia}))
                    or (self.config['presupuesto_descubrimiento'] and
                        (self.candidatos - self.consultados[origen] - self.conocidos[origen] - {propia})))

    def _contactar_direccion(self, origen, direccion):
        """Resolucion del evaluador; no se usa para elegir candidatos."""
        modelo = self.modelo
        candidatos = (list(self._direcciones_fijas.get(direccion,())) if self._direcciones_fijas is not None
                      else [n for n, p in modelo.equipos().items() if p.ip == direccion])
        if len(candidatos) > 1:
            local = [n for n in candidatos if modelo.equipos()[n].vlan == modelo.equipos()[origen].vlan]
            if len(local) == 1:
                candidatos = local
            else:
                alcanzables = [n for n in candidatos if modelo.consultar_red(origen, n).permitido]
                if len(alcanzables) == 1:
                    candidatos = alcanzables
        if len(candidatos) != 1:
            return None, dict(permitido=False, motivo='destino_inexistente' if not candidatos else 'direccion_ambigua',
                              regla=None, ida=(), vuelta=())
        destino = candidatos[0]
        resultado = modelo.consultar_contacto(origen, destino, self.config['servicio'], contexto='ataque')
        detalle = asdict(resultado)
        return destino, {k: detalle[k] for k in ('permitido', 'motivo', 'regla', 'ida', 'vuelta')}

    def decidir(self, tick, foto):
        """Decisiones sobre foto efectiva; memoria nueva se aplica al resolver."""
        modelo, config = self.modelo, self.config
        compromisos, nuevos, eventos = set(), {}, []
        for origen, estado in sorted(foto.items()):
            if not modelo._puede_emitir(estado) or not modelo.G.nodes[origen].get('activo', True):
                continue
            pc = modelo.equipos()[origen]
            conocidos = set(self.conocidos[origen])
            candidatos = self.candidatos - self.consultados[origen] - conocidos - {pc.ip}

            def elegir(ips, limite, proceso):
                return seleccionar_destinos(ips, pc.subred, limite, config['preferencia_local'],
                                             modelo.sorteo, proceso, tick, origen)

            consultas = elegir(candidatos, config['presupuesto_descubrimiento'], 'descubrimiento')
            intentos = elegir(conocidos - {pc.ip}, config['presupuesto_intentos'], 'seleccion')
            nuevos[origen] = dict(conocidos=set(), consultados=set(consultas))
            for direccion in consultas:
                destino, contacto = self._contactar_direccion(origen, direccion)
                if contacto['permitido']:
                    nuevos[origen]['conocidos'].add(direccion)
                eventos.append(dict(tick=tick, tipo='descubrimiento', origen=origen, destino=destino,
                    direccion=direccion, servicio=config['servicio'], contexto='ataque',
                    observado='servicio_accesible' if contacto['permitido'] else 'sin_respuesta_util', **contacto))
            for direccion in intentos:
                destino, contacto = self._contactar_direccion(origen, direccion)
                elegible, exito = False, False
                motivo = contacto['motivo']
                if contacto['permitido']:
                    objetivo = foto[destino]
                    if objetivo.infeccion not in {'LIMPIO', 'ELIMINADO'}:
                        motivo = 'ya_comprometido'
                    elif not objetivo.vulnerable:
                        motivo = 'no_vulnerable'
                    else:
                        elegible = True
                        exito = modelo.sorteo('contacto', tick, origen, direccion, config['mecanismo']) < modelo.prob_infeccion
                        motivo = 'exito' if exito else 'fallo_probabilistico'
                if exito:
                    compromisos.add(destino)
                eventos.append(dict(tick=tick, tipo='intento', origen=origen, destino=destino,
                    direccion=direccion, servicio=config['servicio'], mecanismo=config['mecanismo'],
                    contexto='ataque', contacto_permitido=contacto['permitido'],
                    motivo_contacto=contacto['motivo'], motivo=motivo, elegible=elegible,
                    exito=exito, regla=contacto['regla'], ida=contacto['ida'], vuelta=contacto['vuelta']))
                eventos[-1].update(actualizada=not foto[destino].vulnerable if contacto['permitido'] else None,
                                   probabilidad_exito=modelo.prob_infeccion if elegible else 0)
            eventos.append(dict(tick=tick, tipo='presupuesto_propagacion', origen=origen,
                descubrimientos=len(consultas), intentos=len(intentos),
                limite_descubrimiento=config['presupuesto_descubrimiento'], limite_intentos=config['presupuesto_intentos']))
        return compromisos, nuevos, eventos

    def aplicar_conocimientos(self, nuevos):
        for origen, memoria in nuevos.items():
            self.conocidos[origen].update(memoria['conocidos'])
            self.consultados[origen].update(memoria['consultados'])
