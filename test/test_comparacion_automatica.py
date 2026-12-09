from copy import deepcopy
import tempfile
from pathlib import Path
import unittest

from source.comparacion_automatica import preparar_casos, ejecutar_prueba, resumir, ejecutar
from source.experimentos import materializar


class ComparacionAutomaticaTests(unittest.TestCase):
    def test_cobertura_exacta_comun_anidada_y_reproducible(self):
        casos = preparar_casos([0,25,50,100], 2, cantidad_pcs=8)
        conjuntos = {}
        for p in casos:
            m, _ = materializar(p['caso'], 42, 2)
            conjunto = {n for n, pc in m.equipos().items() if pc.actualizacion_automatica}
            self.assertEqual(len(conjunto), round(p['porcentaje_auto']*8/100))
            if p['porcentaje_auto'] in conjuntos:
                self.assertEqual(conjunto, conjuntos[p['porcentaje_auto']])
            conjuntos[p['porcentaje_auto']] = conjunto
        self.assertTrue(conjuntos[0]<conjuntos[25]<conjuntos[50]<conjuntos[100])
        iniciales = [p['caso']['escenario']['equipos'][0]['estado'] for p in casos]
        self.assertTrue(all(e==iniciales[0] for e in iniciales))

    def test_tasa_y_probabilidad_de_actualizar_son_independientes(self):
        casos = preparar_casos([0,100], 2, dict(proporcion_desactualizadas=1,
                                prob_actualizacion=1, prob_vulnerabilidad_so=0), cantidad_pcs=8)
        control = ejecutar_prueba(casos[0],42,2)
        automatica = ejecutar_prueba(casos[3],42,2)
        self.assertEqual(control['serie'][0], automatica['serie'][0])
        self.assertEqual(control['serie'][1]['actualizadas'],0)
        self.assertEqual(automatica['serie'][1]['actualizadas'],8)
        self.assertEqual(automatica['resumen']['comprometidas_finales'],1)
        repetida = ejecutar_prueba(casos[3],42,2)
        self.assertEqual(automatica,repetida)

    def test_tiempos_censurados_y_diferencia_pareada(self):
        casos = preparar_casos([0,100], 2, dict(prob_infeccion=0,prob_vulnerabilidad_so=0), cantidad_pcs=8)
        resultados=[ejecutar_prueba(p,42,2) for p in casos]
        for r in resumir(resultados):
            self.assertIsNone(r['t50_mediana_condicional'])
            self.assertEqual(r['t50_alcanzan'],0)
            self.assertEqual(r['diferencia_vs_control_media'],0)
            self.assertIsNone(r['diferencia_vs_control_error_estandar'])

    def test_exportacion_y_validacion(self):
        with tempfile.TemporaryDirectory() as t:
            salida=Path(t)/'prueba'
            resumen=ejecutar(dict(niveles=[0,100],replicas=1,horizonte=1,cantidad_pcs=8),salida)
            self.assertEqual(len(resumen),6)
            for nombre in ('resumen.csv','corridas.csv','configuracion.json','series.json',
                           'comparacion.png','lectura.txt','progreso.json'):
                self.assertTrue((salida/nombre).exists())
        for niveles in ([],[0,0],[-1],[101],[float('nan')],[True]):
            with self.assertRaises(ValueError): preparar_casos(niveles,2,cantidad_pcs=8)
