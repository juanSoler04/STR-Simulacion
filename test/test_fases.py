"""Casos deterministas y de independencia para la semantica temporal v2."""
import unittest
from source.mvp_ransomworm import RedSimpleMVP
from source.conectividad import ResultadoRed
from source.topologia import escenario_sencillo
from test.ayudas import contactos_conocidos


def inicial(infectado=True):
    return {f"computadora{i}": {
        "infeccion": "PROPAGANDO" if i == 1 and infectado else "LIMPIO",
        "vulnerable": i != 1,
    } for i in range(1, 4)}


class Cadena(RedSimpleMVP):
    """Doble de contactos A-B-C: evita dar reenvio de red a las PCs.

    Los permisos reales y topologias declarativas se incorporan en pasos 3-4.
    """
    def consultar_red(self, origen, destino):
        vecinos = {"computadora1": ["computadora2"],
                   "computadora2": ["computadora1", "computadora3"],
                   "computadora3": ["computadora2"]}
        if destino not in vecinos[origen]:
            return ResultadoRed(False, 'sin_ruta')
        return super().consultar_red(origen, destino)


class OrdenInverso(Cadena):
    def equipos(self):
        return dict(reversed(list(super().equipos().items())))

class FasesTests(unittest.TestCase):
    def modelo(self, clase=Cadena, **opciones):
        config = dict(num_nodos=3, estado_inicial=inicial(), prob_infeccion=1,
                      prob_defensa_it=0, prob_vulnerabilidad_so=0,
                      proporcion_actualizacion_automatica=0, tiempo_t=20,
                      propagacion=contactos_conocidos(escenario_sencillo(3)))
        config.update(opciones)
        return clase(**config)

    def test_cadena_no_encadena_y_respeta_latencia(self):
        m = self.modelo()
        m.step()
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'LIMPIO')
        m.step()
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'LATENTE')
        self.assertEqual(m.equipos()['computadora3'].infeccion, 'LIMPIO')
        m.step()
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'PROPAGANDO')
        self.assertEqual(m.equipos()['computadora3'].infeccion, 'LIMPIO')
        m.step()  # B descubre a C; no lo contagia en el mismo tick.
        self.assertEqual(m.equipos()['computadora3'].infeccion, 'LIMPIO')
        m.step()
        self.assertEqual(m.equipos()['computadora3'].comprometido_en, 5)

    def test_orden_de_agentes_y_contactos_no_altera_resultados(self):
        for seed in range(8):
            a = self.modelo(seed=seed, prob_infeccion=.45, prob_defensa_it=.13)
            b = self.modelo(OrdenInverso, seed=seed, prob_infeccion=.45, prob_defensa_it=.13)
            for _ in range(12):
                a.step()
                b.step()
            self.assertEqual(a.historia, b.historia)
            self.assertEqual(a.eventos, b.eventos)
            self.assertEqual(a.programados, b.programados)

    def test_fuentes_por_evento_no_dependen_del_consumo(self):
        a, b = self.modelo(seed=17), self.modelo(seed=17)
        for _ in range(10):
            b.random.random()
            b.sorteo('deteccion', 99, 'ruido')
            b.sorteo('inicializacion', 'ruido')
            b.instantanea()
            a.step()
            b.step()
        self.assertEqual(a.historia, b.historia)
        self.assertEqual(a.eventos, b.eventos)
        self.assertNotEqual(a.sorteo('contacto', 1, 'a', 'b'),
                            a.sorteo('deteccion', 1, 'a', 'b'))

    def test_vulnerabilidad_solo_inicial_o_evento(self):
        m = self.modelo(estado_inicial={f'computadora{i}': {} for i in range(1, 4)},
                        prob_vulnerabilidad=1)
        for _ in range(5):
            m.step()
        self.assertTrue(all(not p.vulnerabilidades['worm'] for p in m.agents))
        m.programar(6, 'vulnerabilidad', 'computadora2', True)
        m.step()
        self.assertTrue(m.equipos()['computadora2'].vulnerabilidades['worm'])
        self.assertTrue(all(not p.tiene_infeccion for p in m.agents))

    def test_inicializacion_repetible_y_no_repetida_por_tick(self):
        a, b = RedSimpleMVP(seed=9), RedSimpleMVP(seed=9)
        self.assertEqual(a.historia, b.historia)
        antes = {n: p.vulnerabilidades.copy() for n, p in a.equipos().items()}
        a.step()
        self.assertEqual(antes, {n: p.vulnerabilidades for n, p in a.equipos().items()})

    def test_intento_y_cifrado_progresan_sin_respuesta_automatica(self):
        m = self.modelo(tiempo_t=3)
        m.step()  # Descubrimiento previo; habilitar detector para el intento.
        m.defensor.config.update(activo=True,prob_observacion=1)
        m.step()
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'LATENTE')
        self.assertFalse(m.equipos()['computadora1'].aislado)
        m.step()
        pc = m.equipos()['computadora1']
        self.assertFalse(pc.aislado)
        self.assertTrue(pc.tiene_infeccion)
        self.assertTrue(pc.cifrado)  # aislamiento no impide el dano local
        self.assertTrue(pc.vulnerabilidades['worm'] is False)

    def test_aislamiento_programado_previene_contactos_del_tick(self):
        for nombre in ('computadora1', 'computadora2'):
            m = self.modelo()
            m.programar(1, 'aislar', nombre)
            m.step()
            self.assertEqual(m.equipos()['computadora2'].infeccion, 'LIMPIO')

    def test_parcheo_antes_de_contacto_no_limpia_paciente_cero(self):
        m = self.modelo()
        m.programar(1, 'parchear', 'computadora1')
        m.programar(1, 'parchear', 'computadora2')
        m.step()
        self.assertTrue(m.equipos()['computadora1'].tiene_infeccion)
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'LIMPIO')

    def test_cifrado_no_cancela_contacto_simultaneo(self):
        m = self.modelo(tiempo_t=2)
        m.step()  # Primero descubre; el cifrado coincide con el intento en t=2.
        m.step()
        self.assertTrue(m.equipos()['computadora1'].cifrado)
        self.assertEqual(m.equipos()['computadora2'].comprometido_en, 2)
        self.assertFalse(m.equipos()['computadora2'].cifrado)
        m.step()
        m.step()
        self.assertTrue(m.equipos()['computadora2'].cifrado)

    def test_latencia_y_cifrado_independientes(self):
        m = self.modelo(latencia=3, tiempo_t=2)
        for _ in range(4):
            m.step()
        pc = m.equipos()['computadora2']
        self.assertEqual(pc.infeccion, 'LATENTE')
        self.assertTrue(pc.cifrado)
        m.step()
        self.assertEqual(pc.infeccion, 'PROPAGANDO')
        self.assertEqual(m.equipos()['computadora3'].infeccion, 'LIMPIO')

    def test_persistencia_tras_cifrado_configurable(self):
        for persiste in (False, True):
            m = self.modelo(tiempo_t=1, propaga_cifrado=persiste)
            for _ in range(5):
                m.step()
            self.assertEqual(m.equipos()['computadora3'].tiene_infeccion, persiste)

    def test_indisponibilidad_no_equivale_a_aislamiento_o_limpieza(self):
        m = self.modelo(propaga_cifrado=True)
        m.programar(1, 'disponibilidad', 'computadora1', False)
        m.step()
        pc = m.equipos()['computadora1']
        self.assertFalse(pc.disponible)
        self.assertFalse(pc.aislado)
        self.assertTrue(pc.tiene_infeccion)
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'LIMPIO')

    def test_limpieza_restauracion_y_parcheo_son_independientes(self):
        m = self.modelo(tiempo_t=1)
        m.step()
        m.programar(2, 'aislar', 'computadora1')
        m.programar(2, 'limpiar', 'computadora1')
        m.step()
        pc = m.equipos()['computadora1']
        self.assertEqual(pc.infeccion, 'ELIMINADO')
        self.assertTrue(pc.cifrado)
        self.assertTrue(pc.aislado)
        m.programar(3, 'restaurar', 'computadora1')
        m.step()
        self.assertFalse(pc.cifrado)
        self.assertTrue(pc.aislado)
        self.assertEqual(pc.infeccion, 'ELIMINADO')

    def test_limpieza_sin_parcheo_permite_reinfeccion(self):
        config = inicial()
        config['computadora2']['infeccion'] = 'PROPAGANDO'
        m = self.modelo(estado_inicial=config)
        m.programar(1, 'limpiar', 'computadora2')
        m.step()
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'ELIMINADO')
        m.step()
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'LATENTE')
        self.assertEqual(m.equipos()['computadora2'].comprometido_en, 2)

    def test_sin_fuente_o_con_probabilidad_cero_no_hay_compromisos(self):
        for opciones in ({'estado_inicial': inicial(False)}, {'prob_infeccion': 0}):
            m = self.modelo(**opciones)
            for _ in range(5):
                m.step()
            self.assertFalse(any(e['tipo'] == 'compromiso' for e in m.eventos))

    def test_historia_no_muta_y_empates_programados_tienen_orden(self):
        m = self.modelo()
        m.programar(1, 'vulnerabilidad', 'computadora2', False)
        m.programar(1, 'vulnerabilidad', 'computadora2', True)
        m.step()
        m.step()
        self.assertEqual(m.equipos()['computadora2'].infeccion, 'LATENTE')
        self.assertEqual(m.historia[0]['equipos']['computadora2']['infeccion'], 'LIMPIO')
        self.assertEqual([r['tick'] for r in m.historia], [0, 1, 2])
        self.assertEqual(m.steps, m.tick)

    def test_valida_configuracion_y_eventos(self):
        for opcion in ({'latencia': 0}, {'latencia': True}, {'tiempo_t': 1.5},
                       {'prob_infeccion': float('nan')}, {'num_nodos': True},
                       {'propaga_cifrado': 1}, {'seed': False}, {'estado_inicial': {}}):
            with self.subTest(opcion=opcion), self.assertRaises(ValueError):
                self.modelo(**opcion)
        m = self.modelo()
        for evento in ((0, 'aislar', 'computadora1'), (1, 'aislar', 'no-existe'),
                       (1, 'inventar', 'computadora1'), (1, 'vulnerabilidad', 'computadora1')):
            with self.subTest(evento=evento), self.assertRaises(ValueError):
                m.programar(*evento)


if __name__ == '__main__':
    unittest.main()
