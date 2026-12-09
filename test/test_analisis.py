import unittest
from copy import deepcopy
from source.analisis_experimental import describir, diferencia_pareada, supervivencia, wilson
from herramientas.sensibilidad_paso10 import diseno
from source.experimentos import materializar
from source.mvp_ransomworm import RedSimpleMVP
import tempfile
from pathlib import Path
from source.diseno_experimental import catalogo
from herramientas.analizar_paso10 import factorial, PRINCIPALES


class AnalisisTests(unittest.TestCase):
    def test_wilson_no_pierde_incertidumbre_en_extremos(self):
        lo,hi=wilson(0,30)
        self.assertAlmostEqual(lo,0.)
        self.assertAlmostEqual(hi,.113513393,places=7)
        a,b=wilson(30,30)
        self.assertAlmostEqual(a,1-hi);self.assertAlmostEqual(b,1.)

    def test_diferencias_por_semilla_y_no_por_orden(self):
        r=diferencia_pareada({2:4,1:1,3:7},{1:2,3:8,2:5})
        self.assertEqual(r['diferencia'],1.)
        with self.assertRaises(ValueError):diferencia_pareada({1:2,2:3},{2:2,3:3})
        r=diferencia_pareada({i:0 for i in range(30)},{i:0 for i in range(30)},True)
        self.assertLess(r['inferior'],0);self.assertGreater(r['superior'],0)

    def test_censura_no_es_un_evento_en_horizonte(self):
        r=supervivencia([2,None,None,4],10)
        self.assertEqual(r['censurados'],2)
        self.assertEqual(r['mediana_km'],4)
        self.assertEqual(r['tabla'][-1]['eventos'],0)
        self.assertEqual(r['tabla'][-1]['supervivencia'],.5)
        self.assertIsNone(supervivencia([None,None],10)['mediana_km'])
        self.assertEqual(supervivencia([2,2],10)['mediana_km'],2)
        self.assertEqual(supervivencia([0,0],10)['tabla'][-1]['supervivencia'],0.)
        self.assertEqual(describir([0,2,4])['mediana'],2)

    def test_diseno_y_carga_legitima_topologia_agregada(self):
        spec,factores=diseno()
        self.assertEqual(len(spec['casos'])*len(spec['semillas']),440)
        self.assertEqual(len({c['id'] for c in spec['casos']}),22)
        for nombre in ['S1-cadena','S1-agregada']:
            c=deepcopy(next(c for c in spec['casos'] if c['id']==nombre))
            for p in c['escenario']['equipos']:p['estado']['infeccion']='LIMPIO'
            c['escenario']['defensa']['activo']=False
            m,_=materializar(c,20000,2)
            m.step();m.step()
            self.assertEqual(m.actividad.completadas,56)

    def test_si_dos_hosts_extremos(self):
        for p in [0,1]:
            m=RedSimpleMVP(num_nodos=2,proporcion_actualizacion_automatica=0,prob_vulnerabilidad_so=0,prob_infeccion=p,tiempo_t=100,prob_defensa_it=0,
                propagacion=dict(presupuesto_descubrimiento=1,presupuesto_intentos=1,
                    redes_descubrimiento=['192.168.1.3/32'],conocimiento_inicial=[]))
            for _ in range(5):m.step()
            self.assertEqual(m.equipos()['computadora2'].comprometido_en,2 if p else None)

    def test_factorial_recupera_interaccion_conocida_sin_duplicar_celdas(self):
        _,filas=catalogo()
        grupos={}
        for f in filas:
            if f['experimento']!='E5' or 'factores' not in f:continue
            p,e,r=f['factores'];y=10+2*p+3*e+5*r+7*p*e
            grupos[('final',f['caso'])]=[dict(semilla=s,resumen=dict.fromkeys(PRINCIPALES,y+s/100000))
                                       for s in range(10000,10030)]
        with tempfile.TemporaryDirectory() as tmp:
            efectos=factorial(grupos,Path(tmp))
        valores={f['efecto']:f['diferencia'] for f in efectos if f['metrica']=='fraccion_comprometida'}
        self.assertAlmostEqual(valores['parcheo'],5.5)
        self.assertAlmostEqual(valores['parcheo:e2'],7.)
        self.assertAlmostEqual(valores['parcheo:e2:respuesta'],0.)


if __name__=='__main__':unittest.main()
