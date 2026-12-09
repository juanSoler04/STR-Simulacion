"""Reglas de inicio dirigidas, firewall, servicios y consulta compartida."""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import unittest
from unittest.mock import patch

from source.escenarios_red import leer_escenario
from source.mvp_ransomworm import RedSimpleMVP
from source.politicas_red import PERFILES, politica_perfil
from test.ayudas import contactos_conocidos

RAIZ = Path(__file__).resolve().parents[1]
MINIMO = RAIZ / 'escenarios/minimos/servicios_smb.json'
EMPRESA = RAIZ / 'escenarios/empresa_servicios.json'
A, B, S = 'computadora1', 'computadora2', 'computadora3'


class PoliticasTests(unittest.TestCase):
    def config(self):
        return leer_escenario(MINIMO)

    def modelo(self, perfil=None, **kwargs):
        return RedSimpleMVP(escenario=MINIMO, perfil=perfil, prob_defensa_it=0,
                            propagacion=contactos_conocidos(MINIMO), **kwargs)

    def test_aceptacion_bloquea_smb_entre_estaciones_y_conserva_servidor(self):
        m = self.modelo(prob_infeccion=1)
        self.assertTrue(m.consultar_red(A, B).permitido)
        self.assertTrue(m.consultar_red(A, S).permitido)
        bloqueado = m.consultar_contacto(A, B, 'smb')
        self.assertFalse(bloqueado.permitido)
        self.assertEqual((bloqueado.motivo, bloqueado.regla), ('regla_denegada', 'bloquear-smb-estaciones'))
        self.assertTrue(m.evaluar_solicitud(A, S, 'smb').permitido)
        m.step()
        self.assertEqual(m.equipos()[S].infeccion, 'LIMPIO')
        m.step()
        self.assertEqual(m.equipos()[B].infeccion, 'LIMPIO')
        self.assertEqual(m.equipos()[S].infeccion, 'LATENTE')
        contacto = next(e for e in m.eventos if e['tipo'] == 'descubrimiento' and e['destino'] == B)
        self.assertNotIn(m.equipos()[B].ip,m.propagador.conocidos[A])
        self.assertEqual(contacto['motivo'], bloqueado.motivo)
        self.assertTrue(m.G.edges['switch1', B]['activo'])

    def test_contexto_no_elude_politica_y_solicitud_usa_misma_consulta(self):
        m = self.modelo()
        legitimo = m.evaluar_solicitud(A, B, 'smb')
        ataque = m.consultar_contacto(A, B, 'smb', contexto='ataque')
        a, b = asdict(legitimo), asdict(ataque)
        a.pop('contexto'); b.pop('contexto')
        self.assertEqual(a, b)
        self.assertEqual(m.eventos[-1]['tipo'], 'evaluacion_solicitud')
        with self.assertRaises(ValueError):
            m.consultar_contacto(A, B, 'smb', contexto='respuesta')

    def test_inicio_dirigido_y_retorno_de_misma_solicitud(self):
        x = self.config()
        x['politica'] = dict(predeterminada='denegar', reglas=[dict(
            id='solo-a-b', accion='permitir', origen=dict(equipos=[A]),
            destino=dict(equipos=[B]), servicios=['smb'])])
        for i, direccion, remoto in [(0, 'salida', B), (1, 'entrada', A)]:
            x['equipos'][i]['firewall'] = dict(predeterminada='denegar', reglas=[dict(
                id='solo-sesion-a-b', accion='permitir', direccion=direccion,
                remoto=dict(equipos=[remoto]), servicios=['smb'])])
        m = RedSimpleMVP(escenario=x)
        ida = m.consultar_contacto(A, B, 'smb')
        self.assertTrue(ida.permitido)
        self.assertEqual(ida.vuelta, tuple(reversed(ida.ida)))
        self.assertFalse(m.consultar_contacto(B, A, 'smb').permitido)
        self.assertEqual(m.consultar_contacto(A, S, 'smb').regla, 'predeterminada')

    def test_primera_regla_coincidente_prevalece_y_selectores_se_combinan(self):
        x = self.config()
        permitir = dict(id='excepcion', accion='permitir',
            origen=dict(equipos=[A], roles=['estacion'], departamentos=['demo'], vlans=[1]),
            destino=dict(equipos=[B]), servicios=['smb'], departamentos_distintos=False)
        denegar = dict(id='resto', accion='denegar', origen={}, destino={})
        x['politica'] = dict(predeterminada='permitir', reglas=[permitir, denegar])
        m = RedSimpleMVP(escenario=x)
        self.assertEqual(m.consultar_contacto(A, B, 'smb').regla, 'excepcion')
        self.assertFalse(m.consultar_contacto(S, B, 'smb').permitido)
        x['politica']['reglas'].reverse()
        self.assertEqual(RedSimpleMVP(escenario=x).consultar_contacto(A, B, 'smb').regla, 'resto')

    def test_servicio_cerrado_no_es_ruta_o_regla_denegada(self):
        m = self.modelo(perfil='permisivo')
        self.assertEqual(m.consultar_contacto(A, B, 'dominio').motivo, 'servicio_cerrado')
        self.assertEqual(m.consultar_contacto(A, B, 'inexistente').motivo, 'servicio_desconocido')
        otro = RedSimpleMVP(escenario=RAIZ / 'escenarios/minimos/sin_ruta.json')
        self.assertEqual(otro.consultar_contacto('pc-a', 'pc-b', 'smb').motivo, 'sin_ruta')
        otro = RedSimpleMVP(escenario=RAIZ / 'escenarios/minimos/sin_retorno.json')
        self.assertEqual(otro.consultar_contacto('pc-a', 'pc-b', 'smb').motivo, 'retorno_sin_ruta')

    def test_firewall_de_salida_y_entrada_no_es_sobrepasado_por_perfil(self):
        for i, direccion in [(0, 'salida'), (1, 'entrada')]:
            x = self.config()
            x['equipos'][i]['firewall'] = dict(predeterminada='permitir', reglas=[dict(
                id='host-deniega', accion='denegar', direccion=direccion, remoto={}, servicios=['smb'])])
            m = RedSimpleMVP(escenario=x, perfil='permisivo')
            resultado = m.consultar_contacto(A, B, 'smb')
            self.assertEqual((resultado.motivo, resultado.regla), ('firewall_' + direccion, 'host-deniega'))
            self.assertTrue(m.consultar_red(A, B).permitido)

    def test_estado_tiene_precedencia_sobre_red_y_politica(self):
        for nombre, campo, valor, motivo in [(A, 'disponible', False, 'origen_indisponible'),
                (B, 'aislado', True, 'destino_aislado'), (B, 'cifrado', True, 'destino_cifrado')]:
            m = self.modelo()
            setattr(m.equipos()[nombre], campo, valor)
            self.assertEqual(m.consultar_contacto(A, B, 'smb').motivo, motivo)
        m = self.modelo()
        m.G.nodes[B]['activo'] = False
        self.assertEqual(m.consultar_contacto(A, B, 'smb').motivo, 'destino_inactivo')

    def test_cifrado_persistente_no_elude_disponibilidad_o_aislamiento(self):
        m = self.modelo(perfil='permisivo', propaga_cifrado=True)
        m.equipos()[A].cifrado = True
        self.assertFalse(m.consultar_contacto(A, B, 'smb').permitido)
        self.assertTrue(m.consultar_contacto(A, B, 'smb', contexto='ataque').permitido)
        m.equipos()[A].aislado = True
        self.assertFalse(m.consultar_contacto(A, B, 'smb', contexto='ataque').permitido)

    def test_perfiles_empresariales_separan_y_preservan_excepciones(self):
        for perfil in PERFILES:
            m = RedSimpleMVP(escenario=EMPRESA, perfil=perfil)
            with self.subTest(perfil=perfil):
                entre = m.consultar_contacto('ad01', 'op01', 'smb')
                self.assertEqual(entre.permitido, perfil == 'permisivo')
                if perfil != 'separar_departamentos':
                    self.assertTrue(m.consultar_contacto('ad01', 'archivos01', 'smb').permitido)
                    self.assertTrue(m.consultar_contacto('ad01', 'dominio01', 'dominio').permitido)
                    self.assertTrue(m.consultar_contacto('admin01', 'op01', 'administracion').permitido)
        m = RedSimpleMVP(escenario=EMPRESA, perfil='empresa')
        self.assertFalse(m.consultar_contacto('ad01', 'op01', 'administracion').permitido)
        self.assertFalse(m.consultar_contacto('dominio01', 'archivos01', 'smb').permitido)

    def test_reglas_permisivas_no_crean_rutas_ni_abren_servicios(self):
        m = RedSimpleMVP(escenario=RAIZ / 'escenarios/minimos/sin_ruta.json', perfil='permisivo')
        self.assertFalse(m.consultar_contacto('pc-a', 'pc-b', 'smb').permitido)
        m = self.modelo(perfil='empresa')
        self.assertEqual(m.consultar_contacto(A, S, 'dominio').motivo, 'regla_denegada')
        m = RedSimpleMVP(escenario=EMPRESA, perfil='permisivo')
        self.assertEqual(m.consultar_contacto('ad01', 'dominio01', 'smb').motivo, 'servicio_cerrado')

    def test_permitir_contacto_no_garantiza_exito_de_compromiso(self):
        m = self.modelo(perfil='permisivo', prob_infeccion=0)
        self.assertTrue(m.consultar_contacto(A, B, 'smb', contexto='ataque').permitido)
        m.step()
        m.step()
        self.assertEqual(m.equipos()[B].infeccion, 'LIMPIO')
        self.assertTrue(any(e['tipo'] == 'intento' and e['contacto_permitido'] and not e['exito'] for e in m.eventos))

    def test_consultas_no_consumen_sorteos_ni_modifican_historia(self):
        a, b = self.modelo(), self.modelo()
        for _ in range(5):
            b.consultar_contacto(A, B, 'smb')
            b.consultar_contacto(A, S, 'smb', contexto='ataque')
        self.assertFalse(b.eventos)
        for _ in range(6):
            a.step(); b.step()
        self.assertEqual(a.historia, b.historia)
        self.assertEqual(a.eventos, b.eventos)

    def test_cambios_temporales_se_revisan_sin_reutilizar_autorizacion(self):
        m = self.modelo(perfil='permisivo', prob_infeccion=0)
        self.assertTrue(m.consultar_contacto(A, B, 'smb').permitido)
        m.programar(1, 'aislar', B)
        m.step()
        self.assertEqual(m.consultar_contacto(A, B, 'smb').motivo, 'destino_aislado')

    def test_v1_se_migra_sin_inferir_roles_y_sin_mutar_original(self):
        import json
        archivo = RAIZ / 'escenarios/empresa_base.json'
        x = json.loads(archivo.read_text(encoding='utf-8'))
        antes = deepcopy(x)
        m = RedSimpleMVP(escenario=x)
        self.assertEqual(x, antes)
        self.assertEqual(m.G.graph['escenario']['version'], 6)
        self.assertTrue(all(p.rol == 'estacion' and p.servicios == {'smb'} for p in m.agents))
        self.assertEqual(m.politica['nombre'], 'permisivo')

    def test_perfil_se_materializa_sin_modificar_datos_ni_firewall(self):
        x = self.config()
        antes = deepcopy(x)
        m = RedSimpleMVP(escenario=x, perfil='empresa')
        self.assertEqual(x, antes)
        self.assertEqual(m.G.graph['escenario']['politica'], politica_perfil('empresa'))
        self.assertEqual(m.G.graph['escenario']['equipos'], x['equipos'])
        with self.assertRaises(ValueError):
            RedSimpleMVP(escenario=x, perfil='inexistente')

    def test_formato_y_referencias_invalidas_se_rechazan_antes_de_crear_agentes(self):
        casos = []
        x = self.config(); x['equipos'][0]['rol'] = 'inventado'; casos.append(x)
        x = self.config(); x['equipos'][0]['servicios'] = ['inventado']; casos.append(x)
        x = self.config(); x['politica']['reglas'][0]['servicios'] = ['inventado']; casos.append(x)
        x = self.config(); x['politica']['reglas'][0]['origen'] = dict(equipos=['no-existe']); casos.append(x)
        x = self.config(); x['politica']['reglas'][0]['destino'] = dict(vlans=[999]); casos.append(x)
        x = self.config(); x['politica']['reglas'][0]['origen'] = dict(departamentos=['no-existe']); casos.append(x)
        x = self.config(); x['politica']['reglas'] *= 2; casos.append(x)
        x = self.config(); x['equipos'][0]['firewall']['predeterminada'] = 'inventada'; casos.append(x)
        x = self.config(); x['politica']['reglas'][0]['origen'] = dict(equipos=[]); casos.append(x)
        x = self.config(); x['politica']['reglas'][0]['contexto'] = 'legitimo'; casos.append(x)
        for i, x in enumerate(casos):
            with self.subTest(caso=i), patch('source.topologia.ComputadoraAgent') as agente:
                with self.assertRaises(ValueError):
                    RedSimpleMVP(escenario=x)
                agente.assert_not_called()


if __name__ == '__main__':
    unittest.main()
