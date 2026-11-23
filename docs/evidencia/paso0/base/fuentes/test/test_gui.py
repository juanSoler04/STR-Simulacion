"""Pruebas con Tk real: python -m unittest discover -s test -v desde la raíz."""

import csv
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
        self.app.variables["num_nodos"].set("2")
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

    def test_population_and_automatic_stop(self):
        app = self.app
        app.variables["num_nodos"].set("100")
        app.variables["prob_infeccion"].set("0")
        app.variables["prob_defensa_it"].set("1")
        app.reset()
        self.assertEqual(len(app.table.get_children()), 100)
        app.toggle()
        self.assertFalse(app.running)
        self.assertIsNone(app.pending)
        self.assertEqual(app.history[-1]["INFECTADO"], 0)


if __name__ == "__main__":
    unittest.main()
