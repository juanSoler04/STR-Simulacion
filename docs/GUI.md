# GUI de la simulación

La interfaz integra el catálogo del paso 9 (33 configuraciones E0–E5, E7/E8 y
controles) con el motor v9. El paso 9 ya está ejecutado y verificado; sus
resultados se consultan sin lanzar nuevamente las campañas. El paso 11/E9 se
omite por indicación del usuario: la propagación usa la política fija.

## Abrir

Desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe gui_ransomworm.py
```

En una instalación nueva de Python con Tkinter:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
.\.venv\Scripts\python.exe gui_ransomworm.py
```

La GUI no requiere Matplotlib ni Jupyter. Los gráficos interactivos se dibujan
con Canvas de Tk; el análisis estadístico sigue teniendo su comando separado.

## Ejecutar los experimentos del paso 9

1. Elegir un caso, por ejemplo `E4-d3-c1`, una semilla y un horizonte.
   Para el diseño publicado: horizonte 400, semillas principales 10000–10384;
   las otras configuraciones usan 10000–10029. Los controles del piloto están
   separados y no deben combinarse como réplicas finales.
2. Pulsar **Cargar experimento**. Se cargan inventario, paciente, reglas, carga,
   parámetros, parcheo y defensor del catálogo. El horizonte queda fijo.
3. Usar **Iniciar**, **Avanzar un tick** o **Completar hasta horizonte**.
   La ejecución rápida cede el control a Tk entre bloques; **Pausar** y
   **Aplicar y reiniciar** cancelan la continuación programada.
4. Los cambios de los campos se aplican al reiniciar. Una combinación editada
   es un escenario personalizado, no una nueva réplica del tratamiento original.

El horizonte es un entero entre 1 y 10000. Se detiene exactamente allí y no se
avanza al pulsar otra vez. Con horizonte fijo se sigue midiendo trabajo y
recuperación aunque desaparezca la infección. La demo puede pausarse antes
cuando el motor declara que no queda actividad prevista. Esa pausa no prueba
limpieza: pueden quedar equipos cifrados o infección persistente.

También se pueden abrir escenarios JSON o volver a la red didáctica. Los estados
y vulnerabilidades del JSON se respetan; la probabilidad de vulnerabilidad inicial
del formulario corresponde a la demo. Entradas inválidas conservan la corrida
actual. Un error del motor pausa la ejecución y exige reiniciar antes de continuar
o exportar una corrida científica.

## Vistas

- **Simulación:** red agrupada por departamento/VLAN, equipos identificados,
  aislamiento, enlaces deshabilitados y switches cortados. La distribución no
  cambia al aislar equipos. La red se desplaza verticalmente en inventarios grandes.
  La tabla conserva por separado infección, vulnerabilidad, aislamiento,
  disponibilidad y cifrado.
- **Equipo:** al seleccionar un nodo o una fila se muestran rol, servicios, IP,
  estado real, conocimiento local, cobertura y contactos/alertas observados.
- **Defensa:** cobertura, prioridades, cola, intervenciones y memoria del detector.
  Sus observaciones no se presentan como confirmación de infección.
- **Reglas:** políticas, actividad legítima, propagación y parámetros efectivos.
- **Eventos:** últimos 200 eventos, incluidos motivos de rechazo, cortes y
  reaperturas. Seleccionar una fila muestra su detalle completo.
- **Resultados:** cargar el resumen publicado del paso 9 o un CSV compatible.
  La tabla distingue piloto/final y tamaño de muestra. Ctrl + clic selecciona
  hasta cinco filas para comparar compromiso y trabajo medios. Los intervalos
  y las conclusiones están en el [informe del paso 10](evidencia/paso10/INFORME.md).

El gráfico de impacto muestra infección real, cifrado, fracción acumulada de
trabajo y disponibilidad local. Esta última no mide alcanzabilidad extremo a
extremo: una dependencia o un corte de tránsito puede impedir trabajo aunque un
equipo conserve sus atributos locales. Se puede alternar con los estados visuales.

## Exportar

**Exportar historial CSV** conserva el formato visual y los estados/configuraciones
JSON de cada tick. **Exportar corrida científica** pausa y crea una carpeta nueva
en el destino elegido, sin reemplazar archivos anteriores:

`configuracion.json`, `estados.json`, `eventos.jsonl`, `serie.json`, `serie.csv`,
`resumen.json`, `pendientes.json` y `manifiesto.json` con hashes.

La exportación científica comparte el código de la CLI. Para un mismo caso,
semilla y horizonte completo, los siete archivos científicos son idénticos byte
por byte; el manifiesto identifica el origen de la captura. Se prueba con E7.
La demo exportada materializa sus estados iniciales para poder reproducirla.

Si se exporta antes del horizonte, la configuración declara el horizonte observado
en `horizonte` y conserva `horizonte_solicitado_gui` y `ejecucion_parcial_gui=true`.
Una captura parcial no sustituye una réplica completa de la campaña.

## Verificación y alcance

Se registran las pruebas en `docs/evidencia/gui/`. Incluyen la GUI con Tk real,
errores de entrada, temporizadores, pausa/reinicio, horizonte, exportación y
paridad GUI/CLI. La revisión visual mediante control de escritorio quedó pendiente
del permiso de acceso a Python mostrado por la herramienta; no se pulsa ese
permiso automáticamente.

El alcance funcional es P1–P3 y S1/S2 con política fija. S3/E9 queda omitido,
y la aceptación tecnológica T1 y el cierre académico completo conservan sus
pendientes. [Resultados](RESULTADOS.md) enlaza los datos y sus limitaciones.
