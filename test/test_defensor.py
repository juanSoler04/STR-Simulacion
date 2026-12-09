"""La defensa autom?tica queda deshabilitada incluso con configuraci?n heredada."""
from copy import deepcopy
import unittest
from source.mvp_ransomworm import RedSimpleMVP
from source.escenarios_red import leer_escenario
from test.ayudas import contactos_conocidos


class DefensorTests(unittest.TestCase):
    def modelo(self):
        c=leer_escenario('escenarios/minimos/propagacion_conocida.json')
        c['propagacion'].update(contactos_conocidos(c))
        c['defensa'].update(activo=True,s1=True,cobertura=1,prob_observacion=1,
            falsas_alertas=1,capacidad=10,parcheo_inicial=1,limpiar=True,
            restaurar=True,parchear=True,campanas=[dict(id='forzada',tick=1,cobertura=1)])
        antes=deepcopy(c)
        m=RedSimpleMVP(escenario=c,prob_defensa_it=1,defensa=c['defensa'],tiempo_t=20,prob_infeccion=1)
        self.assertEqual(c,antes)
        return m

    def test_ignora_toda_activacion_automatica(self):
        m=self.modelo()
        self.assertFalse(m.defensor.config['activo'])
        self.assertEqual(m.defensor.config['parcheo_inicial'],0)
        self.assertEqual(m.defensor.config['campanas'],[])
        for _ in range(6):m.step()
        prohibidos={'alerta','atencion','campana_parcheo','inicio_intervencion','fin_intervencion'}
        self.assertFalse(any(e['tipo'] in prohibidos for e in m.eventos))
        self.assertFalse(m.programados)
        self.assertTrue(all(not p.aislado for p in m.equipos().values()))
        self.assertEqual(sum(p.tiene_infeccion for p in m.equipos().values()),3)

    def test_configuracion_mutada_tampoco_reactiva_agente(self):
        m=self.modelo();d=m.defensor
        d.config.update(activo=True,s1=True,capacidad=10,prob_observacion=1,
            falsas_alertas=1,parcheo_inicial=1,campanas=[dict(id='otra',tick=1,cobertura=1)])
        d.observar(1,[dict(tick=1,origen='computadora1',destino='192.168.1.3',servicio='smb')])
        d.atender(1);d.antes_tick(1);m.step()
        self.assertEqual(d.alertas,[])
        self.assertEqual(d.bloqueos,[])
        self.assertFalse(any(e['tipo']=='campana_parcheo' for e in m.eventos))
        self.assertFalse(d.pendiente)

    def test_no_modifica_topologia_ni_estado_de_actualizacion(self):
        m=self.modelo()
        estados={n:p.actualizada for n,p in m.equipos().items()}
        enlaces=list(m.G.edges(data=True))
        for _ in range(5):m.step()
        self.assertEqual(estados,{n:p.actualizada for n,p in m.equipos().items()})
        self.assertEqual(enlaces,list(m.G.edges(data=True)))
        self.assertEqual(m.defensor.memoria,[])
        self.assertEqual(m.defensor.cubiertos,set())

    def test_eventos_manuales_no_son_respuesta_automatica(self):
        m=self.modelo()
        m.programar(1,'aislar','computadora1');m.step()
        self.assertTrue(m.equipos()['computadora1'].aislado)
        m.programar(2,'reconectar','computadora1');m.step()
        self.assertFalse(m.equipos()['computadora1'].aislado)
