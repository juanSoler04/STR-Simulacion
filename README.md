# Abrir la GUI del simulador

Desde la raíz del proyecto, iniciar la interfaz con:

```powershell
.\.venv\Scripts\python.exe main.py
```

Para preparar un entorno nuevo:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
```

La entrada es `main.py`. También permite ejecutar tareas por consola:

```powershell
python main.py simular --ticks 10
python main.py comparar --help
python main.py experimentos --help
python main.py actualizaciones --help
```

Los gráficos y análisis requieren las dependencias de `requirements-analisis.txt`.
Se puede ejecutar `main.py` desde otra carpeta usando su ruta absoluta. Las rutas
proporcionadas por el usuario en consola se interpretan desde la carpeta actual.

- `source/`: motor, interfaz, métricas y análisis; `rutas.py` localiza los recursos.
- `escenarios/` y `campanas/`: configuraciones de entrada.
- `herramientas/`: utilidades de verificación, análisis y registro de evidencia.
- `test/`: pruebas automáticas.
- `docs/`: guía detallada y evidencia histórica.
- `resultados/` y `resultados_07_11/`: salidas de las corridas.

Para ejecutar las pruebas:

```powershell
.\.venv\Scripts\python.exe -B -m unittest discover -s test -q
```

Consultar [la guía completa](docs/README.md) para los parámetros del modelo.
