"""Rutas de recursos independientes del directorio de ejecucion."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ESCENARIOS = RAIZ / "escenarios"
