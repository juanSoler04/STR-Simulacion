"""Versiones compartidas, lanzamientos y actualizaciones reproducibles."""
import unittest
from source.mvp_ransomworm import RedSimpleMVP


class SistemasOperativosTests(unittest.TestCase):
    def modelo(self, **opciones):
        config = dict(num_nodos=3, prob_defensa_it=0, prob_infeccion=0,
                      prob_vulnerabilidad_so=0, proporcion_actualizacion_automatica=0)
        config.update(opciones)
        return RedSimpleMVP(**config)

    def test_vulnerabilidad_compartida_y_lanzamiento_seguro(self):
        for seed in range(20):
            m = self.modelo(seed=seed, prob_vulnerabilidad_so=1)
            for pc in m.equipos().values():
                pc.version_so = 2
            m.step()
            self.assertTrue(all(pc.vulnerabilidades['worm'] for pc in m.equipos().values()))
            lanzamiento = m.lanzamiento_so_en
            self.assertIn(lanzamiento - m.tick, range(1, 6))
            while m.tick < lanzamiento:
                m.step()
            self.assertEqual(m.ultima_version_so, 3)
            self.assertFalse(m.versiones_so[3]['worm'])
            self.assertTrue(m.versiones_so[2]['worm'])
            self.assertIsNone(m.lanzamiento_so_en)
            self.assertFalse(m.historia[0]['sistemas_operativos']['versiones'][2]['worm'])

    def test_actualizacion_automatica_y_manual(self):
        m = self.modelo(prob_actualizacion=1)
        a, b, c = m.equipos().values()
        for pc in (a, b, c):
            pc.version_so = 1
        a.actualizacion_automatica = True
        c.actualizacion_automatica = True
        c.disponible = False
        m.step()
        self.assertEqual([pc.version_so for pc in (a,b,c)], [2,1,1])
        m.programar(2, 'actualizar', b.pos)
        m.programar(2, 'actualizacion_automatica', a.pos, False)
        m.step()
        self.assertEqual(b.version_so, 2)
        self.assertFalse(a.actualizacion_automatica)

    def test_probabilidad_cero_y_no_cura_infeccion(self):
        m = self.modelo(prob_actualizacion=0, proporcion_actualizacion_automatica=1)
        pc = m.equipos()['computadora1']
        pc.version_so = 1
        m.step()
        self.assertEqual(pc.version_so, 1)
        m.actualizar_so(pc.pos)
        self.assertEqual(pc.version_so, 2)
        self.assertTrue(pc.tiene_infeccion)

    def test_reproducibilidad_y_validacion(self):
        a, b = self.modelo(prob_vulnerabilidad_so=.7), self.modelo(prob_vulnerabilidad_so=.7)
        for _ in range(30):
            a.step(); b.step()
        self.assertEqual(a.historia, b.historia)
        self.assertEqual(a.eventos, b.eventos)
        for clave in ('prob_vulnerabilidad_so', 'prob_actualizacion', 'proporcion_actualizacion_automatica'):
            for valor in (-1, 2, True, float('nan')):
                with self.assertRaises(ValueError):
                    self.modelo(**{clave: valor})
