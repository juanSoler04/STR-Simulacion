import unittest

from source.metricas import metricas_velocidad


class VelocidadTests(unittest.TestCase):
    def datos(self, acumulados):
        config={'equipos':[{'id':'srv','rol':'servidor_archivos'}]}
        historia=[{'tick':t,'equipos':{'srv':{'comprometido_en':2 if t>=2 else None},
                    **{str(i):{} for i in range(7)}},
                   'actividad':{'recursos':{'datos':{'equipo':'srv','criticidad':4}}}}
                  for t in range(len(acumulados))]
        serie=[{'tick':t,'comprometidos_acumulados':n} for t,n in enumerate(acumulados)]
        return config,historia,serie

    def test_cruces_exactos_y_servidor(self):
        r=metricas_velocidad(*self.datos([1,2,4,4]))
        self.assertEqual(r['tick_25_por_ciento'],1)
        self.assertEqual(r['tick_50_por_ciento'],2)
        self.assertEqual(r['tick_primer_servidor_critico'],2)
        self.assertEqual(r['pico_nuevos_compromisos'],2)
        self.assertFalse(r['censurado_50_por_ciento'])

    def test_censura_y_sin_objetivos(self):
        datos=self.datos([1,1])
        r=metricas_velocidad(*datos)
        self.assertIsNone(r['tick_25_por_ciento'])
        self.assertTrue(r['censurado_25_por_ciento'])
        self.assertTrue(r['censurado_primer_servidor_critico'])
        datos[0]['equipos'][0]['rol']='estacion'
        r=metricas_velocidad(*datos)
        self.assertIsNone(r['censurado_primer_servidor_critico'])

    def test_inicial_y_redondeo(self):
        datos=self.datos([4])
        datos[1][0]['equipos']['srv']['comprometido_en']=0
        r=metricas_velocidad(*datos)
        self.assertEqual(r['tick_50_por_ciento'],0)
        self.assertEqual(r['tick_primer_servidor_critico'],0)
        self.assertEqual(r['pico_nuevos_compromisos'],0)
        datos[1][0]['equipos']['extra']={}
        datos[2][0]['comprometidos_acumulados']=2
        self.assertIsNone(metricas_velocidad(*datos)['tick_25_por_ciento'])
