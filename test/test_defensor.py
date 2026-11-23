"""Controles causales de observacion, presupuesto, intervenciones y recuperacion."""
from copy import deepcopy
import unittest
from unittest.mock import patch
from escenarios_red import leer_escenario
from mvp_ransomworm import RedSimpleMVP
from defensor import proyectar_contactos
from politicas_red import politica_perfil


def modelo(**defensa):
    c = leer_escenario('escenarios/minimos/propagacion_conocida.json')
    c['defensa'].update(dict(prob_observacion=1, umbral=1, capacidad=1,
                             horizonte=8, espera=4))
    c['defensa'].update(defensa)
    return RedSimpleMVP(escenario=c, defensa=c['defensa'], prob_infeccion=0, tiempo_t=20)


def contacto(t, origen, destino='10.0.0.99'):
    return dict(tick=t, origen=origen, destino=destino, servicio='smb')


class DefensorTests(unittest.TestCase):
    def test_frontera_descarta_verdad_y_contexto(self):
        a = dict(tick=1, tipo='intento', origen='a', direccion='x', servicio='smb',
                 exito=True, elegible=True, motivo='exito', contexto='ataque')
        b = {**a, 'exito': False, 'elegible': False, 'motivo': 'no_vulnerable', 'contexto': 'legitimo'}
        self.assertEqual(proyectar_contactos([a]), proyectar_contactos([b]))
        self.assertEqual(proyectar_contactos([dict(tick=1, tipo='compromiso', equipo='a')]), [])

    def test_capacidad_cola_y_demora(self):
        m = modelo(); d = m.defensor
        observaciones = [contacto(1, n) for n in m.equipos()]
        d.observar(1, observaciones); d.atender(1)
        d.atender(1)  # una segunda llamada no renueva el presupuesto del tick
        self.assertEqual(len(d.cola), 2)
        self.assertEqual(len(d.bloqueos), 1)
        self.assertEqual(d.bloqueos[0]['inicio'], 2)
        d.atender(2)
        self.assertEqual(len(d.cola), 1)
        self.assertEqual(len([e for e in m.eventos if e['tipo'] == 'atencion' and e['tick'] == 2]), 1)

    def test_cobertura_omisiones_y_capacidad_cero(self):
        for cambios in [dict(cobertura=0), dict(prob_observacion=0), dict(activo=False)]:
            m = modelo(**cambios); m.step()
            self.assertEqual(m.defensor.alertas, [])
            self.assertGreater(m.historia[-1]['auditoria_defensa']['comprometidos_sin_alerta'], 0)
        m = modelo(capacidad=0); m.step()
        self.assertTrue(m.defensor.cola); self.assertFalse(m.defensor.bloqueos)

    def test_ventana_distintos_y_espera(self):
        m = modelo(umbral=2, ventana=2); d = m.defensor; n = 'computadora1'
        d.observar(1, [contacto(1, n)] * 4)
        self.assertFalse(d.alertas)
        d.observar(3, [contacto(3, n, 'otro')])
        self.assertFalse(d.alertas)  # la primera direccion ya expiro
        d.observar(4, [contacto(4, n, 'tercero')]); d.atender(4)
        self.assertEqual(len(d.alertas), 1)
        d.observar(5, [contacto(5, n, 'cuarto')])
        self.assertEqual(len(d.alertas), 1)

    def test_intervenciones_y_reapertura_sin_alterar_red(self):
        for tipo in ['pc', 'puerto', 'segmento', 'switch']:
            with self.subTest(tipo=tipo):
                m = modelo(respuesta=tipo, prob_observacion=0, falsas_alertas=0)
                d = m.defensor; n = 'computadora1'
                objetivo = m.equipos()[n].vlan if tipo == 'segmento' else d.switch_de(n) if tipo == 'switch' else n
                fisica = deepcopy([(a, b, v) for a, b, v in m.G.edges(data=True)])
                ips = {n: p.ip for n, p in m.equipos().items()}
                d._alertar(1, tipo, objetivo, n, 'control'); d.atender(1)
                b = d.bloqueos[0]
                m.step()
                self.assertTrue(m.consultar_contacto(n, 'computadora2', 'smb').permitido)
                m.step()
                self.assertFalse(m.consultar_contacto(n, 'computadora2', 'smb').permitido)
                self.assertFalse(m.consultar_contacto('computadora2', n, 'smb').permitido)
                while m.tick < b['fin']: m.step()
                self.assertTrue(m.consultar_contacto(n, 'computadora2', 'smb').permitido)
                self.assertEqual(ips, {n: p.ip for n, p in m.equipos().items()})
                self.assertEqual(fisica, [(a, b, v) for a, b, v in m.G.edges(data=True)])

    def test_s1_corta_switch_y_afecta_sanos(self):
        m = modelo(s1=True, umbral=99, umbral_switch=2)
        m.step()
        self.assertEqual(m.defensor.alertas[0]['causa'], 'umbral_switch')
        m.step()
        self.assertFalse(m.consultar_contacto('computadora2', 'computadora3', 'smb').permitido)
        self.assertEqual(m.historia[-1]['auditoria_defensa']['sanos_afectados_ticks'], 2)

    def test_prioridades_con_misma_capacidad_y_observaciones(self):
        ordenes = {}
        for prioridad in ['fifo', 'criticidad', 'conectividad', 'combinada']:
            m = modelo(prioridad=prioridad, criticidades=[dict(equipo='computadora3', criticidad=5)])
            d = m.defensor
            ref = deepcopy(d.conectividad)
            d.observar(1, [contacto(1, n) for n in m.equipos()]); d.atender(1)
            ordenes[prioridad] = d.bloqueos[0]['objetivo']
            self.assertEqual(len(d.bloqueos), 1)
            m.step(); m.step()
            self.assertEqual(d.conectividad, ref)
        self.assertEqual(ordenes['fifo'], 'computadora1')
        self.assertEqual(ordenes['criticidad'], 'computadora3')
        self.assertEqual(ordenes['combinada'], 'computadora3')

    def test_ruido_sano_y_telemetria_legitima_generan_falsas_alertas(self):
        c = leer_escenario('escenarios/empresa_actividad.json')
        for p in c['equipos']: p['estado']['infeccion'] = 'LIMPIO'
        m = RedSimpleMVP(escenario=c, defensa=dict(prob_observacion=1, umbral=2), prob_infeccion=0)
        m.step()
        self.assertTrue(m.defensor.alertas)
        self.assertGreater(m.historia[-1]['auditoria_defensa']['alertas_falsas'], 0)
        n = modelo(falsas_alertas=1, prob_observacion=0); n.step()
        self.assertEqual(len(n.defensor.alertas), 3)

    def test_campanas_anidadas_no_limpian_y_son_temporizadas(self):
        m = modelo(parcheo_inicial=.5, campanas=[dict(id='total', tick=2, cobertura=1)])
        orden = m.defensor.orden_parcheo
        self.assertEqual(len(orden), 2)
        self.assertFalse(m.equipos()[orden[0]].vulnerabilidades['worm'])
        self.assertTrue(m.equipos()[orden[1]].vulnerabilidades['worm'])
        m.step(); m.step()
        self.assertTrue(all(not m.equipos()[n].vulnerabilidades['worm'] for n in orden))
        self.assertTrue(m.equipos()['computadora1'].tiene_infeccion)

    def test_limpieza_restauracion_parcheo_plazos_separados(self):
        m = modelo(limpiar=True, restaurar=True, parchear=True)
        m.step(); m.step()
        pc = m.equipos()['computadora1']
        self.assertTrue(pc.aislado); self.assertTrue(pc.tiene_infeccion)
        m.step()
        self.assertFalse(pc.tiene_infeccion); self.assertTrue(pc.aislado)
        self.assertFalse(pc.vulnerabilidades['worm'])
        self.assertTrue(any(e['accion'] == 'restaurar' and e['tick'] == 4 for e in m.programados))
        m.step()
        self.assertTrue(any(e['tipo'] == 'programado' and e['accion'] == 'restaurar' for e in m.eventos))

    def test_reproducible_y_validacion_antes_de_agentes(self):
        a, b = modelo(), modelo()
        for _ in range(8): a.step(); b.step()
        self.assertEqual(a.historia, b.historia)
        self.assertEqual(a.eventos, b.eventos)
        for cambios in [dict(capacidad=-1), dict(cobertura=True), dict(intervenciones=[]),
                        dict(criticidades=[dict(equipo='fantasma', criticidad=1)])]:
            with patch('topologia.ComputadoraAgent') as agente:
                with self.assertRaises(ValueError): modelo(**cambios)
                agente.assert_not_called()

    def test_conectividad_logica_distingue_grado_fisico_uno(self):
        c = leer_escenario('escenarios/minimos/propagacion_conocida.json')
        c['equipos'][2]['rol'] = 'servidor_archivos'
        c['politica'] = politica_perfil('restringir_estaciones')
        m = RedSimpleMVP(escenario=c, defensa=dict(prioridad='conectividad', prob_observacion=1))
        self.assertEqual({m.G.degree(n) for n in m.equipos()}, {1})
        self.assertGreater(m.defensor.conectividad['computadora3'], m.defensor.conectividad['computadora1'])
        m.defensor.observar(1, [contacto(1, n) for n in m.equipos()]); m.defensor.atender(1)
        self.assertEqual(m.defensor.bloqueos[0]['objetivo'], 'computadora3')

    def test_demora_tres_no_cancela_contactos_previos(self):
        m = modelo(intervenciones=[dict(tipo=t, demora=3, duracion=2)
                                  for t in ['pc','puerto','segmento','switch']])
        for _ in range(3):
            m.step()
            self.assertFalse(m.equipos()['computadora1'].aislado)
        m.step()
        self.assertTrue(m.equipos()['computadora1'].aislado)
        atencion = next(e for e in m.eventos if e['tipo'] == 'atencion')
        self.assertEqual((atencion['tick'],atencion['inicio']), (3,4))

    def test_misma_telemetria_no_depende_de_infeccion_oculta(self):
        a, b = modelo(), modelo()
        b.equipos()['computadora2'].infeccion = 'PROPAGANDO'
        eventos = [contacto(1,n) for n in a.equipos()]
        for m in (a,b): m.defensor.observar(1,eventos); m.defensor.atender(1)
        self.assertEqual(a.defensor.alertas,b.defensor.alertas)
        self.assertEqual(a.defensor.cola,b.defensor.cola)
        self.assertEqual(a.defensor.bloqueos,b.defensor.bloqueos)

    def test_reapertura_no_desactiva_aislamiento_manual(self):
        m = modelo(prob_observacion=0)
        d = m.defensor
        d._alertar(1,'pc','computadora1','computadora1','control'); d.atender(1)
        fin = d.bloqueos[0]['fin']
        m.programar(3,'aislar','computadora1')
        while m.tick < fin: m.step()
        self.assertTrue(m.equipos()['computadora1'].aislado)


if __name__ == '__main__': unittest.main()
