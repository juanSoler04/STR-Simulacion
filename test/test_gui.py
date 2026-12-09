"""Pruebas con Tk real: python -m unittest discover -s test -v desde la raíz."""

import csv
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from source.gui_ransomworm import COLORES, SimulacionGUI
from source.experimentos import ejecutar_intento, cargar, verificar_completa, materializar


class GUIIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = SimulacionGUI(self.root)
        # Fixture pequeña para controles generales de widgets y temporizadores.
        # La aplicación real inicia con el caso de 100 PCs, probado por separado.
        self.app.caso_activo=None
        self.app.variables['num_nodos'].set('5')
        self.app.variables['tiempo_t'].set('3')
        self.app.variables['prob_defensa_it'].set('0.2')
        self.app.defensa_activa.set(True)
        self.app.horizonte_fijo.set(False)
        self.app.reset()
        self.root.update_idletasks()

    def tearDown(self):
        self.app.close()

    def test_step_pause_and_reset_cancel_scheduled_tick(self):
        app = self.app
        app.variables["prob_defensa_it"].set("0")
        app.variables["tiempo_t"].set("50")
        app.reset()
        app.toggle()
        self.assertTrue(app.running)
        self.assertIsNotNone(app.pending)
        app.pause()
        tick = app.tick
        self.root.update()
        self.assertEqual(app.tick, tick)
        self.assertIsNone(app.pending)
        app.toggle()
        app.reset()
        self.assertFalse(app.running)
        self.assertIsNone(app.pending)
        self.assertEqual(app.tick, 0)
        self.assertEqual(len(app.history), 1)

    def test_validation_preserves_current_run(self):
        model = self.app.model
        self.app.variables["num_nodos"].set("1")
        with patch("source.gui_ransomworm.messagebox.showerror") as error:
            self.app.reset()
        error.assert_called_once()
        self.assertIs(self.app.model, model)

    def test_reproducibility_and_export(self):
        app = self.app
        for _ in range(8):
            app.step()
        history = list(app.history)
        app.reset()
        for _ in range(8):
            app.step()
        self.assertEqual(app.history, history)
        for row in history:
            self.assertEqual(sum(row[state] for state in COLORES), 5)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "history.csv"
            with patch("source.gui_ransomworm.filedialog.asksaveasfilename", return_value=str(path)):
                app.export()
            with path.open(encoding="utf-8-sig", newline="") as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 9)
            self.assertEqual(rows[0]["tick"], "0")
            self.assertEqual(rows[-1]["seed"], "42")
            self.assertEqual(rows[-1]["version_modelo"], str(app.model.VERSION))
            equipos = json.loads(rows[-1]["equipos_json"])
            self.assertEqual(equipos, app.model.historia[8]['equipos'])
            self.assertEqual(json.loads(rows[-1]['politica_json']), app.model.politica)
            self.assertEqual(json.loads(rows[-1]['propagacion_json']), app.model.propagador.config)
            self.assertEqual(json.loads(rows[-1]['conocimiento_json']), app.model.historia[8]['conocimiento'])
            self.assertEqual(json.loads(rows[-1]['defensa_json']), app.model.historia[8]['defensa'])
            self.assertEqual(json.loads(rows[-1]['auditoria_defensa_json']), app.model.historia[8]['auditoria_defensa'])

    def test_cargar_escenario_no_reactiva_defensa_automatica(self):
        app = self.app
        app.escenario_path = 'escenarios/empresa_defensa.json'
        self.assertTrue(app.reset(usar_parametros_escenario=True))
        self.assertEqual(app.model.defensor.config['prioridad'], 'combinada')
        self.assertEqual(app.variables['prob_defensa_it'].get(), '0')
        self.assertFalse(app.model.defensor.config['activo'])
        self.assertFalse(app.model.defensor.config['limpiar'])
        app.variables['prob_defensa_it'].set('0')
        self.assertTrue(app.reset())
        self.assertEqual(app.model.defensor.config['prob_observacion'], 0)
        self.assertEqual(app.model.defensor.config['prioridad'], 'combinada')

    def test_proporcion_desactualizadas_se_aplica_y_defensa_no_es_editable(self):
        app=self.app;app.caso_variable.set('100pc-2redes')
        self.assertTrue(app.cargar_experimento())
        self.assertEqual(sum(p.actualizada for p in app.model.equipos().values()),29)
        app.variables['proporcion_desactualizadas'].set('0')
        self.assertTrue(app.reset())
        self.assertEqual(sum(p.actualizada for p in app.model.equipos().values()),99)
        self.assertEqual(app.table.item('pc02','values')[2],'Actualizada')
        self.assertNotIn('defensor',app.textos)
        with tempfile.TemporaryDirectory() as carpeta:
            ruta=app.exportar_cientifico(carpeta)
            resumen=cargar(ruta/'resumen.json')
            self.assertEqual(resumen['actualizadas_iniciales'],99)
            self.assertEqual(resumen['desactualizadas_iniciales'],1)
        modelo=app.model
        app.variables['proporcion_desactualizadas'].set('-1')
        with patch('source.gui_ransomworm.messagebox.showerror'):
            self.assertFalse(app.reset())
        self.assertIs(app.model,modelo)

    def test_population_and_automatic_stop(self):
        app = self.app
        app.variables["num_nodos"].set("100")
        app.variables["prob_infeccion"].set("0")
        app.variables["prob_defensa_it"].set("1")
        app.reset()
        self.assertEqual(len(app.table.get_children()), 100)
        app.toggle()
        for _ in range(5):
            if not app.running:
                break
            app.step()
        self.assertFalse(app.running)
        self.assertIsNone(app.pending)
        self.assertEqual(app.history[-1]["INFECTADO"], 0)
        self.assertTrue(any(a.tiene_infeccion for a in app.model.agents))

    def test_latencia_no_detiene_la_gui_y_tabla_muestra_atributos(self):
        app = self.app
        app.variables['prob_defensa_it'].set('0')
        app.variables['prob_infeccion'].set('1')
        app.variables['tiempo_t'].set('2')
        app.variables['latencia'].set('3')
        path = Path(__file__).resolve().parents[1] / 'escenarios/minimos/propagacion_conocida.json'
        with patch('source.gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        app.variables['presupuesto_descubrimiento'].set('254')
        app.defensa_activa.set(False)
        app.variables['prob_defensa_it'].set('0')
        self.assertTrue(app.reset())
        app.toggle()
        app.step()
        self.assertTrue(app.running)
        self.assertGreater(app.history[-1]['LATENTE'], 0)
        self.assertEqual(len(app.table['columns']), 7)
        self.assertEqual(app.tick, app.model.tick)

    def test_presupuestos_del_json_se_cargan_y_se_pueden_editar(self):
        app = self.app
        path = Path(__file__).resolve().parents[1] / 'escenarios/minimos/propagacion_conocida.json'
        with patch('source.gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        self.assertEqual(app.model.propagador.config['presupuesto_descubrimiento'], 3)
        self.assertEqual(app.variables['presupuesto_intentos'].get(), '2')
        app.variables['presupuesto_intentos'].set('1')
        self.assertTrue(app.reset())
        self.assertEqual(app.model.propagador.config['presupuesto_intentos'], 1)
        anterior = app.model
        app.variables['presupuesto_intentos'].set('-1')
        with patch('source.gui_ransomworm.messagebox.showerror') as error:
            self.assertFalse(app.reset())
        error.assert_called_once()
        self.assertIs(app.model, anterior)

    def test_cargar_escenario_y_rechazar_invalido_preserva_corrida(self):
        app = self.app
        path = Path(__file__).resolve().parents[1] / 'escenarios/minimos/dos_segmentos_router.json'
        with patch('source.gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        self.assertEqual(app.model.num_nodos, 2)
        self.assertTrue(app.model.consultar_red('pc-a', 'pc-b').permitido)
        self.assertEqual(len(app.table.get_children()), 2)
        anterior = app.model
        with patch('source.gui_ransomworm.filedialog.askopenfilename', return_value='no-existe.json'), patch('source.gui_ransomworm.messagebox.showerror') as error:
            app.cargar_escenario()
        error.assert_called_once()
        self.assertIs(app.model, anterior)
        self.assertEqual(app.escenario_path, str(path))
        app.cargar_experimento()
        self.assertIsNone(app.escenario_path)
        self.assertIn('pc01', app.model.equipos())

    def test_perfil_se_aplica_al_reiniciar_y_conserva_acceso_servidor(self):
        app = self.app
        path = Path(__file__).resolve().parents[1] / 'escenarios/empresa_servicios.json'
        with patch('source.gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        app.perfil_variable.set('empresa')
        self.assertTrue(app.reset())
        self.assertEqual(app.config['perfil'], 'empresa')
        self.assertFalse(app.model.consultar_contacto('ad01', 'ad02', 'smb').permitido)
        self.assertTrue(app.model.consultar_contacto('ad01', 'archivos01', 'smb').permitido)
        antes = app.model
        app.perfil_variable.set('invalido')
        with patch('source.gui_ransomworm.messagebox.showerror') as error:
            self.assertFalse(app.reset())
        error.assert_called_once()
        self.assertIs(app.model, antes)

    def test_catalogo_exporta_artefactos_identicos_a_cli(self):
        app=self.app
        app.caso_variable.set('100pc-4redes');app.variables['seed'].set('10000');app.horizonte_variable.set('8')
        self.assertTrue(app.cargar_experimento())
        for _ in range(8):app.step()
        self.assertEqual(app.tick,8)
        self.assertFalse(app.running)
        with tempfile.TemporaryDirectory() as carpeta:
            gui=app.exportar_cientifico(carpeta)
            cli=Path(carpeta)/'cli'
            resultado=ejecutar_intento(cli,app.casos['100pc-4redes'],10000,8,'cli-id','campana')
            self.assertEqual(resultado['estado'],'completa')
            self.assertTrue(verificar_completa(gui))
            for nombre in ['configuracion.json','estados.json','serie.json','serie.csv','resumen.json','pendientes.json','eventos.jsonl']:
                self.assertEqual((gui/nombre).read_bytes(),(cli/nombre).read_bytes(),nombre)
        self.assertFalse(app.switches_activos.get())
        self.assertNotIn('defensor',app.textos)
        self.assertIn('Sin defensa automática',app.defense_status.get())

    def test_horizonte_fijo_no_se_detiene_por_extincion_ni_se_sobrepasa(self):
        app=self.app;app.caso_variable.set('100pc-1redes');app.horizonte_variable.set('6')
        self.assertTrue(app.cargar_experimento())
        app.model.programar(1,'limpiar','pc01')
        app.completar()
        self.assertTrue(app.running)
        for _ in range(20):
            self.root.update()
            if not app.running:break
        self.assertFalse(app.running);self.assertIsNone(app.pending)
        self.assertEqual(app.tick,6);self.assertEqual(len(app.history),7)
        app.step();app.toggle();self.assertEqual(app.tick,6)
        self.assertEqual(app.model.actividad.generadas,600)

    def test_reiniciar_catalogo_conserva_tratamiento_y_validacion_atomica(self):
        app=self.app;app.caso_variable.set('100pc-2redes')
        app.horizonte_variable.set('6')
        self.assertTrue(app.cargar_experimento())
        inicial=app.model.historia[0]
        app.step();self.assertTrue(app.reset());self.assertEqual(app.model.historia[0],inicial)
        modelo=app.model;app.horizonte_variable.set('0')
        with patch('source.gui_ransomworm.messagebox.showerror'):
            self.assertFalse(app.cargar_experimento())
        self.assertIs(app.model,modelo)

    def test_error_del_motor_pausa_y_exige_reinicio(self):
        app=self.app
        with patch.object(app.model,'step',side_effect=RuntimeError('error de prueba')),patch('source.gui_ransomworm.messagebox.showerror'):
            app.toggle()
        self.assertFalse(app.running);self.assertIsNone(app.pending);self.assertTrue(app.motor_error)
        app.step();app.completar();self.assertEqual(app.tick,0)
        self.assertTrue(app.reset());self.assertFalse(app.motor_error)

    def test_resultados_y_detalle_de_equipo(self):
        app=self.app
        self.assertTrue(app.cargar_resultados('docs/evidencia/paso9/resumen.csv'))
        filas=app.result_table.get_children();self.assertEqual(len(filas),66)
        with tempfile.TemporaryDirectory() as carpeta:
            p=Path(carpeta)/'invalido.csv';p.write_text('columna\nvalor\n',encoding='utf-8')
            with patch('source.gui_paneles.messagebox.showerror'):
                self.assertFalse(app.cargar_resultados(p))
        self.assertEqual(app.result_table.get_children(),filas)
        app.seleccionar_nodo('computadora1')
        detalle=app.textos['equipo'].get('1.0','end')
        self.assertIn('estado_real',detalle);self.assertIn('actualizada',detalle)
        self.assertIn('conocimiento_del_host',detalle)

    def test_comparar_velocidad_exportada_y_rechazar_horizonte_distinto(self):
        app=self.app
        app.step()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta=app.exportar_cientifico(carpeta)
            with patch('source.gui_paneles.filedialog.askdirectory',return_value=str(ruta)):
                app.agregar_curva()
            self.assertEqual(len(app.curvas_velocidad),1)
            self.assertTrue(app.canvas_velocidad.find_all())
            app.step()
            otra=app.exportar_cientifico(carpeta)
            with patch('source.gui_paneles.filedialog.askdirectory',return_value=str(otra)),patch('source.gui_paneles.messagebox.showerror') as error:
                app.agregar_curva()
            error.assert_called_once()
            self.assertEqual(len(app.curvas_velocidad),1)
            app.limpiar_curvas()
            self.assertFalse(app.curvas_velocidad)
            self.assertFalse(app.tabla_velocidad.get_children())

    def test_demo_exportada_materializa_vulnerabilidades_y_se_reproduce(self):
        app=self.app;app.variables['num_nodos'].set('10');app.variables['prob_vulnerabilidad'].set('1')
        self.assertTrue(app.reset())
        for _ in range(4):app.step()
        with tempfile.TemporaryDirectory() as carpeta:
            ruta=app.exportar_cientifico(carpeta);config=cargar(ruta/'configuracion.json')
            self.assertTrue(config['ejecucion_parcial_gui']);self.assertEqual(config['horizonte_solicitado_gui'],app.horizonte)
            parametros={**config['parametros'],'tiempo_t':next(iter(config['tiempo_t'].values()))}
            clon,_=materializar(dict(id='demo-exportada',escenario=config['escenario'],parametros=parametros),config['semilla'],4)
            for _ in range(4):clon.step()
            self.assertEqual(app.model.historia,clon.historia)
            self.assertEqual(app.model.eventos,clon.eventos)


if __name__ == "__main__":
    unittest.main()
