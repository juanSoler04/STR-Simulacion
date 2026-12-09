"""Dispositivos de la simulación: computadoras e infraestructura de red."""

import mesa
from copy import deepcopy
from ipaddress import IPv4Interface, IPv4Network, IPv4Address

class ComputadoraAgent(mesa.Agent):
    def __init__(self, model, ip, mascara="255.255.255.0"):
        interfaz = IPv4Interface(f"{ip}/{mascara}")
        super().__init__(model)
        self._interfaz = interfaz
        self.gateway = None
        self.vlan = 1
        self.departamento = "demo"
        self.rol = 'estacion'
        self.servicios = {'smb'}
        self.firewall = {'predeterminada': 'permitir', 'reglas': []}
        self.infeccion = "LIMPIO"
        self.version_so = 2
        self.actualizacion_automatica = False
        self.aislado = False
        self.disponible = True
        self.cifrado = False
        self.comprometido_en = None
        self.eliminado_en = None
        self.tiempo_t = 3

    @property
    def vulnerabilidades(self):
        """Compatibilidad: la vulnerabilidad reside en el catalogo compartido."""
        return self.model.versiones_so[self.version_so]

    @property
    def actualizada(self):
        """Actualizada respecto de la falla que explota este worm."""
        return not self.vulnerabilidades.get('worm',False)

    @property
    def infection_timer(self):
        if self.comprometido_en is None:
            return 0
        fin = self.eliminado_en if self.eliminado_en is not None else self.model.tick
        return fin - self.comprometido_en

    @property
    def tiene_infeccion(self):
        return self.infeccion in ("LATENTE", "PROPAGANDO")

    @property
    def state(self):
        """Proyeccion visual exclusiva; no es el estado usado por las reglas."""
        if self.cifrado:
            return "BLOQUEADO"
        if self.aislado:
            return "CUARENTENA"
        if self.infeccion == "LATENTE":
            return "LATENTE"
        if self.infeccion == "PROPAGANDO":
            return "INFECTADO"
        if self.infeccion == "ELIMINADO":
            return "ELIMINADO"
        return "VULNERABLE" if self.vulnerabilidades.get("worm", False) else "SANO"

    @property
    def ip(self):
        return str(self._interfaz.ip)

    @property
    def mascara(self):
        return str(self._interfaz.netmask)

    @property
    def subred(self):
        return str(self._interfaz.network)

    def configurar_interfaz(self, ip, mascara):
        """Valida IPv4 y máscara antes de modificar la interfaz."""
        self._interfaz = IPv4Interface(f"{ip}/{mascara}")



