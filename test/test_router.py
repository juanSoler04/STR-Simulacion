import unittest

import mesa
import networkx as nx

from source.modelo_agentes import ComputadoraAgent, Router, Switch


class RouterTests(unittest.TestCase):
    def setUp(self):
        self.grafo = nx.Graph()
        self.modelo = mesa.Model()
        self.router = Router("r1", self.grafo)

    def computadora(self, nombre):
        pc = ComputadoraAgent(self.modelo, "0.0.0.0")
        self.grafo.add_node(nombre, tipo="computadora", activo=True, dispositivo=pc)
        return pc

    def test_directa_y_tabla_para_gui(self):
        pc = self.computadora("pc1")
        self.router.configurar_puerto(0, "192.168.10.0", "255.255.255.0")
        self.router.conectar("pc1", puerto=0)
        self.assertEqual((pc.ip, pc.mascara, pc.gateway),
                         ("192.168.10.2", "255.255.255.0", "192.168.10.1"))
        fila = self.router.estado_puertos()[0]
        self.assertEqual(fila["ip_red"], "192.168.10.0")
        self.assertEqual(fila["ip_router"], pc.gateway)
        self.assertEqual(len(self.router.estado_puertos()), 8)

    def test_switches_en_cadena_y_conexiones_posteriores(self):
        sw1 = Switch("sw1", self.grafo)
        sw2 = Switch("sw2", self.grafo)
        pc1 = self.computadora("pc1")
        pc2 = self.computadora("pc2")
        self.router.configurar_puerto(2, "10.0.0.0", "24", ip_router="10.0.0.2")
        self.router.conectar("sw1", puerto=2, puerto_destino=7)
        sw1.conectar("sw2")
        sw1.conectar("pc1")
        sw2.conectar("pc2")
        self.assertEqual({pc1.ip, pc2.ip}, {"10.0.0.1", "10.0.0.3"})
        self.assertEqual(pc2.gateway, "10.0.0.2")
        antes = self.router.asignar_ips()
        self.assertEqual(self.router.asignar_ips(), antes)

    def test_dos_subredes_independientes(self):
        pc1 = self.computadora("pc1")
        pc2 = self.computadora("pc2")
        self.router.conectar("pc1", puerto=0)
        self.router.conectar("pc2", puerto=1)
        self.router.configurar_puerto(0, "10.0.1.0", "24")
        self.router.configurar_puerto(1, "10.0.2.0", "24")
        self.assertEqual(pc1.ip, "10.0.1.2")
        self.assertEqual(pc2.ip, "10.0.2.2")

    def test_subred_llena_revierte_conexion(self):
        sw = Switch("sw", self.grafo)
        pc1 = self.computadora("pc1")
        pc2 = self.computadora("pc2")
        self.router.configurar_puerto(0, "10.0.0.0", "30")
        self.router.conectar("sw", puerto=0)
        sw.conectar("pc1", puerto=1)
        with self.assertRaises(ValueError):
            sw.conectar("pc2", puerto=2)
        self.assertIsNone(sw.puertos[2])
        self.assertFalse(self.grafo.has_edge("sw", "pc2"))
        self.assertEqual(pc1.ip, "10.0.0.2")
        self.assertEqual(pc2.ip, "0.0.0.0")

    def test_validacion_de_redes_y_capacidad(self):
        for cantidad in (0, 9, True):
            with self.assertRaises(ValueError):
                Router("otro", self.grafo, cantidad)
        self.router.configurar_puerto(0, "10.0.0.0", "24")
        for argumentos in ((1, "10.0.0.0", "25"),
                           (1, "10.0.1.1", "24"),
                           (1, "10.0.1.0", "31"),
                           (1, "10.0.1.0", "24", "10.0.2.1")):
            with self.assertRaises(ValueError):
                self.router.configurar_puerto(*argumentos)
        self.assertIsNone(self.router.estado_puertos()[1]["ip_red"])

    def test_rechaza_dos_puertos_en_mismo_segmento(self):
        sw = Switch("sw", self.grafo)
        self.computadora("pc")
        sw.conectar("pc")
        self.router.configurar_puerto(0, "10.0.0.0", "24")
        self.router.conectar("sw", puerto=0)
        otro = Router("r2", self.grafo)
        otro.configurar_puerto(0, "10.1.0.0", "24")
        with self.assertRaises(ValueError):
            sw.conectar("r2", puerto_destino=0)
        self.assertEqual(otro.puertos_disponibles, 8)

    def test_asignacion_independiente_de_switch_apagado(self):
        sw = Switch("sw", self.grafo)
        pc = self.computadora("pc")
        sw.conectar("pc")
        sw.deshabilitar()
        self.router.configurar_puerto(0, "10.0.0.0", "24")
        self.router.conectar("sw", puerto=0)
        self.assertEqual(pc.ip, "10.0.0.2")
        sw.habilitar()
        self.assertEqual(pc.ip, "10.0.0.2")

    def test_reconfigurar_gateway_no_puede_ocupar_una_reserva(self):
        pc = self.computadora('pc1')
        self.router.configurar_puerto(0, '10.0.0.0', '24')
        self.router.conectar('pc1', puerto=0)
        with self.assertRaises(ValueError):
            self.router.configurar_puerto(0, '10.0.0.0', '24', ip_router='10.0.0.2')
        self.assertEqual(pc.ip, '10.0.0.2')
        self.assertEqual(self.router.estado_puertos()[0]['ip_router'], '10.0.0.1')
