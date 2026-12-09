"""Escenarios, dominios VLAN, rutas de ida/retorno y direccionamiento estable."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from unittest.mock import patch
import mesa
import networkx as nx
from source.escenarios_red import leer_escenario
from source.modelo_agentes import ComputadoraAgent, Router, Switch
from source.mvp_ransomworm import RedSimpleMVP
from test.ayudas import contactos_conocidos

RAIZ = Path(__file__).resolve().parents[1]
MINIMOS = RAIZ / 'escenarios/minimos'


def config(nombre):
    return leer_escenario(MINIMOS / (nombre + '.json'))


class EscenariosTests(unittest.TestCase):
    def modelo(self, nombre, **kwargs):
        return RedSimpleMVP(escenario=MINIMOS / (nombre + '.json'), **kwargs)

    def test_minimos_y_empresa_se_validan_antes_de_correr(self):
        for archivo in [*MINIMOS.glob('*.json'), RAIZ / 'escenarios/empresa_base.json']:
            with self.subTest(archivo=archivo):
                m = RedSimpleMVP(escenario=archivo)
                self.assertEqual(len(m.agents), len(m.G.graph['escenario']['equipos']))
                self.assertEqual(m.tick, 0)
                m.step()
        empresa = RedSimpleMVP(escenario=RAIZ / 'escenarios/empresa_base.json')
        self.assertEqual((empresa.num_nodos, len(empresa.switches), len(empresa.routers)), (28, 5, 1))
        self.assertTrue(empresa.consultar_red('ad01', 'op01').permitido)
        self.assertTrue(empresa.consultar_red('admin01', 'archivos01').permitido)

    def test_dos_pcs_directas_y_por_switch(self):
        for nombre, ruta in [('dos_pcs', ('pc-a', 'pc-b')),
                             ('dos_pcs_switch', ('pc-a', 'sw1', 'pc-b'))]:
            m = self.modelo(nombre, prob_infeccion=1, prob_defensa_it=0,
                            propagacion=contactos_conocidos(MINIMOS / (nombre + '.json')))
            resultado = m.consultar_red('pc-a', 'pc-b')
            self.assertTrue(resultado.permitido)
            self.assertEqual(resultado.ida, ruta)
            self.assertEqual(resultado.vuelta, tuple(reversed(ruta)))
            m.step()
            self.assertEqual(m.equipos()['pc-b'].infeccion, 'LIMPIO')
            m.step()
            self.assertEqual(m.equipos()['pc-b'].infeccion, 'LATENTE')

    def test_camino_fisico_no_autoriza_cruzar_vlan(self):
        m = self.modelo('dos_vlan_sin_router', prob_infeccion=1)
        self.assertTrue(nx.has_path(m.G, 'pc-a', 'pc-b'))
        self.assertFalse(m.consultar_red('pc-a', 'pc-b').permitido)
        m.step()
        self.assertEqual(m.equipos()['pc-b'].infeccion, 'LIMPIO')

    def test_vlan_distinta_aisla_aun_con_mismas_ips_y_prefijos(self):
        x = config('dos_vlan_sin_router')
        x['vlans'][1]['subred'] = '10.0.10.0/24'
        x['equipos'][1]['interfaces'][0]['ip'] = '10.0.10.10/24'
        m = RedSimpleMVP(escenario=x)
        self.assertEqual(m.consultar_red('pc-a', 'pc-b').motivo, 'vlan_distinta')

    def test_router_requiere_rutas_permisos_y_retorno(self):
        m = self.modelo('dos_segmentos_router')
        self.assertTrue(m.consultar_red('pc-a', 'pc-b').permitido)
        for nombre, motivo in [('sin_ruta', 'sin_ruta'), ('sin_retorno', 'retorno_sin_ruta')]:
            resultado = self.modelo(nombre).consultar_red('pc-a', 'pc-b')
            self.assertFalse(resultado.permitido)
            self.assertEqual(resultado.motivo, motivo)
        x = config('dos_segmentos_router')
        x['routers'][0]['permisos'] = []
        self.assertEqual(RedSimpleMVP(escenario=x).consultar_red('pc-a', 'pc-b').motivo,
                         'transito_denegado')
        x['routers'][0]['enrutamiento'] = False
        self.assertFalse(RedSimpleMVP(escenario=x).consultar_red('pc-a', 'pc-b').permitido)

    def test_vlan_compartiendo_switch_cruza_solo_por_router(self):
        m = self.modelo('dos_vlan_router_mismo_switch')
        resultado = m.consultar_red('pc-a', 'pc-b')
        self.assertTrue(resultado.permitido)
        self.assertIn('r1', resultado.ida)
        self.assertNotEqual(resultado.ida, ('pc-a', 'sw1', 'pc-b'))
        m.routers['r1'].deshabilitar()
        self.assertFalse(m.consultar_red('pc-a', 'pc-b').permitido)

    def test_troncal_solo_transporta_vlans_configuradas(self):
        m = self.modelo('troncal_vlan')
        self.assertTrue(m.consultar_red('pc-a', 'pc-c').permitido)
        self.assertTrue(m.consultar_red('pc-b', 'pc-d').permitido)
        m.switches['sw1'].configurar_vlan(7, 'troncal', vlans=[20])
        self.assertFalse(m.consultar_red('pc-a', 'pc-c').permitido)
        self.assertTrue(m.consultar_red('pc-b', 'pc-d').permitido)
        self.assertFalse(m.consultar_red('pc-a', 'pc-b').permitido)

    def test_siguientes_saltos_multirouter_y_bucle(self):
        m = self.modelo('dos_routers')
        resultado = m.consultar_red('pc-a', 'pc-b')
        self.assertTrue(resultado.permitido)
        self.assertEqual(resultado.ida, ('pc-a', 'r1', 'r2', 'pc-b'))
        self.assertEqual(resultado.vuelta, ('pc-b', 'r2', 'r1', 'pc-a'))
        x = config('dos_routers')
        x['routers'][1]['rutas'][1].update(puerto=0, siguiente_salto='10.0.99.1')
        x['routers'][1]['permisos'].append(dict(entrada=99, salida=99))
        self.assertEqual(RedSimpleMVP(escenario=x).consultar_red('pc-a', 'pc-b').motivo, 'bucle_rutas')
        x = config('dos_routers')
        x['routers'][0]['rutas'][1]['siguiente_salto'] = '10.0.99.3'
        with self.assertRaises(ValueError):
            leer_escenario(x)

    def test_prefijo_mas_especifico_y_gateway_ausente(self):
        x = config('dos_routers')
        # /24 directo gana a /0, que devolveria el contacto a r1 y crearia un bucle.
        x['routers'][1]['rutas'].append(dict(destino='0.0.0.0/0', puerto=0,
                                            siguiente_salto='10.0.99.1'))
        x['routers'][1]['permisos'].append(dict(entrada=99, salida=99))
        self.assertTrue(RedSimpleMVP(escenario=x).consultar_red('pc-a', 'pc-b').permitido)
        x['routers'][1]['rutas'].pop(1)
        self.assertEqual(RedSimpleMVP(escenario=x).consultar_red('pc-a', 'pc-b').motivo, 'bucle_rutas')
        x = config('dos_segmentos_router')
        x['equipos'][0]['interfaces'][0]['gateway'] = None
        self.assertEqual(RedSimpleMVP(escenario=x).consultar_red('pc-a', 'pc-b').motivo, 'sin_gateway')

    def test_fallas_temporales_no_cambian_direcciones(self):
        m = self.modelo('dos_segmentos_router')
        antes = {n: (p.ip, p.mascara, p.gateway) for n, p in m.equipos().items()}
        for dispositivo in [m.switches['sw1'], m.routers['r1']]:
            dispositivo.deshabilitar()
            self.assertFalse(m.consultar_red('pc-a', 'pc-b').permitido)
            m.routers['r1'].asignar_ips()
            self.assertEqual(antes, {n: (p.ip, p.mascara, p.gateway) for n, p in m.equipos().items()})
            dispositivo.habilitar()
            self.assertTrue(m.consultar_red('pc-a', 'pc-b').permitido)
        m.G.edges['sw2', 'pc-b']['activo'] = False
        self.assertFalse(m.consultar_red('pc-a', 'pc-b').permitido)
        self.assertEqual(antes, {n: (p.ip, p.mascara, p.gateway) for n, p in m.equipos().items()})
        self.assertFalse(self.modelo('enlace_cortado').consultar_red('pc-a', 'pc-b').permitido)

    def test_conectar_desconectar_otro_endpoint_no_renumera(self):
        m = RedSimpleMVP()
        antes = {n: p.ip for n, p in m.equipos().items()}
        sw = m.switches['switch1']
        sw.desconectar('computadora2')
        self.assertEqual(antes, {n: p.ip for n, p in m.equipos().items()})
        sw.conectar('computadora2', puerto=1)
        pc = ComputadoraAgent(m, '192.168.1.100')
        m.G.add_node('computadora-extra', tipo='computadora', activo=True, dispositivo=pc, agent=[])
        m.grid.place_agent(pc, 'computadora-extra')
        sw.conectar('computadora-extra', puerto=5)
        self.assertEqual(antes, {n: p.ip for n, p in m.equipos().items() if n in antes})

    def test_asignador_legacy_reserva_ips_independiente_de_nombres_y_estado(self):
        grafo, modelo = nx.Graph(), mesa.Model()
        r, sw = Router('r', grafo), Switch('sw', grafo)
        r.configurar_puerto(0, '10.0.0.0', '24')
        r.conectar('sw', puerto=0)
        pcs = {}
        for nombre in ['z', 'a']:
            pc = ComputadoraAgent(modelo, '0.0.0.0')
            grafo.add_node(nombre, tipo='computadora', activo=True, dispositivo=pc)
            sw.conectar(nombre)
            pcs[nombre] = pc
        self.assertEqual(pcs['z'].ip, '10.0.0.2')
        self.assertEqual(pcs['a'].ip, '10.0.0.3')
        sw.desconectar('z')
        sw.deshabilitar()
        r.asignar_ips()
        self.assertEqual(pcs['a'].ip, '10.0.0.3')
        sw.conectar('z')
        sw.habilitar()
        self.assertEqual(pcs['z'].ip, '10.0.0.2')

    def test_demo_cinco_repetible_y_conserva_estado_inicial_y_direcciones(self):
        referencia = json.loads((RAIZ / 'docs/evidencia/paso2/referencia-v2.json').read_text(encoding='utf-8'))
        modelos = [RedSimpleMVP(), self.modelo('cinco_pcs')]
        for m in modelos:
            for _ in range(10):
                m.step()
            self.assertEqual({n: {k: e[k] for k in referencia['historia'][0]['equipos'][n]}
                              for n, e in m.historia[0]['equipos'].items()},
                             referencia['historia'][0]['equipos'])
            self.assertEqual({p.ip for p in m.agents}, {f'192.168.1.{i}' for i in range(2, 7)})
        self.assertEqual(modelos[0].historia, modelos[1].historia)
        self.assertEqual(modelos[0].eventos, modelos[1].eventos)

    def test_rechaza_formato_y_referencias_antes_de_crear_agentes(self):
        def cambiar(objeto, ruta, valor):
            for clave in ruta[:-1]:
                objeto = objeto[clave]
            objeto[ruta[-1]] = valor
        casos = [
            (['version'], 99), (['version'], True), (['campo_inventado'], 1),
            (['equipos', 0, 'interfaces'], []),
            (['equipos', 0, 'interfaces', 0, 'vlan'], 999),
            (['equipos', 0, 'interfaces', 0, 'ip'], '10.9.0.1/24'),
            (['equipos', 0, 'interfaces', 0, 'ip'], '10.0.10.0/24'),
            (['equipos', 0, 'interfaces', 0, 'gateway'], '10.0.10.99'),
            (['equipos', 0, 'departamento'], 'inexistente'),
            (['equipos', 0, 'estado', 'disponible'], 'si'),
            (['equipos', 0, 'estado', 'infeccion'], 'DESCONOCIDO'),
            (['switches', 0, 'capacidad'], 0),
            (['switches', 0, 'puertos', 1, 'numero'], 99),
            (['switches', 0, 'puertos', 0, 'vlans'], [10, 20]),
            (['enlaces', 0, 'a', 'dispositivo'], 'inexistente'),
            (['enlaces', 0, 'a', 'puerto'], 1),
            (['routers', 0, 'rutas', 0, 'puerto'], 7),
            (['routers', 0, 'rutas', 0, 'destino'], '10.0.20.0/24'),
            (['routers', 0, 'permisos', 0, 'salida'], 999),
        ]
        for ruta, valor in casos:
            x = config('dos_segmentos_router')
            cambiar(x, ruta, valor)
            with self.subTest(ruta=ruta), patch('source.topologia.ComputadoraAgent') as agente:
                with self.assertRaises(ValueError):
                    RedSimpleMVP(escenario=x)
                agente.assert_not_called()

    def test_rechaza_duplicados_y_multihoming(self):
        for caso in ['id', 'ip', 'puerto', 'enlace', 'interfaces', 'ruta', 'vlan']:
            x = config('dos_pcs_switch')
            if caso == 'id':
                x['switches'][0]['id'] = 'pc-a'
            elif caso == 'ip':
                x['equipos'][1]['interfaces'][0]['ip'] = x['equipos'][0]['interfaces'][0]['ip']
            elif caso == 'puerto':
                x['enlaces'][1]['b']['puerto'] = 0
            elif caso == 'enlace':
                x['enlaces'].append(deepcopy(x['enlaces'][0]))
            elif caso == 'interfaces':
                x['equipos'][0]['interfaces'] *= 2
            elif caso == 'ruta':
                x = config('dos_segmentos_router')
                x['routers'][0]['rutas'] *= 2
            else:
                x['vlans'] *= 2
            with self.subTest(caso=caso), self.assertRaises(ValueError):
                leer_escenario(x)

    def test_rechaza_ips_duplicadas_aunque_enlace_este_caido(self):
        x = config('dos_pcs_switch')
        x['enlaces'][1]['activo'] = False
        x['equipos'][1]['interfaces'][0]['ip'] = x['equipos'][0]['interfaces'][0]['ip']
        with self.assertRaises(ValueError):
            leer_escenario(x)

    def test_no_muta_configuracion_y_estado_de_escenario_es_explicito(self):
        x = config('dos_pcs')
        antes = deepcopy(x)
        a = RedSimpleMVP(escenario=x, prob_vulnerabilidad=0)
        b = RedSimpleMVP(escenario=x, prob_vulnerabilidad=1)
        a.programar(1, 'parchear', 'pc-b')
        a.step()
        self.assertEqual(x, antes)
        self.assertTrue(b.equipos()['pc-b'].vulnerabilidades['worm'])
        with self.assertRaises(ValueError):
            RedSimpleMVP(escenario=x, estado_inicial={})


if __name__ == '__main__':
    unittest.main()
