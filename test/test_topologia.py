"""Pruebas de conectividad física sin interfaz gráfica."""

import unittest
import networkx as nx

from source.mvp_ransomworm import RedSimpleMVP
from source.modelo_agentes import Switch


class TopologiaTests(unittest.TestCase):
    def test_computadora_tiene_una_sola_conexion(self):
        switch = Switch("sw2", self.modelo.G)
        with self.assertRaises(ValueError):
            switch.conectar("computadora1", puerto=2)
        self.assertEqual(switch.puertos_disponibles, 8)
        self.modelo.switches["switch1"].desconectar("computadora1")
        switch.conectar("computadora1", puerto=2)
        self.assertEqual(self.modelo.G.degree("computadora1"), 1)

    def test_configuracion_ipv4(self):
        pc = self.modelo.G.nodes["computadora1"]["dispositivo"]
        self.assertEqual(pc.ip, "192.168.1.2")
        self.assertEqual(pc.mascara, "255.255.255.0")
        pc.configurar_interfaz("10.0.0.10", "255.255.0.0")
        self.assertEqual(pc.subred, "10.0.0.0/16")
        for ip, mascara in (("999.1.1.1", "24"), ("10.0.0.1", "255.0.255.0")):
            with self.assertRaises(ValueError):
                pc.configurar_interfaz(ip, mascara)
        self.assertEqual(pc.ip, "10.0.0.10")
        self.assertEqual(pc.mascara, "255.255.0.0")

    def test_estado_puertos_para_gui(self):
        grafo = nx.Graph()
        switch = Switch("sw", grafo)
        grafo.add_node("pc", tipo="computadora", activo=True)
        switch.conectar("pc", puerto=3)
        filas = switch.estado_puertos()
        self.assertEqual(len(filas), 8)
        self.assertEqual(filas[0], {"puerto": 0, "dispositivo": None,
                                   "tipo": None, "estado": "libre"})
        self.assertEqual(filas[3], {"puerto": 3, "dispositivo": "pc",
                                   "tipo": "computadora", "estado": "activo",
                                   "vlan": {"modo": "acceso", "vlan": 1}})
        filas[3]["dispositivo"] = "otro"
        self.assertEqual(switch.estado_puertos()[3]["dispositivo"], "pc")
        for atributos in (grafo.nodes["sw"], grafo.nodes["pc"], grafo.edges["sw", "pc"]):
            atributos["activo"] = False
            self.assertEqual(switch.estado_puertos()[3]["estado"], "inactivo")
            atributos["activo"] = True
        switch.desconectar_puerto(3)
        self.assertEqual(switch.estado_puertos()[3]["estado"], "libre")

    def setUp(self):
        self.modelo = RedSimpleMVP()

    def test_red_sencilla_con_router(self):
        router = self.modelo.routers["router1"]
        switch = self.modelo.switches["switch1"]
        self.assertEqual(router.puertos[0], "switch1")
        self.assertEqual(switch.puertos[6], "router1")
        self.assertEqual(switch.puertos[:5], [f"computadora{i}" for i in range(1, 6)])
        self.assertEqual(switch.puertos_disponibles, 2)
        pcs = list(self.modelo.agents)
        self.assertEqual({pc.ip for pc in pcs}, {f"192.168.1.{i}" for i in range(2, 7)})
        self.assertTrue(all(pc.gateway == "192.168.1.1" for pc in pcs))

    def test_red_grande_respeta_ocho_puertos(self):
        modelo = RedSimpleMVP(num_nodos=100)
        self.assertTrue(all(modelo.G.degree(nombre) <= 8 for nombre in modelo.switches))
        self.assertEqual(len({pc.ip for pc in modelo.agents}), 100)
        self.assertEqual(len(modelo.computadoras_alcanzables("computadora1")), 99)

    def test_computadoras_conectadas_por_switch(self):
        self.assertFalse(self.modelo.G.has_edge("computadora1", "computadora2"))
        self.assertEqual(len(self.modelo.computadoras_alcanzables("computadora1")), 4)

    def test_switch_apagado_aisla_equipos(self):
        self.modelo.G.nodes["switch1"]["activo"] = False
        self.assertEqual(self.modelo.computadoras_alcanzables("computadora1"), [])

    def test_enlace_cortado_aisla_equipo(self):
        self.modelo.G.edges["computadora1", "switch1"]["activo"] = False
        self.assertEqual(self.modelo.computadoras_alcanzables("computadora1"), [])

    def test_computadora_no_actua_como_switch(self):
        self.modelo.switches["switch1"].desconectar("computadora3")
        self.modelo.G.add_edge("computadora2", "computadora3")
        destinos = self.modelo.computadoras_alcanzables("computadora1")
        self.assertNotIn("computadora3", [agente.pos for agente in destinos])

    def test_capacidad_y_liberacion_de_puertos(self):
        grafo = nx.Graph()
        switch = Switch("sw", grafo)
        grafo.add_nodes_from(range(9))
        for equipo in range(8):
            switch.conectar(equipo)
        with self.assertRaises(ValueError):
            switch.conectar(8)
        self.assertEqual(switch.puertos_disponibles, 0)
        switch.desconectar(0)
        switch.conectar(8)
        self.assertTrue(grafo.has_edge("sw", 8))

    def test_valida_capacidad_del_switch_destino(self):
        grafo = nx.Graph()
        primero = Switch("sw1", grafo, max_puertos=1)
        segundo = Switch("sw2", grafo, max_puertos=1)
        grafo.add_node("pc")
        segundo.conectar("pc")
        with self.assertRaises(ValueError):
            primero.conectar("sw2")
        self.assertEqual(primero.puertos_disponibles, 1)

    def test_habilitar_conserva_conexiones(self):
        switch = self.modelo.switches["switch1"]
        switch.deshabilitar()
        self.assertFalse(switch.activo)
        self.assertEqual(self.modelo.computadoras_alcanzables("computadora1"), [])
        switch.habilitar()
        self.assertEqual(len(self.modelo.computadoras_alcanzables("computadora1")), 4)

    def test_puerto_liberado_no_desplaza_conexiones(self):
        grafo = nx.Graph()
        switch = Switch("sw", grafo)
        grafo.add_nodes_from(["pc1", "pc2", "pc3"])
        switch.conectar("pc1", puerto=3)
        switch.conectar("pc2", puerto=7)
        switch.desconectar_puerto(3)
        self.assertEqual(switch.puertos, [None] * 7 + ["pc2"])
        switch.conectar("pc3", puerto=3)
        self.assertEqual(switch.puertos[3], "pc3")
        self.assertEqual(switch.puertos[7], "pc2")

    def test_enlace_switches_reserva_y_libera_ambos_puertos(self):
        grafo = nx.Graph()
        primero = Switch("sw1", grafo)
        segundo = Switch("sw2", grafo)
        primero.conectar("sw2", puerto=2, puerto_destino=6)
        self.assertEqual(primero.puertos[2], "sw2")
        self.assertEqual(segundo.puertos[6], "sw1")
        segundo.desconectar_puerto(6)
        self.assertIsNone(primero.puertos[2])
        self.assertIsNone(segundo.puertos[6])
        self.assertFalse(grafo.has_edge("sw1", "sw2"))

    def test_puerto_ocupado_o_invalido_no_modifica_red(self):
        grafo = nx.Graph()
        switch = Switch("sw", grafo)
        grafo.add_nodes_from(["pc1", "pc2"])
        switch.conectar("pc1", puerto=3)
        for puerto in (3, -1, 8, True, "0"):
            with self.assertRaises(ValueError):
                switch.conectar("pc2", puerto=puerto)
        self.assertEqual(switch.puertos_disponibles, 7)
        self.assertFalse(grafo.has_edge("sw", "pc2"))

    def test_asignacion_automatica_reutiliza_hueco(self):
        grafo = nx.Graph()
        switch = Switch("sw", grafo)
        grafo.add_nodes_from(["pc1", "pc2", "pc3"])
        switch.conectar("pc1")
        switch.conectar("pc2")
        switch.desconectar_puerto(0)
        self.assertEqual(switch.conectar("pc3"), 0)
        self.assertEqual(switch.puertos[:2], ["pc3", "pc2"])