class Switch:
    """Switch con puertos limitados; el grafo conserva conexiones y estado.

    Usar conectar() para que se valide la capacidad de ambos extremos.
    Deshabilitar un enlace no libera su puerto; desconectarlo sí.
    """

    def __init__(self, nombre, grafo, max_puertos=8):
        if not isinstance(max_puertos, int) or isinstance(max_puertos, bool) or max_puertos < 1:
            raise ValueError("La cantidad de puertos debe ser un entero positivo.")
        if nombre in grafo:
            raise ValueError(f"Ya existe el dispositivo {nombre}.")
        self.nombre = nombre
        self.grafo = grafo
        self.max_puertos = max_puertos
        self._puertos = [None] * max_puertos
        self.vlan_puertos = {p: {"modo": "acceso", "vlan": 1} for p in range(max_puertos)}
        grafo.add_node(nombre, tipo="switch", activo=True,
                       max_puertos=max_puertos, dispositivo=self)

    @property
    def activo(self):
        return self.grafo.nodes[self.nombre]["activo"]

    @property
    def puertos_disponibles(self):
        return self._puertos.count(None)

    @property
    def puertos(self):
        """Destino de cada puerto; None indica libre. Devuelve una copia."""
        return list(self._puertos)

    def estado_puertos(self):
        """Devuelve filas para la GUI, incluyendo puertos libres.

        Cada fila contiene puerto, dispositivo, tipo y estado. Una conexión
        está inactiva si el switch, el enlace o el destino está deshabilitado.
        Consultar este método nuevamente para refrescar la vista.
        """
        filas = []
        for puerto, destino in enumerate(self._puertos):
            if destino is None:
                filas.append({"puerto": puerto, "dispositivo": None,
                              "tipo": None, "estado": "libre"})
                continue
            nodo = self.grafo.nodes[destino]
            enlace = self.grafo.edges[self.nombre, destino]
            activo = (self.activo and enlace.get("activo", True)
                      and nodo.get("activo", True))
            filas.append({"puerto": puerto, "dispositivo": destino,
                          "tipo": nodo.get("tipo"),
                          "estado": "activo" if activo else "inactivo",
                          "vlan": deepcopy(self.vlan_puertos.get(puerto, {}))})
        return filas

    def _seleccionar_puerto(self, puerto):
        if puerto is None:
            if not self.puertos_disponibles:
                raise ValueError(f"{self.nombre} no tiene puertos disponibles.")
            return self._puertos.index(None)
        if (not isinstance(puerto, int) or isinstance(puerto, bool)
                or not 0 <= puerto < self.max_puertos):
            raise ValueError(f"El puerto debe estar entre 0 y {self.max_puertos - 1}.")
        if self._puertos[puerto] is not None:
            raise ValueError(f"El puerto {puerto} de {self.nombre} está ocupado.")
        return puerto

    def configurar_vlan(self, puerto, modo="acceso", vlan=None, vlans=None):
        if type(puerto) is not int or not 0 <= puerto < self.max_puertos:
            raise ValueError("Puerto VLAN invalido.")
        valores = [vlan] if modo == "acceso" else vlans
        if (modo not in {"acceso", "troncal"} or not isinstance(valores, list)
                or not valores or any(type(v) is not int or not 1 <= v <= 4094 for v in valores)
                or len(set(valores)) != len(valores)):
            raise ValueError("Configuracion VLAN invalida.")
        self.vlan_puertos[puerto] = ({"modo": modo, "vlan": vlan} if modo == "acceso"
                                     else {"modo": modo, "vlans": list(valores)})

    def habilitar(self):
        anterior = self.activo
        self.grafo.nodes[self.nombre]["activo"] = True
        try:
            _actualizar_direcciones(self.grafo)
        except ValueError:
            self.grafo.nodes[self.nombre]["activo"] = anterior
            raise

    def deshabilitar(self):
        self.grafo.nodes[self.nombre]["activo"] = False

    def conectar(self, destino, puerto=None, puerto_destino=None):
        """Conecta puertos explícitos o el primer puerto libre de cada switch."""
        if destino not in self.grafo:
            raise ValueError(f"No existe el dispositivo {destino}.")
        if destino == self.nombre:
            raise ValueError("Un dispositivo no puede conectarse a sí mismo.")
        if self.grafo.has_edge(self.nombre, destino):
            existentes = self.grafo.edges[self.nombre, destino]["puertos"]
            if ((puerto is not None and existentes[self.nombre] != puerto)
                    or (puerto_destino is not None and existentes.get(destino) != puerto_destino)):
                raise ValueError("Los dispositivos ya están conectados en otros puertos.")
            return existentes[self.nombre]
        otro = self.grafo.nodes[destino].get("dispositivo")
        if (self.grafo.nodes[destino].get("tipo") == "computadora"
                and self.grafo.degree(destino) >= 1):
            raise ValueError(f"{destino} ya tiene su única interfaz conectada.")
        local = self._seleccionar_puerto(puerto)
        puertos = {self.nombre: local}
        if isinstance(otro, Switch):
            remoto = otro._seleccionar_puerto(puerto_destino)
            puertos[destino] = remoto
        elif puerto_destino is not None:
            raise ValueError("Solo se puede elegir puerto de destino en otro switch.")
        self.grafo.add_edge(self.nombre, destino, activo=True, puertos=puertos)
        self._puertos[local] = destino
        if isinstance(otro, Switch):
            otro._puertos[remoto] = self.nombre
        try:
            _actualizar_direcciones(self.grafo)
        except ValueError:
            self.grafo.remove_edge(self.nombre, destino)
            self._puertos[local] = None
            if isinstance(otro, Switch):
                otro._puertos[remoto] = None
            raise
        return local

    def desconectar(self, destino):
        puertos = self.grafo.edges[self.nombre, destino]["puertos"]
        otro = self.grafo.nodes[destino].get("dispositivo")
        self.grafo.remove_edge(self.nombre, destino)
        self._puertos[puertos[self.nombre]] = None
        if isinstance(otro, Switch):
            otro._puertos[puertos[destino]] = None
        _actualizar_direcciones(self.grafo)

    def desconectar_puerto(self, puerto):
        if (not isinstance(puerto, int) or isinstance(puerto, bool)
                or not 0 <= puerto < self.max_puertos):
            raise ValueError(f"El puerto debe estar entre 0 y {self.max_puertos - 1}.")
        destino = self._puertos[puerto]
        if destino is not None:
            self.desconectar(destino)


