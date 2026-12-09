from copy import deepcopy
import unittest

from source.actualizaciones import configurar_actualizaciones
from source.escenarios_comparacion import casos_30_pc
from source.experimentos import materializar, configuracion_efectiva


class ActualizacionesTests(unittest.TestCase):
    def preparar(self,caso,proporcion):
        caso=deepcopy(caso)
        caso['parametros'].update(proporcion_desactualizadas=proporcion,prob_infeccion=1)
        caso['escenario']['propagacion'].update(presupuesto_descubrimiento=30,presupuesto_intentos=30,
            redes_descubrimiento=[p['interfaces'][0]['ip'].split('/')[0]+'/32' for p in caso['escenario']['equipos']])
        m,_=materializar(caso,42,4)
        for _ in range(4):m.step()
        return m

    def test_actualizadas_se_descubren_pero_no_se_infectan(self):
        for caso in casos_30_pc(4):
            m=self.preparar(caso,0)
            self.assertEqual(len(m.propagador.conocidos['pc01']),29)
            self.assertTrue(all(p.actualizada and not p.tiene_infeccion for n,p in m.equipos().items() if n!='pc01'))
            intentos=[e for e in m.eventos if e['tipo']=='intento']
            self.assertTrue(intentos)
            self.assertTrue(all(e['actualizada'] and e['probabilidad_exito']==0 and not e['exito'] for e in intentos))

    def test_desactualizadas_son_susceptibles_no_infeccion_automatica(self):
        for caso in casos_30_pc(4):
            m=self.preparar(caso,1)
            self.assertTrue(all(not p.actualizada and p.tiene_infeccion for p in m.equipos().values()))
            self.assertEqual(sum(p['comprometido_en'] is not None for p in m.historia[1]['equipos'].values()),1)

    def test_misma_distribucion_de_actualizaciones_entre_topologias_y_semillas(self):
        conjuntos=[]
        for caso in casos_30_pc(4):
            for semilla in (42,43):
                m,_=materializar(caso,semilla,4)
                conjuntos.append({n for n,p in m.equipos().items() if not p.actualizada})
                self.assertEqual(len(conjuntos[-1]),22)  # paciente cero + ceil(29*0.7)
                ef=configuracion_efectiva(m,4)
                self.assertFalse(ef['defensa_automatica'])
                self.assertEqual(ef['parametros']['proporcion_desactualizadas'],.7)
                self.assertTrue(all(p['estado']['vulnerable']==(p['id'] in conjuntos[-1]) for p in ef['escenario']['equipos']))
        self.assertTrue(all(c==conjuntos[0] for c in conjuntos))

    def test_validacion_de_proporcion_y_escenario_inmutable(self):
        c=casos_30_pc()[0]['escenario'];antes=deepcopy(c)
        for valor in (-1,1.1,True,float('nan'),'0.5'):
            with self.assertRaises(ValueError):configurar_actualizaciones(c,valor)
        configurar_actualizaciones(c,0)
        self.assertEqual(c,antes)
