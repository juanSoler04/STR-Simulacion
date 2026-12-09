from copy import deepcopy
import unittest
from source.diseno_experimental import catalogo, referencia
from source.experimentos import materializar
from source.mvp_ransomworm import RedSimpleMVP


class DisenoTests(unittest.TestCase):
    def test_inventario_demanda_y_matriz_sin_replicas_duplicadas(self):
        casos,filas=catalogo()
        self.assertEqual(len(casos),33)
        self.assertEqual(len({c['id'] for c in casos}),33)
        self.assertEqual({f['experimento'] for f in filas},{'E0','E1','E2','E3','E4','E5','E7','E8','control'})
        self.assertEqual(len([f for f in filas if f['experimento']=='E5' and 'factores' in f]),8)
        base=referencia(3)
        for p in base['equipos']:p['estado']['infeccion']='LIMPIO'
        m=RedSimpleMVP(escenario=base)
        for _ in range(3):m.step()
        self.assertEqual(m.actividad.generadas,84)
        self.assertEqual(m.actividad.completadas,84)

    def test_catalogo_historico_no_reactiva_parcheo_automatico(self):
        casos,_=catalogo(3)
        for orden in ['aleatoria','criticidad']:
            anterior=set()
            for cobertura in [25,50,75,100]:
                caso=next(c for c in casos if c['id']==f'E1-{orden}-{cobertura}')
                m,_=materializar(caso,1000,3)
                protegidos={n for n,p in m.equipos().items() if not p.vulnerabilidades['worm']}
                self.assertFalse(m.defensor.config['activo'])
                self.assertTrue(anterior <= protegidos)
                self.assertEqual(len(protegidos),0)
                self.assertTrue(m.equipos()['ad01'].tiene_infeccion)
                anterior=protegidos

    def test_politicas_conservan_todo_trabajo_sin_infeccion(self):
        casos,_=catalogo(2)
        for id in ['E0-ad','E2','E3-roles','E3-roles-e2']:
            c=deepcopy(next(c for c in casos if c['id']==id))
            for p in c['escenario']['equipos']: p['estado']['infeccion']='LIMPIO'
            m,_=materializar(c,1000,2);m.step();m.step()
            self.assertEqual(m.actividad.completadas,56,id)

    def test_cache_igual_al_evaluador_original(self):
        for nombre in ['E0-ad','E4-d3-c1','E7-PC-S1','E8-combinada']:
            casos,_=catalogo(12);c=next(c for c in casos if c['id']==nombre)
            a=RedSimpleMVP(escenario=c['escenario'],seed=1000,**c['parametros'])
            b=RedSimpleMVP(escenario=c['escenario'],seed=1000,optimizar_red=True,**c['parametros'])
            for _ in range(12):a.step();b.step()
            self.assertEqual(a.historia,b.historia,nombre)
            self.assertEqual(a.eventos,b.eventos,nombre)


if __name__=='__main__':unittest.main()