class Router(Switch):
    """Router con hasta ocho interfaces y asignación IPv4 simplificada.

    Cada puerto pertenece a una subred distinta. No implementa DHCP real.
    Las asignaciones automaticas se reservan sin depender de disponibilidad.
    """

    def __init__(self, nombre, grafo, max_puertos=8):
        if not isinstance(max_puertos, int) or isinstance(max_puertos, bool) or not 1 <= max_puertos <= 8:
            raise ValueError("Un router admite entre 1 y 8 puertos.")
        super().__init__(nombre, grafo, max_puertos)
        self._redes = [None] * max_puertos
        self.reservas = {}
        self.rutas = []
        self.permisos = set()
        self.enrutamiento = True
        grafo.nodes[nombre]["tipo"] = "router"

    def configurar_puerto(self, puerto, ip_red, mascara, ip_router=None):
        if not isinstance(puerto, int) or isinstance(puerto, bool) or not 0 <= puerto < self.max_puertos:
            raise ValueError("Número de puerto inválido.")
        red = IPv4Network(f"{ip_red}/{mascara}", strict=True)
        if red.prefixlen > 30:
            raise ValueError("La subred debe tener direcciones de red, router y hosts (hasta /30).")
        direccion = IPv4Address(ip_router) if ip_router is not None else red.network_address + 1
        if direccion not in red or direccion in (red.network_address, red.broadcast_address):
            raise ValueError("La IP del router debe ser un host válido de la subred.")
        for indice, configuracion in enumerate(self._redes):
            if indice != puerto and configuracion and red.overlaps(configuracion.network):
                raise ValueError("Las subredes de los puertos no pueden superponerse.")
        anterior = self._redes[puerto]
        self._redes[puerto] = IPv4Interface(f"{direccion}/{red.prefixlen}")
        try:
            _actualizar_direcciones(self.grafo)
        except ValueError:
            self._redes[puerto] = anterior
            raise

    def estado_puertos(self):
        filas = super().estado_puertos()
        for fila, interfaz in zip(filas, self._redes):
            fila.update(ip_red=str(interfaz.network.network_address) if interfaz else None,
                        mascara=str(interfaz.netmask) if interfaz else None,
                        ip_router=str(interfaz.ip) if interfaz else None)
        return filas

    def _plan_direcciones(self):
        if self.grafo.graph.get("direccionamiento") == "estatico":
            return []
        plan = []
        for puerto, interfaz in enumerate(self._redes):
            destino = self._puertos[puerto]
            if interfaz is None or destino is None:
                continue
            pendientes = [destino]
            visitados = {self.nombre}
            equipos = []
            while pendientes:
                actual = pendientes.pop()
                if actual in visitados:
                    continue
                visitados.add(actual)
                nodo = self.grafo.nodes[actual]
                if nodo.get("tipo") == "computadora":
                    pc = nodo.get("dispositivo")
                    if not isinstance(pc, ComputadoraAgent):
                        raise ValueError(f"La computadora {actual} no tiene un agente asociado.")
                    equipos.append((actual, pc))
                elif nodo.get("tipo") == "switch":
                    pendientes.extend(self.grafo.neighbors(actual))
            reservadas = {ip for (red, _), ip in self.reservas.items()
                          if red == str(interfaz.network)}
            if str(interfaz.ip) in reservadas:
                raise ValueError("La IP del router coincide con una reserva de endpoint.")
            ocupadas = reservadas | {str(interfaz.ip)}
            for nombre, pc in sorted(equipos, key=lambda equipo: str(equipo[0])):
                ip = self.reservas.get((str(interfaz.network), nombre))
                if ip is None:
                    ip = next((str(h) for h in interfaz.network.hosts() if str(h) not in ocupadas), None)
                if ip is None:
                    raise ValueError(f"No quedan IP disponibles en {interfaz.network}.")
                ocupadas.add(ip)
                plan.append((nombre, pc, ip, str(interfaz.netmask), str(interfaz.ip)))
        return plan

    def asignar_ips(self):
        """Asigna pendientes sin renumerar reservas ni consultar disponibilidad."""
        return _actualizar_direcciones(self.grafo)


def _actualizar_direcciones(grafo):
    """Valida todos los segmentos antes de aplicar cualquier dirección."""
    if grafo.graph.get("direccionamiento") == "estatico":
        return {n: d["dispositivo"].ip for n, d in grafo.nodes(data=True)
                if isinstance(d.get("dispositivo"), ComputadoraAgent)}
    plan = []
    reservas_nuevas = []
    asignados = set()
    for _, nodo in grafo.nodes(data=True):
        dispositivo = nodo.get("dispositivo")
        if isinstance(dispositivo, Router):
            for entrada in dispositivo._plan_direcciones():
                nombre = entrada[0]
                if nombre in asignados:
                    raise ValueError(f"{nombre} recibe asignaciones desde más de un puerto de router.")
                asignados.add(nombre)
                plan.append(entrada)
                reservas_nuevas.append((dispositivo, entrada))
    for _, pc, ip, mascara, gateway in plan:
        pc.configurar_interfaz(ip, mascara)
        pc.gateway = gateway
    for router, (nombre, pc, ip, mascara, gateway) in reservas_nuevas:
        router.reservas[(pc.subred, nombre)] = ip
    return {nombre: ip for nombre, _, ip, _, _ in plan}
