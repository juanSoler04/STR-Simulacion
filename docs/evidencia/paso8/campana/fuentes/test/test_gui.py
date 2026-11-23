"""Pruebas con Tk real: python -m unittest discover -s test -v desde la raíz."""

import csv
import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from gui_ransomworm import COLORES, SimulacionGUI


class GUIIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = SimulacionGUI(self.root)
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
        with patch("gui_ransomworm.messagebox.showerror") as error:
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
            with patch("gui_ransomworm.filedialog.asksaveasfilename", return_value=str(path)):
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

    def test_cargar_defensor_respeta_configuracion_de_escenario(self):
        app = self.app
        app.escenario_path = 'escenarios/empresa_defensa.json'
        self.assertTrue(app.reset(usar_parametros_escenario=True))
        self.assertEqual(app.model.defensor.config['prioridad'], 'combinada')
        self.assertEqual(app.variables['prob_defensa_it'].get(), '0.8')
        self.assertTrue(app.model.defensor.config['limpiar'])
        app.variables['prob_defensa_it'].set('0')
        self.assertTrue(app.reset())
        self.assertEqual(app.model.defensor.config['prob_observacion'], 0)
        self.assertEqual(app.model.defensor.config['prioridad'], 'combinada')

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
        app.variables['tiempo_t'].set('1')
        app.variables['latencia'].set('3')
        path = Path(__file__).resolve().parents[1] / 'escenarios/minimos/propagacion_conocida.json'
        with patch('gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        app.toggle()
        self.assertTrue(app.running)
        self.assertGreater(app.history[-1]['LATENTE'], 0)
        self.assertEqual(len(app.table['columns']), 7)
        self.assertEqual(app.tick, app.model.tick)

    def test_presupuestos_del_json_se_cargan_y_se_pueden_editar(self):
        app = self.app
        path = Path(__file__).resolve().parents[1] / 'escenarios/minimos/propagacion_conocida.json'
        with patch('gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        self.assertEqual(app.model.propagador.config['presupuesto_descubrimiento'], 0)
        self.assertEqual(app.variables['presupuesto_intentos'].get(), '2')
        app.variables['presupuesto_intentos'].set('1')
        self.assertTrue(app.reset())
        self.assertEqual(app.model.propagador.config['presupuesto_intentos'], 1)
        anterior = app.model
        app.variables['presupuesto_intentos'].set('-1')
        with patch('gui_ransomworm.messagebox.showerror') as error:
            self.assertFalse(app.reset())
        error.assert_called_once()
        self.assertIs(app.model, anterior)

    def test_cargar_escenario_y_rechazar_invalido_preserva_corrida(self):
        app = self.app
        path = Path(__file__).resolve().parents[1] / 'escenarios/minimos/dos_segmentos_router.json'
        with patch('gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        self.assertEqual(app.model.num_nodos, 2)
        self.assertTrue(app.model.consultar_red('pc-a', 'pc-b').permitido)
        self.assertEqual(len(app.table.get_children()), 2)
        anterior = app.model
        with patch('gui_ransomworm.filedialog.askopenfilename', return_value='no-existe.json'), patch('gui_ransomworm.messagebox.showerror') as error:
            app.cargar_escenario()
        error.assert_called_once()
        self.assertIs(app.model, anterior)
        self.assertEqual(app.escenario_path, str(path))
        app.usar_demo()
        self.assertIsNone(app.escenario_path)
        self.assertIn('computadora1', app.model.equipos())

    def test_perfil_se_aplica_al_reiniciar_y_conserva_acceso_servidor(self):
        app = self.app
        path = Path(__file__).resolve().parents[1] / 'escenarios/empresa_servicios.json'
        with patch('gui_ransomworm.filedialog.askopenfilename', return_value=str(path)):
            app.cargar_escenario()
        app.perfil_variable.set('empresa')
        self.assertTrue(app.reset())
        self.assertEqual(app.config['perfil'], 'empresa')
        self.assertFalse(app.model.consultar_contacto('ad01', 'ad02', 'smb').permitido)
        self.assertTrue(app.model.consultar_contacto('ad01', 'archivos01', 'smb').permitido)
        antes = app.model
        app.perfil_variable.set('invalido')
        with patch('gui_ransomworm.messagebox.showerror') as error:
            self.assertFalse(app.reset())
        error.assert_called_once()
        self.assertIs(app.model, antes)


if __name__ == "__main__":
    unittest.main()
