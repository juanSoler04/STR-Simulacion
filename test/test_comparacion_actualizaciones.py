from copy import deepcopy
import unittest
from herramientas.comparar_actualizaciones import preparar_casos, ejecutar_prueba, estadisticas
from source.experimentos import materializar


class ComparacionActualizacionesTests(unittest.TestCase):
    def test_porcentajes_exactos_y_parches_anidados_entre_topologias(self):
        por_nivel={}
        for prueba in preparar_casos(10):
            c=prueba['caso']['escenario']
            actualizadas={p['id'] for p in c['equipos'] if not p['estado']['vulnerable']}
            self.assertEqual(len(actualizadas),prueba['porcentaje'])
            self.assertNotIn('pc01',actualizadas)
            if prueba['porcentaje'] in por_nivel:self.assertEqual(actualizadas,por_nivel[prueba['porcentaje']])
            por_nivel[prueba['porcentaje']]=actualizadas
        self.assertTrue(por_nivel[15]<por_nivel[30]<por_nivel[45])

    def test_continuacion_constante_coincide_con_motor_completo(self):
        prueba=deepcopy(preparar_casos(24)[0])
        prueba['caso']['parametros']['prob_infeccion']=0
        resultado=ejecutar_prueba(dict(**prueba,semilla=42,horizonte=24))
        self.assertEqual(resultado['resumen']['continuacion_constante_desde'],20)
        m,_=materializar(prueba['caso'],42,24)
        c=[len(m.actividad.comprometidos)]
        for _ in range(24):m.step();c.append(len(m.actividad.comprometidos))
        self.assertEqual(c,resultado['comprometidos_por_tick'])
        self.assertIsNone(resultado['resumen']['t50'])

    def test_no_convertir_tiempos_no_alcanzados_en_cero(self):
        filas=[dict(resumen=dict(porcentaje_actualizadas=15,redes=1,t25=t,t50=None,
                 t_todas_susceptibles=None,t100=None,comprometidas_finales=c,pico_nuevos=1))
                 for t,c in [(10,25),(None,2)]]
        r=estadisticas(filas)[0]
        self.assertEqual(r['t25_mediana_condicional'],10)
        self.assertEqual(r['t25_alcanzan'],1)
        self.assertEqual(r['t25_censurados'],1)
        self.assertIsNone(r['t50_mediana_condicional'])

    def test_indice_de_resolucion_no_cambia_eventos(self):
        c=deepcopy(preparar_casos(4)[0]['caso'])
        c['escenario']['propagacion'].update(presupuesto_descubrimiento=100,presupuesto_intentos=100,
            redes_descubrimiento=[p['interfaces'][0]['ip'].split('/')[0]+'/32' for p in c['escenario']['equipos']])
        a,_=materializar(c,42,4,optimizar_red=False)
        b,_=materializar(c,42,4,optimizar_red=True)
        for _ in range(4):a.step();b.step()
        self.assertEqual(a.historia,b.historia)
        self.assertEqual(a.eventos,b.eventos)
