"""Conocimiento parcial, seleccion sin estado oculto y presupuestos por origen."""
from copy import deepcopy
from pathlib import Path
import unittest
from unittest.mock import patch

from source.escenarios_red import leer_escenario
from source.mvp_ransomworm import RedSimpleMVP
from source.propagacion import seleccionar_destinos
from test.ayudas import contactos_conocidos

RAIZ = Path(__file__).resolve().parents[1]
MINIMOS = RAIZ / 'escenarios/minimos'
A, B, C = 'computadora1', 'computadora2', 'computadora3'


class PropagacionTests(unittest.TestCase):
    def config(self):
        c=leer_escenario(MINIMOS / 'propagacion_conocida.json')
        c['propagacion'].update(contactos_conocidos(c))
        return c

    def modelo(self, config=None, **cambios):
        parametros = dict(escenario=config or self.config(), prob_infeccion=1,
                          prob_defensa_it=0, prob_vulnerabilidad_so=0,
                      proporcion_actualizacion_automatica=0, tiempo_t=20)
        parametros.update(cambios)
        return RedSimpleMVP(**parametros)

    def test_presupuesto_cero_antiguo_se_migra_y_exige_descubrir_primero(self):
        m = self.modelo(propagacion=dict(conocimiento_inicial=[], presupuesto_descubrimiento=0))
        m.step()
        self.assertFalse(any(e['tipo'] == 'intento' for e in m.eventos))
        self.assertEqual(m.equipos()[B].infeccion, 'LIMPIO')
        self.assertTrue(m.propagador.conocidos[A])
        m.step()
        self.assertTrue(any(e['tipo']=='intento' for e in m.eventos))

    def test_descubrimiento_se_usa_recien_en_tick_siguiente(self):
        m = self.modelo(config=leer_escenario(MINIMOS / 'descubrimiento_limitado.json'))
        m.step()
        self.assertFalse(any(e['tipo'] == 'intento' for e in m.eventos))
        self.assertIn('10.0.10.20', m.propagador.conocidos['pc-a'])
        m.step()
        self.assertEqual(m.equipos()['pc-b'].comprometido_en, 2)
        self.assertEqual(len([e for e in m.eventos if e['tipo'] == 'descubrimiento']), 1)

    def test_descubrimiento_no_aprende_vulnerabilidad(self):
        x = leer_escenario(MINIMOS / 'descubrimiento_limitado.json')
        x['equipos'][1]['estado']['vulnerable'] = False
        m = self.modelo(config=x)
        m.step()
        self.assertEqual(m.propagador.conocidos['pc-a'], {'10.0.10.20'})
        m.step()
        intento = next(e for e in m.eventos if e['tipo'] == 'intento')
        self.assertEqual(intento['motivo'], 'no_vulnerable')
        self.assertTrue(intento['contacto_permitido'])
        self.assertFalse(intento['elegible'])

    def test_seleccion_no_cambia_al_modificar_estados_ocultos(self):
        for seed in range(8):
            x, y = self.config(), self.config()
            for pc in y['equipos'][1:]:
                pc['estado']['vulnerable'] = False
            a = self.modelo(config=x, seed=seed, prob_infeccion=0,
                            propagacion=dict(presupuesto_intentos=1))
            b = self.modelo(config=y, seed=seed, prob_infeccion=0,
                            propagacion=dict(presupuesto_intentos=1))
            for _ in range(5):
                a.step(); b.step()
            seleccion = lambda m: [(e['tick'], e['origen'], e['direccion'])
                                    for e in m.eventos if e['tipo'] == 'intento']
            self.assertEqual(seleccion(a), seleccion(b))

    def test_seleccion_no_filtra_destinos_ya_infectados(self):
        x = self.config()
        x['equipos'][1]['estado']['infeccion'] = 'PROPAGANDO'
        x['propagacion']['redes_descubrimiento'] = ['192.168.1.3/32']
        m = self.modelo(config=x)
        m.step()
        m.step()
        intento = next(e for e in m.eventos if e['tipo'] == 'intento')
        self.assertEqual(intento['motivo'], 'ya_comprometido')
        self.assertEqual(intento['destino'], B)

    def test_presupuestos_independientes_y_costos_de_fallos(self):
        m = self.modelo(propagacion=dict(presupuesto_descubrimiento=2, presupuesto_intentos=1,
            redes_descubrimiento=['192.168.1.8/29'],
            conocimiento_inicial=[dict(origen=A, direcciones=['192.168.1.99'])]))
        m.step()
        consulta = [e for e in m.eventos if e['tipo'] == 'descubrimiento']
        intentos = [e for e in m.eventos if e['tipo'] == 'intento']
        self.assertEqual((len(consulta), len(intentos)), (2, 0))
        self.assertTrue(all(e['motivo']=='destino_inexistente' for e in consulta))
        self.assertNotIn('192.168.1.99',m.propagador.conocidos[A])
        presupuesto = next(e for e in m.eventos if e['tipo'] == 'presupuesto_propagacion')
        self.assertEqual((presupuesto['descubrimientos'], presupuesto['intentos']), (2, 0))

    def test_cada_origen_respeta_limites_y_no_repite_ip_en_tick(self):
        x = self.config()
        x['equipos'][1]['estado']['infeccion'] = 'PROPAGANDO'
        m = self.modelo(config=x, prob_infeccion=0,
            propagacion=dict(presupuesto_descubrimiento=1, presupuesto_intentos=1,
                              redes_descubrimiento=['192.168.1.8/29']))
        for _ in range(5):
            m.step()
        for registro in [e for e in m.eventos if e['tipo'] == 'presupuesto_propagacion']:
            eventos = [e for e in m.eventos if e['tick'] == registro['tick'] and e['origen'] == registro['origen']]
            for tipo, campo in [('descubrimiento', 'descubrimientos'), ('intento', 'intentos')]:
                direcciones = [e['direccion'] for e in eventos if e['tipo'] == tipo]
                self.assertEqual(len(direcciones), registro[campo])
                self.assertLessEqual(len(direcciones), 1)
                self.assertEqual(len(direcciones), len(set(direcciones)))

    def test_descubrimientos_sin_intentos_no_comprometen(self):
        m = self.modelo(config=leer_escenario(MINIMOS / 'descubrimiento_limitado.json'),
                        propagacion=dict(presupuesto_intentos=0))
        for _ in range(4):
            m.step()
        self.assertTrue(m.propagador.conocidos['pc-a'])
        self.assertFalse(any(e['tipo'] in ('intento', 'compromiso') for e in m.eventos))

    def test_preferencia_local_extremos_y_alternativa_si_clase_vacia(self):
        ips = ['10.0.0.2', '10.0.0.3', '10.0.1.2']
        sorteo = lambda *args: .25
        elegir = lambda pref, presupuesto: seleccionar_destinos(ips, '10.0.0.0/24', presupuesto,
                                                                 pref, sorteo, 'prueba', 1, 'a')
        self.assertEqual(elegir(1, 1), ['10.0.0.2'])
        self.assertEqual(elegir(0, 1), ['10.0.1.2'])
        self.assertEqual(set(elegir(0, 10)), set(ips))
        self.assertEqual(set(elegir(1, 10)), set(ips))

    def test_ruta_servicio_y_reglas_se_exigen_antes_del_sorteo(self):
        for razon in ('regla', 'servicio', 'ruta'):
            x = self.config()
            x['propagacion']['redes_descubrimiento'] = ['192.168.1.3/32']
            m = self.modelo(config=x)
            m.step()  # Descubrir antes de cerrar el acceso.
            if razon == 'regla':
                x['politica'] = dict(predeterminada='denegar', reglas=[])
                m.politica=x['politica']
                esperado = 'regla_denegada'
            elif razon == 'servicio':
                x['equipos'][1]['servicios'] = []
                m.equipos()[B].servicios=set()
                esperado = 'servicio_cerrado'
            else:
                x['enlaces'][2]['activo'] = False  # switch1 a computadora2
                m.G.edges['switch1',B]['activo']=False
                esperado = 'sin_camino_local'
            original = m.sorteo
            with patch.object(m, 'sorteo', side_effect=original) as sorteos:
                m.step()
            intento = next(e for e in m.eventos if e['tipo'] == 'intento')
            self.assertEqual(intento['motivo'], esperado)
            self.assertFalse(intento['elegible'])
            self.assertFalse(any(c.args[0] == 'contacto' for c in sorteos.call_args_list))

    def test_control_probabilidad_y_proteccion(self):
        for probabilidad, protegido, exito in [(0, False, False), (1, True, False), (1, False, True)]:
            x = self.config()
            x['equipos'][1]['estado']['vulnerable'] = not protegido
            x['propagacion']['redes_descubrimiento'] = ['192.168.1.3/32']
            m = self.modelo(config=x, prob_infeccion=probabilidad)
            m.step()
            m.step()
            intento = next(e for e in m.eventos if e['tipo'] == 'intento')
            self.assertEqual(intento['exito'], exito)
            self.assertEqual(m.equipos()[B].tiene_infeccion, exito)

    def test_sin_infeccion_inicial_no_hay_descubrimientos_o_compromisos(self):
        x = self.config()
        x['equipos'][0]['estado']['infeccion'] = 'LIMPIO'
        m = self.modelo(config=x)
        for _ in range(5):
            m.step()
        self.assertFalse(m.eventos)

    def test_no_se_hereda_memoria_del_infectante_y_limpiar_la_reinicia(self):
        x = self.config()
        x['propagacion']['redes_descubrimiento'] = ['192.168.1.3/32']
        m = self.modelo(config=x)
        m.step()
        self.assertFalse(m.propagador.conocidos[B])
        m.propagador.conocidos[B].add('192.168.1.99')
        m.programar(2, 'limpiar', B)
        m.step()  # A puede reinfectar; B sigue sin heredar la memoria de A.
        self.assertFalse(m.propagador.conocidos[B])
        self.assertFalse(m.propagador.consultados[B])

    def test_multiples_exitos_producen_un_compromiso_unico(self):
        x = self.config()
        x['equipos'][1]['estado']['infeccion'] = 'PROPAGANDO'
        x['propagacion']['conocimiento_inicial'] = [dict(origen=n, direcciones=['192.168.1.4']) for n in (A, B)]
        m = self.modelo(config=x)
        m.step()
        m.step()
        self.assertEqual(len([e for e in m.eventos if e['tipo'] == 'intento' and e['exito']]), 2)
        self.assertEqual(len([e for e in m.eventos if e['tipo'] == 'compromiso']), 1)

    def test_emision_pausada_en_latencia_aislamiento_o_inactividad(self):
        for campo, valor in [('infeccion', 'LATENTE'), ('aislado', True), ('disponible', False), ('cifrado', True)]:
            x = self.config()
            x['equipos'][0]['estado'][campo] = valor
            m = self.modelo(config=x)
            m.step()
            self.assertFalse(any(e['tipo'] in ('descubrimiento', 'intento') for e in m.eventos))
        m = self.modelo()
        m.G.nodes[A]['activo'] = False
        m.step()
        self.assertFalse(any(e['tipo'] == 'intento' for e in m.eventos))

    def test_nunca_consulta_su_propia_ip_y_memoria_historica_no_muta(self):
        x = self.config()
        x['propagacion'].update(conocimiento_inicial=[], redes_descubrimiento=['192.168.1.0/29'],
                                presupuesto_descubrimiento=20, presupuesto_intentos=20)
        m = self.modelo(config=x)
        m.step()
        for e in m.eventos:
            if e['tipo'] in ('descubrimiento', 'intento'):
                self.assertNotEqual(e['direccion'], m.equipos()[e['origen']].ip)
        self.assertFalse(m.historia[0]['conocimiento'][A]['consultados'])
        self.assertTrue(m.historia[1]['conocimiento'][A]['consultados'])

    def test_validacion_de_configuracion_antes_de_crear_agentes(self):
        casos = [dict(presupuesto_intentos=-1), dict(presupuesto_descubrimiento=True),
                 dict(preferencia_local=float('nan')), dict(preferencia_local=2),
                 dict(mecanismo='otro'), dict(servicio='inexistente'), dict(campo_oculto=1),
                 dict(redes_descubrimiento=['10.0.0.0/8']),
                 dict(redes_descubrimiento=['10.0.0.0/24', '10.0.0.0/25']),
                 dict(conocimiento_inicial=[dict(origen='no-existe', direcciones=[])]),
                 dict(conocimiento_inicial=[dict(origen=A, direcciones=['192.168.1.2'])]),
                 dict(conocimiento_inicial=[dict(origen=A, direcciones=['999.1.1.1'])]),
                 dict(conocimiento_inicial=[dict(origen=A, direcciones=[])] * 2)]
        for caso in casos:
            with self.subTest(caso=caso), patch('source.topologia.ComputadoraAgent') as agente:
                with self.assertRaises(ValueError):
                    self.modelo(propagacion=caso)
                agente.assert_not_called()

    def test_configuracion_no_muta_y_mismo_escenario_repite_eventos(self):
        x = self.config()
        antes = deepcopy(x)
        a, b = self.modelo(config=x), self.modelo(config=x)
        for _ in range(8):
            a.step(); b.step()
        self.assertEqual(x, antes)
        self.assertEqual(a.historia, b.historia)
        self.assertEqual(a.eventos, b.eventos)

    def test_anular_intentos_no_desactiva_descubrimiento_ni_limpia(self):
        m = self.modelo(tiempo_t=1, propaga_cifrado=True,
                        propagacion=dict(presupuesto_descubrimiento=0, presupuesto_intentos=0,
                                         redes_descubrimiento=['192.168.1.0/24']))
        m.step()
        self.assertTrue(m.equipos()[A].tiene_infeccion)
        self.assertTrue(m.equipos()[A].cifrado)
        self.assertTrue(m.hay_actividad_pendiente)
        self.assertTrue(any(e['tipo']=='descubrimiento' for e in m.eventos))

    def test_latencia_pendiente_sigue_incluso_si_ya_hubo_cifrado(self):
        x = self.config()
        x['equipos'][0]['estado'].update(infeccion='LATENTE', cifrado=True)
        m = self.modelo(config=x, latencia=3)
        for _ in range(2):
            m.step()
            self.assertTrue(m.hay_actividad_pendiente)
        m.step()
        self.assertEqual(m.equipos()[A].infeccion, 'PROPAGANDO')
        self.assertFalse(m.hay_actividad_pendiente)


if __name__ == '__main__':
    unittest.main()
