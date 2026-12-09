from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from source.experimentos import (RAIZ, ejecutar_campana, cargar, fuentes, materializar,
                          guardar, verificar_completa)
from source.escenarios_red import leer_escenario
from source.metricas import reconstruir
from test.ayudas import contactos_conocidos


def especificacion():
    escenario=leer_escenario('escenarios/minimos/propagacion_conocida.json')
    escenario['propagacion'].update(contactos_conocidos(escenario))
    return dict(version=1,id='control',horizonte=4,semillas=[42],casos=[dict(
        id='base',escenario=escenario,
        parametros=dict(prob_infeccion=1, tiempo_t=2, defensa=dict(activo=False)))])


class ExperimentosTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.salida = Path(self.tmp.name)/'campana'
        self.env = patch('source.experimentos.entorno', return_value=dict(python='prueba',plataforma='prueba',
            dependencias=['Mesa==3.5.1','networkx==3.7'],git_head='prueba',git_status=' M motor.py',git_diff='cambio local'))
        self.env.start(); self.addCleanup(self.env.stop)

    def ejecutar(self, spec=None, salida=None):
        return ejecutar_campana(spec or especificacion(),salida or self.salida)

    def intento(self, informe):
        return self.salida/informe['corridas'][0]['ruta']

    def test_repeticion_exacta_de_artefactos_y_t0(self):
        a=self.ejecutar(); b=self.ejecutar(salida=Path(self.tmp.name)/'otra')
        r=self.intento(a); s=Path(self.tmp.name)/'otra'/b['corridas'][0]['ruta']
        self.assertTrue(verificar_completa(r))
        for nombre in ['eventos.jsonl','estados.json','serie.json','serie.csv','resumen.json','configuracion.json']:
            self.assertEqual((r/nombre).read_bytes(),(s/nombre).read_bytes())
        self.assertEqual(len(cargar(r/'serie.json')),5)
        self.assertEqual(cargar(r/'serie.json')[0]['comprometidos_acumulados'],1)
        self.assertEqual(cargar(r/'configuracion.json')['horizonte'],4)

    def test_reanudar_no_ejecuta_ni_sobrescribe_completas(self):
        a=self.ejecutar(); r=self.intento(a)
        antes={p.name:p.read_bytes() for p in r.iterdir()}
        with patch('source.experimentos.materializar',side_effect=AssertionError('no repetir')):
            b=self.ejecutar()
        self.assertTrue(b['corridas'][0]['reutilizada'])
        self.assertEqual(antes,{p.name:p.read_bytes() for p in r.iterdir()})
        self.assertTrue((self.salida/'reportes/0002.json').exists())

    def test_interrupcion_deja_intento_inmutable_y_reintenta(self):
        with patch('source.experimentos.reconstruir',side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt): self.ejecutar()
        anterior=next((self.salida/'corridas').glob('*/intento-0001'))
        datos=(anterior/'configuracion.json').read_bytes()
        self.assertFalse((anterior/'manifiesto.json').exists())
        b=self.ejecutar()
        self.assertEqual(b['completas'],1)
        self.assertEqual(self.intento(b).name,'intento-0002')
        self.assertEqual(datos,(anterior/'configuracion.json').read_bytes())
        self.assertFalse((self.salida/'.lock').exists())

    def test_error_no_es_resultado_cero_y_no_detiene_otras_corridas(self):
        spec=especificacion(); malo=deepcopy(spec['casos'][0]); malo['id']='error'
        malo['parametros']['prob_infeccion']=2; spec['casos'].append(malo)
        a=self.ejecutar(spec)
        self.assertEqual((a['completas'],a['errores']),(1,1))
        r=self.salida/a['corridas'][1]['ruta']
        self.assertTrue((r/'error.json').exists()); self.assertFalse((r/'resumen.json').exists())
        antes=(r/'error.json').read_bytes(); b=self.ejecutar(spec)
        self.assertEqual((b['completas'],b['errores']),(1,1))
        self.assertEqual(antes,(r/'error.json').read_bytes())
        self.assertTrue(b['corridas'][0]['reutilizada'])
        self.assertTrue(b['corridas'][1]['ruta'].endswith('intento-0002'))

    def test_integridad_y_cambio_de_configuracion(self):
        a=self.ejecutar(); r=self.intento(a)
        (r/'serie.json').write_text('alterado',encoding='utf-8')
        b=self.ejecutar()
        self.assertEqual(b['corridas'][0]['estado'],'error_integridad')
        self.assertEqual(len(list(r.parent.glob('intento-*'))),1)
        spec=especificacion(); spec['horizonte']=5
        with self.assertRaises(ValueError): self.ejecutar(spec)

    def test_fuentes_y_cambios_locales_conservados(self):
        self.ejecutar()
        self.assertEqual((self.salida/'fuentes/source/experimentos.py').read_bytes(),(RAIZ/'source/experimentos.py').read_bytes())
        self.assertEqual(cargar(self.salida/'manifiesto.json')['entorno']['git_diff'],'cambio local')
        with patch('source.experimentos.fuentes',return_value={**fuentes(),'nuevo.py':b'cambio'}):
            with self.assertRaises(ValueError): self.ejecutar()
        (self.salida/'fuentes/source/experimentos.py').write_bytes(b'alterado')
        with self.assertRaises(ValueError): self.ejecutar()

    def test_candado_no_se_elimina_si_lo_tiene_otro_proceso(self):
        self.salida.mkdir(); (self.salida/'.lock').write_text('otro',encoding='utf-8')
        with self.assertRaises(FileExistsError): self.ejecutar()
        self.assertEqual((self.salida/'.lock').read_text(),'otro')

    def test_paciente_sorteado_pareado_y_semillas_documentadas(self):
        c=especificacion()['casos'][0]; c['paciente_cero']='sorteado'; c['semilla_paciente']=19
        _,a=materializar(c,42,3)
        c['parametros']['defensa']['activo']=True
        _,b=materializar(c,43,3)
        self.assertEqual(a['paciente_cero'],b['paciente_cero'])
        self.assertEqual(len(a['paciente_cero']['equipos']),1)
        self.assertEqual(a['semillas_procesos']['contacto']['semilla_raiz'],42)
        self.assertEqual(b['semillas_procesos']['contacto']['semilla_raiz'],43)

    def test_escenario_ilegible_y_especificacion_invalida(self):
        spec=especificacion(); spec['casos'][0]['escenario']='no-existe.json'
        r=self.ejecutar(spec); self.assertEqual(r['errores'],1)
        for clave,valor in [('semillas',[42,42]),('horizonte',True),('version',True)]:
            spec=especificacion(); spec[clave]=valor
            with self.assertRaises(ValueError): self.ejecutar(spec)

    def test_reconstruccion_independiente_y_eventos_faltantes(self):
        c=especificacion()['casos'][0]
        c.setdefault('parametros', {}).update(proporcion_actualizacion_automatica=0, prob_vulnerabilidad_so=0)
        m,ef=materializar(c,42,4)
        m.programar(3,'limpiar','computadora1'); m.programar(3,'restaurar','computadora1')
        for _ in range(4): m.step()
        serie,resumen=reconstruir(ef['escenario'],m.historia,m.eventos)
        self.assertEqual(resumen['comprometidos_acumulados'],3)
        self.assertEqual(serie[0]['fraccion_trabajo'],None)
        malos=[e for e in m.eventos if e['tipo']!='compromiso']
        with self.assertRaises(ValueError): reconstruir(ef['escenario'],m.historia,malos)

    def test_demanda_horizonte_fijo_y_solicitud_duplicada(self):
        c=dict(id='empresa',escenario=leer_escenario('escenarios/empresa_actividad.json'),
               parametros=dict(prob_infeccion=0,defensa=dict(activo=False)))
        for p in c['escenario']['equipos']: p['estado']['infeccion']='LIMPIO'
        m,ef=materializar(c,42,3)
        for _ in range(3): m.step()
        serie,r=reconstruir(ef['escenario'],m.historia,m.eventos)
        self.assertEqual(r['solicitudes_generadas'],84)
        self.assertEqual(r['solicitudes_completadas'],84)
        self.assertEqual(r['primer_tick_sin_infeccion'],0)
        e=next(e for e in m.eventos if e['tipo']=='solicitud')
        with self.assertRaises(ValueError): reconstruir(ef['escenario'],m.historia,[*m.eventos,e])

    def test_captura_inicial_interrumpida_y_publicacion_exclusiva(self):
        (self.salida/'fuentes').mkdir(parents=True)
        (self.salida/'fuentes/parcial.py').write_bytes(b'parcial')
        informe=self.ejecutar()
        self.assertEqual(informe['completas'],1)
        self.assertEqual(cargar(self.salida/'manifiesto.json')['directorio_fuentes'],'fuentes-0002')
        self.assertEqual((self.salida/'fuentes/parcial.py').read_bytes(),b'parcial')
        ruta=Path(self.tmp.name)/'exclusivo.json'
        guardar(ruta,dict(a=1))
        with self.assertRaises(FileExistsError): guardar(ruta,dict(a=2))
        self.assertEqual(cargar(ruta),dict(a=1))

    def test_ids_de_solicitudes_no_colisionan_con_dos_puntos(self):
        c=leer_escenario('escenarios/minimos/actividad_y_defensa.json')
        tarea=deepcopy(c['actividad']['tareas'][0]); tarea['id']='a'
        otra=deepcopy(tarea); otra['id']='a:b'
        c['actividad']['tareas']=[tarea,otra]
        def renombrar(v):
            if isinstance(v,dict): return {k:renombrar(x) for k,x in v.items()}
            if isinstance(v,list): return [renombrar(x) for x in v]
            return {'computadora1':'b:c','computadora2':'c'}.get(v,v) if isinstance(v,str) else v
        caso=dict(id='ids',escenario=renombrar(c),parametros=dict(defensa=dict(activo=False)))
        m,ef=materializar(caso,42,1); m.step()
        ids=[e['id'] for e in m.eventos if e['tipo']=='solicitud']
        self.assertEqual(len(ids),4)
        self.assertEqual(len(set(ids)),4)
        reconstruir(ef['escenario'],m.historia,m.eventos)

    def test_parallel_conserva_orden_y_resultados(self):
        spec=especificacion();spec['semillas']=[42,43]
        a=self.ejecutar(spec)
        otra=Path(self.tmp.name)/'paralela'
        b=ejecutar_campana(spec,otra,trabajadores=2)
        self.assertEqual([f['semilla'] for f in a['corridas']],[f['semilla'] for f in b['corridas']])
        for x,y in zip(a['corridas'],b['corridas']):
            self.assertEqual(x['resumen'],y['resumen'])
            self.assertEqual((self.salida/x['ruta']/'eventos.jsonl').read_bytes(),
                             (otra/y['ruta']/'eventos.jsonl').read_bytes())


if __name__=='__main__': unittest.main()
