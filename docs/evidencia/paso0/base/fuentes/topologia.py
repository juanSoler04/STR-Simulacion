"""Diseño de la red física y configuración de sus dispositivos."""

import mesa
import networkx as nx

from modelo_agentes import ComputadoraAgent, Router, Switch


def crear_red_sencilla(modelo, num_computadoras=5, tiempo_t=3):
    """Router → switch → cinco PCs por defecto, en 192.168.1.0/24.

    Para cantidades mayores se añaden switches de ocho puertos en cadena,
    con hasta seis PCs por switch y los puertos 6 y 7 para infraestructura.
    """
    grafo = nx.Graph()
    router = Router("router1", grafo)
    router.configurar_puerto(0, "192.168.1.0", "255.255.255.0")
    switches = {}
    computadoras = {}
    for numero in range(1, num_computadoras + 1):
        nombre = f"computadora{numero}"
        pc = ComputadoraAgent(modelo, ip="0.0.0.0")
        pc.tiempo_t = tiempo_t
        computadoras[nombre] = pc
        grafo.add_node(nombre, tipo="computadora", activo=True, dispositivo=pc)

    for indice in range((num_computadoras + 5) // 6):
        nombre = f"switch{indice + 1}"
        switch = Switch(nombre, grafo, max_puertos=8)
        switches[nombre] = switch
        if indice == 0:
            router.conectar(nombre, puerto=0, puerto_destino=6)
        else:
            switches[f"switch{indice}"].conectar(nombre, puerto=7, puerto_destino=6)
        for puerto in range(6):
            numero = indice * 6 + puerto + 1
            if numero <= num_computadoras:
                switch.conectar(f"computadora{numero}", puerto=puerto)

    grid = mesa.space.NetworkGrid(grafo)
    for nombre, pc in computadoras.items():
        grid.place_agent(pc, nombre)
    return grafo, grid, switches, {"router1": router}
