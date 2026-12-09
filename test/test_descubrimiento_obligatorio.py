from copy import deepcopy
import unittest

from source.diseno_experimental import catalogo
from source.escenarios_comparacion import casos_30_pc, casos_100_pc
from source.experimentos import materializar
from source.mvp_ransomworm import RedSimpleMVP
from source.escenarios_red import leer_escenario


class DescubrimientoObligatorioTests(unittest.TestCase):
    def test_ningun_caso_arranca_con_endpoints_conocidos(self):
        for caso in catalogo(3)[0]+casos_100_pc(3):
            m,_=materializar(caso,42,3)
            for nombre,memoria in m.propagador.instantanea().items():
                self.assertEqual(memoria['conocidos'],[])
                self.assertEqual(memoria['consultados'],[])
                self.assertEqual(memoria['puerta_enlace'],m.equipos()[nombre].gateway)
            self.assertGreater(m.propagador.config['presupuesto_descubrimiento'],0)

    def test_escenario_antiguo_y_override_no_eluden_descubrimiento(self):
        c=leer_escenario('escenarios/minimos/propagacion_conocida.json')
        antes=deepcopy(c)
        m=RedSimpleMVP(escenario=c,prob_defensa_it=0,tiempo_t=20,
            propagacion=dict(presupuesto_descubrimiento=0,
                conocimiento_inicial=[dict(origen='computadora1',direcciones=['192.168.1.3'])]))
        self.assertEqual(c,antes)
        self.assertFalse(any(m.propagador.conocidos.values()))
        self.assertEqual(m.G.graph['escenario']['propagacion']['conocimiento_inicial'],[])
        m.step()
        self.assertTrue(any(e['tipo']=='descubrimiento' for e in m.eventos))
        self.assertFalse(any(e['tipo']=='intento' for e in m.eventos))

    def test_nuevo_infectado_descubre_sin_heredar_y_objetivos_no_son_inventario(self):
        caso=casos_30_pc(5)[2]
        caso['escenario']['propagacion'].update(presupuesto_descubrimiento=56,presupuesto_intentos=30,
            redes_descubrimiento=[f'10.0.{i}.0/28' for i in range(1,5)])
        caso['parametros']['prob_infeccion']=1
        m,_=materializar(caso,42,5)
        m.step()
        self.assertFalse(any(e['tipo']=='intento' for e in m.eventos))
        self.assertEqual(len(m.propagador.conocidos['pc01']),29)
        self.assertTrue(any(e['tipo']=='descubrimiento' and e['motivo']=='destino_inexistente' for e in m.eventos))
        m.step()
        self.assertEqual(len(m.propagador.conocidos['pc02']),0)
        m.step()  # finaliza latencia; aun no puede emitir en este tick
        m.step()
        descubrimientos=[e for e in m.eventos if e['tipo']=='descubrimiento' and e['origen']=='pc02']
        self.assertTrue(descubrimientos)
        self.assertFalse(any(e['tipo']=='intento' and e['origen']=='pc02' and e['tick']==4 for e in m.eventos))

    def test_default_cubre_toda_la_subred_y_no_solo_primeras_catorce_ips(self):
        m=RedSimpleMVP(num_nodos=30)
        self.assertIn('192.168.1.31',m.propagador.candidatos)
        self.assertIn('192.168.1.200',m.propagador.candidatos)
