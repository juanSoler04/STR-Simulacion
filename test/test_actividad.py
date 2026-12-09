from copy import deepcopy
import unittest
from source.escenarios_red import leer_escenario
from source.mvp_ransomworm import RedSimpleMVP


def escenario():
    c = leer_escenario('escenarios/minimos/propagacion_conocida.json')
    for p in c['equipos']:
        p['estado']['infeccion'] = 'LIMPIO'
    c['actividad'] = {'horizonte': 3, 'recursos': [dict(
        id='datos', equipo='computadora3', unidades=100, criticidad=5,
        lectores=['computadora1', 'computadora2'], escritores=['computadora1'])],
        'tareas': [dict(id='lectura', rol='estacion', periodo=1, dependencias=[dict(
            destino='computadora3', servicio='smb', operacion='leer', recurso='datos')])]}
    return c


class ActividadTests(unittest.TestCase):
    def modelo(self, c=None):
        return RedSimpleMVP(escenario=c or escenario(), prob_infeccion=0,
                            prob_defensa_it=0, prob_vulnerabilidad_so=0,
                            proporcion_actualizacion_automatica=0, tiempo_t=1)

    def test_corte_reduce_trabajo_sin_reducir_generacion(self):
        a, b = self.modelo(), self.modelo()
        for n in b.equipos():
            b.programar(1, 'aislar', n)
        for _ in range(3):
            a.step(); b.step()
        x, y = a.actividad.instantanea()['metricas'], b.actividad.instantanea()['metricas']
        self.assertEqual(x['solicitudes_generadas'], y['solicitudes_generadas'])
        self.assertGreater(x['solicitudes_completadas'], 0)
        self.assertEqual(y['solicitudes_completadas'], 0)
        self.assertEqual(y['sanos_aislados_ticks'], 9)
        self.assertFalse(b.hay_actividad_pendiente)

    def test_dano_remoto_no_infecta_servidor_y_no_duplica(self):
        c = escenario(); c['equipos'][0]['estado']['infeccion'] = 'PROPAGANDO'
        m = self.modelo(c); m.step()
        self.assertTrue(m.actividad.recursos['datos']['danado'])
        self.assertEqual(m.equipos()['computadora3'].infeccion, 'LIMPIO')
        self.assertFalse(m.equipos()['computadora3'].cifrado)
        m.step()
        self.assertEqual(m.actividad.instantanea()['metricas']['unidades_danadas_acumuladas'], 100)
        self.assertTrue(any(e.get('motivo') == 'datos_danados' for e in m.eventos))

    def test_sin_escritura_o_con_aislamiento_no_dana_remoto(self):
        for aislado in (False, True):
            c = escenario(); c['equipos'][0]['estado']['infeccion'] = 'PROPAGANDO'
            if not aislado:
                c['actividad']['recursos'][0]['escritores'] = []
            m = self.modelo(c)
            if aislado: m.programar(1, 'aislar', 'computadora1')
            m.step()
            self.assertFalse(m.actividad.recursos['datos']['danado'])

    def test_restaurar_no_borra_acumulado_ni_limpia(self):
        c = escenario(); c['equipos'][0]['estado']['infeccion'] = 'PROPAGANDO'
        m = self.modelo(c); m.step()
        m.programar(2, 'limpiar', 'computadora1')
        m.programar(2, 'restaurar', 'computadora3'); m.step()
        r = m.actividad.recursos['datos']
        self.assertFalse(r['danado']); self.assertTrue(r['danado_alguna_vez'])
        self.assertEqual(m.actividad.instantanea()['metricas']['comprometidos_acumulados'], 1)

    def test_validacion_y_migracion(self):
        c = escenario(); c['actividad']['recursos'][0]['escritores'] = ['fantasma']
        with self.assertRaises(ValueError): self.modelo(c)
        m = RedSimpleMVP(prob_defensa_it=0)
        self.assertIsNone(m.actividad.instantanea()['metricas']['fraccion_trabajo'])
        self.assertEqual(m.G.graph['escenario']['version'], 6)

    def test_dano_local_continua_aislado_y_reconexion_recupera_trabajo(self):
        c = escenario()
        c['equipos'][0]['estado']['infeccion'] = 'PROPAGANDO'
        c['actividad']['recursos'].append(dict(id='local', equipo='computadora1',
            unidades=10, criticidad=1, lectores=[], escritores=[]))
        m = self.modelo(c); m.programar(1, 'aislar', 'computadora1'); m.step()
        self.assertTrue(m.actividad.recursos['local']['danado'])
        sano = self.modelo(); sano.programar(1, 'aislar', 'computadora1')
        sano.programar(2, 'reconectar', 'computadora1'); sano.step(); sano.step()
        solicitudes = [e for e in sano.eventos if e['tipo'] == 'solicitud' and e['origen'] == 'computadora1']
        self.assertFalse(solicitudes[0]['exito']); self.assertTrue(solicitudes[1]['exito'])

    def test_reproducible_e_historia_independiente(self):
        a, b = self.modelo(), self.modelo()
        inicial = deepcopy(a.historia[0])
        for _ in range(3): a.step(); b.step()
        self.assertEqual(a.historia, b.historia)
        self.assertEqual(a.eventos, b.eventos)
        self.assertEqual(a.historia[0], inicial)

    def test_corte_fisico_y_permiso_datos(self):
        m = self.modelo()
        for _, _, datos in m.G.edges(data=True): datos['activo'] = False
        m.step()
        self.assertEqual(m.actividad.completadas, 0)
        self.assertEqual(m.actividad.generadas, 3)
        c = escenario(); c['actividad']['recursos'][0]['lectores'] = []
        m = self.modelo(c); m.step()
        self.assertEqual(m.actividad.completadas, 0)
        self.assertTrue(any(e.get('motivo') == 'permiso_datos_denegado' for e in m.eventos))


if __name__ == '__main__': unittest.main()
