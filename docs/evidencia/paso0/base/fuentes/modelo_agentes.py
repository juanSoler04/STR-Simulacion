"""Dispositivos de la simulación: computadoras e infraestructura de red."""

import mesa
from ipaddress import IPv4Interface, IPv4Network, IPv4Address

class ComputadoraAgent(mesa.Agent):
    def __init__(self, model, ip, mascara="255.255.255.0"):
        interfaz = IPv4Interface(f"{ip}/{mascara}")
        super().__init__(model)
        self._interfaz = interfaz
        self.gateway = None
        self.state = "SANO"
        self.infection_timer = 0
        self.tiempo_t = 3  # Ciclos T antes de pasar a Bloqueado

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

    def step(self):
        # 1. Sano -> Vulnerable
        if self.state == "SANO":
            if self.random.random() < self.model.prob_vulnerabilidad:
                self.state = "VULNERABLE"

        # 2. Vulnerable -> Infectado
        elif self.state == "VULNERABLE":
            # Obtenemos las PCs vecinas conectadas al mismo switch
            vecinos = self.model.computadoras_alcanzables(self.pos)
            vecinos_infectados = [v for v in vecinos if v.state == "INFECTADO"]

            # Si al menos un vecino está infectado, evalúa si el ataque tiene éxito
            if vecinos_infectados and self.random.random() < self.model.prob_infeccion:
                self.state = "INFECTADO"
                self.infection_timer = 0

        # 3. Infectado -> Cuarentena o Bloqueado
        elif self.state == "INFECTADO":
            self.infection_timer += 1
            if self.random.random() < self.model.prob_defensa_it:
                self.state = "CUARENTENA"
            elif self.infection_timer >= self.tiempo_t:
                self.state = "BLOQUEADO"

        # 4. Cuarentena -> Sano
        elif self.state == "CUARENTENA":
            self.state = "SANO"
            self.infection_timer = 0

        # 5. Bloqueado (Estado final)
        elif self.state == "BLOQUEADO":
            pass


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
                          "estado": "activo" if activo else "inactivo"})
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
    Las direcciones se recalculan al conectar dispositivos o configurar puertos.
    """

    def __init__(self, nombre, grafo, max_puertos=8):
        if not isinstance(max_puertos, int) or isinstance(max_puertos, bool) or not 1 <= max_puertos <= 8:
            raise ValueError("Un router admite entre 1 y 8 puertos.")
        super().__init__(nombre, grafo, max_puertos)
        self._redes = [None] * max_puertos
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
        if not self.activo:
            return []
        plan = []
        for puerto, interfaz in enumerate(self._redes):
            destino = self._puertos[puerto]
            if interfaz is None or destino is None:
                continue
            if not self.grafo.edges[self.nombre, destino].get("activo", True):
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
                if not nodo.get("activo", True):
                    continue
                if nodo.get("tipo") == "computadora":
                    pc = nodo.get("dispositivo")
                    if not isinstance(pc, ComputadoraAgent):
                        raise ValueError(f"La computadora {actual} no tiene un agente asociado.")
                    equipos.append((actual, pc))
                elif nodo.get("tipo") == "switch":
                    pendientes.extend(vecino for vecino in self.grafo.neighbors(actual)
                                      if self.grafo.edges[actual, vecino].get("activo", True))
            hosts = (ip for ip in interfaz.network.hosts() if ip != interfaz.ip)
            for nombre, pc in sorted(equipos, key=lambda equipo: str(equipo[0])):
                ip = next(hosts, None)
                if ip is None:
                    raise ValueError(f"No quedan IP disponibles en {interfaz.network}.")
                plan.append((nombre, pc, str(ip), str(interfaz.netmask), str(interfaz.ip)))
        return plan

    def asignar_ips(self):
        """Refresca la asignación después de modificar estados de enlaces."""
        return _actualizar_direcciones(self.grafo)


def _actualizar_direcciones(grafo):
    """Valida todos los segmentos antes de aplicar cualquier dirección."""
    plan = []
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
    for _, pc, ip, mascara, gateway in plan:
        pc.configurar_interfaz(ip, mascara)
        pc.gateway = gateway
    return {nombre: ip for nombre, _, ip, _, _ in plan}
