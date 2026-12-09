from collections import Counter
from copy import deepcopy
from pathlib import Path
import unittest

from source.escenarios_comparacion import casos_100_pc, escenario_empresarial
from source.escenarios_red import leer_escenario
from source.experimentos import materializar


class Comparacion100Tests(unittest.TestCase):
    def test_distribuciones_y_archivos_reproducibles(self):
        for redes,distribucion in [(1,[100]),(2,[50,50]),(4,[25,25,25,25])]:
            c=escenario_empresarial(redes)
            self.assertEqual(list(Counter(p['interfaces'][0]['vlan'] for p in c['equipos']).values()),distribucion)
            self.assertEqual(len({p['id'] for p in c['equipos']}),100)
            self.assertEqual([p['id'] for p in c['equipos'] if p['estado']['infeccion']=='PROPAGANDO'],['pc01'])
            self.assertEqual(len(c['routers'][0]['permisos']),redes*(redes-1))
            self.assertEqual(c,leer_escenario(Path('escenarios')/f'100pc-{redes}redes.json'))

    def test_trabajo_entre_redes_y_contagio_con_probabilidad_extrema(self):
        for caso in casos_100_pc(3):
            control=deepcopy(caso)
            control['parametros']['prob_infeccion']=0
            for p in control['escenario']['equipos']:p['estado']['infeccion']='LIMPIO'
            m,_=materializar(control,42,3)
            for _ in range(3):m.step()
            self.assertEqual(m.actividad.generadas,300)
            self.assertEqual(m.actividad.completadas,300)
            caso['parametros']['prob_infeccion']=1
            caso['parametros']['proporcion_desactualizadas']=1
            caso['escenario']['propagacion'].update(presupuesto_intentos=99,preferencia_local=0)
            caso['escenario']['propagacion'].update(presupuesto_descubrimiento=100,
                redes_descubrimiento=[p['interfaces'][0]['ip'].split('/')[0]+'/32' for p in caso['escenario']['equipos']])
            m,_=materializar(caso,42,3)
            m.step()
            self.assertEqual(sum(p.comprometido_en is not None for p in m.equipos().values()),1)
            m.step()
            self.assertEqual(sum(p.comprometido_en is not None for p in m.equipos().values()),100)

    def test_gui_carga_las_tres_distribuciones(self):
        import tkinter as tk
        from source.gui_ransomworm import SimulacionGUI
        root=tk.Tk();root.withdraw();app=SimulacionGUI(root)
        try:
            self.assertEqual(set(app.casos),{'100pc-1redes','100pc-2redes','100pc-4redes'})
            self.assertEqual(app.caso_activo['id'],'100pc-1redes')
            self.assertEqual(app.model.num_nodos,100)
            for redes in (1,2,4):
                app.caso_variable.set(f'100pc-{redes}redes')
                self.assertTrue(app.cargar_experimento())
                self.assertEqual(app.model.num_nodos,100)
                self.assertEqual(len(app.model.G.graph['escenario']['vlans']),redes)
        finally:app.close()
