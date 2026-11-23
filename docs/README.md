Codigo para la simulacion de un Ransomworm en una red corporativa

## Informe técnico del proyecto

El [informe técnico de la simulación](INFORME_TECNICO_SIMULACION.md) explica
cómo se representan PCs, switches y routers, cómo descubre objetivos y contagia
el worm, y cómo se calculan el daño, la defensa y los resultados. Incluye teoría
aplicada, fragmentos verificados del código y referencias de archivo y línea.

## Interfaz funcional de los experimentos

La [guía de la GUI](GUI.md) explica cómo cargar los 33 casos del paso 9,
ejecutar hasta un horizonte, inspeccionar defensa/eventos, comparar resultados
y exportar los mismos artefactos científicos que la CLI.

```powershell
.\.venv\Scripts\python.exe gui_ransomworm.py
```

El paso 11/E9 se omite por decisión del usuario. La interfaz usa política fija;
los [resultados disponibles](RESULTADOS.md) corresponden a E0–E5/E7/E8.

## Organización del proyecto

- `docs/`: documentación y [plan de implementación](PLAN_IMPLEMENTACION.md).
- `test/`: pruebas automatizadas.

Ver [dispositivos y direccionamiento](TOPOLOGIA.md) para construir redes con
switches, routers y asignación automática de IP.

Los comandos de esta guía se ejecutan desde la raíz del proyecto.

Para la evolución del modelo, consultar el
[plan de investigación y validación](PLAN_INVESTIGACION_Y_VALIDACION.md) y la
[investigación de simulaciones comparables](INVESTIGACION_SIMULACIONES.md).

El [plan de proyecto y experimentos](PLAN_PROYECTO_EXPERIMENTOS.md) define el
orden de implementación, los hitos y el protocolo para reproducir las campañas.
La [alineación con la presentación inicial](ALINEACION_PRESENTACION.md) detalla
los requisitos académicos, sus diferencias con el código y los ajustes del plan.

## Interfaz gráfica

La interfaz de escritorio permite visualizar los equipos y sus estados, iniciar o
pausar la simulación, avanzar un tick, ajustar parámetros y exportar el historial
a CSV. Incluye un gráfico de evolución y una tabla con los equipos. Al quedarse
sin infectados, la ejecución automática se pausa.

Instalación mínima en Windows (no requiere activar el entorno):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
.\.venv\Scripts\python.exe gui_ransomworm.py
```

Tkinter viene incluido con el instalador oficial de Python para Windows. En Linux
puede requerir instalar `python3-tk` con el gestor de paquetes del sistema.

Los parámetros se aplican con **Aplicar y reiniciar**, que borra el historial de
la corrida anterior. La velocidad se puede cambiar durante la ejecución. Hacé clic
en un equipo para consultar su estado. El CSV incluye el tick inicial, los conteos
por estado y la configuración aplicada (incluida la semilla).

La red se define en `topologia.py`: por defecto incluye un router, un switch
de ocho puertos y cinco computadoras, con IP asignada automaticamente. La GUI
muestra las conexiones reales y sus puertos. El modelo conserva las reglas
actuales de propagacion y la actualizacion aleatoria de agentes. Todavia no
incluye VLAN, defensores explicitos ni tablas de rutas.

Para ejecutar únicamente la demostración por consola:

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py
```

Pruebas de integración de la GUI (requieren una sesión con escritorio):

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s test -v
```

-------------------------------------------------------------------

Libs usadas :

* **Mesa** actúa como el motor central que define el comportamiento de los agentes individuales y coordina el avance global del tiempo en cada paso de la simulación.
* **NetworkX** gestiona la topología subyacente, permitiendo construir grafos precisos con VLANs segmentadas, enlaces direccionales y cuellos de botella para simular firewalls.
* **Pandas** estructura la recolección de las métricas generadas, organizando el historial de estados de cada nodo en tablas de datos eficientes para su posterior procesamiento.
* **Matplotlib** consume esos datos tabulares para renderizar gráficos visuales, permitiendo graficar matemáticamente la curva de contagio y el volumen de servidores cifrados.
* **Jupyter** habilita la creación de cuadernos interactivos directamente en Visual Studio Code para prototipar y aislar la lógica de red paso a paso antes de ensamblar el script final.

-------------------------------------------------------------------

Paso a paso de que hacer al clonar

Cuando se clona, hay que ejecutar una secuencia breve en la terminal para reconstruir el entorno de desarrollo.

**Crear el Entorno Virtual**

* Ejecutar `python -m venv venv` para generar su propia carpeta aislada local, la cual no colisionará con el control de versiones gracias a tu archivo `.gitignore`.

**Activar el Entorno**

* En Windows (PowerShell): Ejecutar `.\venv\Scripts\activate`.
* En Linux o WSL2 (Ubuntu): Ejecutar `source venv/bin/activate`.

**Instalar Dependencias**

* Ejecutar `pip install -r requirements.txt`. Este comando leerá el archivo que exportaste y descargará automáticamente las versiones exactas de Mesa, NetworkX, Pandas y el resto de las herramientas.

**Vincular el Editor**

* Abrir el proyecto en Visual Studio Code.
* Presionar `Ctrl+Shift+P`, buscar "Python: Select Interpreter" y elegir la ruta correspondiente al nuevo entorno virtual local.

## Escenarios de red (paso 3)

Ver [TOPOLOGIA.md](TOPOLOGIA.md) para el esquema JSON, VLAN, rutas y carga
desde la GUI. Las pruebas y evidencias se registran en [VALIDACION.md](VALIDACION.md).

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_base.json --ticks 10
```

Ejecutar desde la raíz del repositorio.

## Servicios y politicas (paso 4)

Ver [POLITICAS_RED.md](POLITICAS_RED.md) para reglas dirigidas, firewalls,
servicios, perfiles y compatibilidad de JSON v1/v2. H1 verificado con 81 pruebas.

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_servicios.json --perfil empresa --consultar ad01 archivos01 smb
```

## Propagacion acotada (paso 5)

Ver [PROPAGACION.md](PROPAGACION.md) para memoria local, descubrimiento,
presupuestos y escenarios v3. Paso 5 verificado con 102 pruebas.

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_propagacion.json --descubrimientos 3 --intentos 1 --preferencia-local 0.8 --ticks 4
```


## Incremento 6 ? actividad empresarial y da?o

Motor v6 y escenarios v4: tareas por rol, dependencias, permisos de datos, da?o local y compartido, restauraci?n y m?tricas separadas de infecci?n y trabajo. Contrato, par?metros sint?ticos y controles en [ACTIVIDAD_EMPRESARIAL.md](ACTIVIDAD_EMPRESARIAL.md). Evidencia en `evidencia/paso6/actividad.json`; suite completa: 110 pruebas. Pr?ximo paso: defensor expl?cito (7).


## Incremento 7: defensor observable y respuesta

Motor v7, esquema v5. H2 y P3 verificados mediante los controles de [DEFENSA.md](DEFENSA.md): memoria de contactos sin etiquetas de infección, cobertura y omisiones, alertas y falsos positivos, cola con capacidad y demoras, aislamiento de PC/puerto/VLAN/switch, reapertura, limpieza, restauración y parcheo separados. Prevención inicial y campañas con cobertura anidada explícita. S1 y cuatro prioridades S2 implementados y verificados en controles; su evaluación estadística E7/E8 sigue pendiente del paso 9.

Evidencia: `evidencia/paso7/defensa.json` y `evidencia/paso7/pruebas-completas.txt` (126 pruebas, incluidas 9 de GUI). El argumento heredado `prob_defensa_it` ahora controla observación de contactos; las descripciones de detección por infectado de los incrementos anteriores son históricas. El próximo paso es el ejecutor reproducible (8). T1 y el cierre académico completo mantienen sus requisitos pendientes.


## Incremento 8: ejecutor reproducible

Motor v8; formatos de salida y métricas v1. [EXPERIMENTOS.md](EXPERIMENTOS.md) define corridas y lotes sin GUI, horizonte fijo con t=0, configuración efectiva, semillas por proceso, paciente inicial declarado o sorteado, copias de fuentes y cambios locales, manifiestos y hashes. Las métricas se reconstruyen desde eventos y estados y se verifican contra el motor. Las corridas completas se reutilizan tras validar integridad; errores e interrupciones conservan intentos nuevos, sin sobrescribir ni convertirse en cero infecciones.

Referencia: `evidencia/paso8/campana/` y `evidencia/paso8/validaciones.json`: cuatro corridas completas, repetición idéntica y reanudación de las cuatro; dos errores deliberados separados. Suite: 139 pruebas, incluidas 9 de GUI. Se versionan referencias pequeñas, incluidos CSV; las campañas voluminosas van en `resultados/`, ignorado. El paso 9 y el análisis del paso 10 siguen pendientes, al igual que el cierre D1/H3 y T1.


## Incremento 9: campañas ejecutadas y verificadas

Motor v9, esquema v6. Paso 9 cerrado: 33 configuraciones, 990 corridas piloto y 1.700 finales; integridad de las 2.690 verificada, sin errores en los intentos aceptados. Horizonte final de 400 ticks según regla previa; 385 réplicas en cada tratamiento principal y 30 en cada configuración exploratoria. Suite de reanudación: 144 pruebas aprobadas, incluidas nueve de GUI. Métodos, censura, comandos, tablas y trazabilidad en [CAMPANA_PASO9.md](CAMPANA_PASO9.md). El paso 10 y el cierre H3/D1 siguen pendientes.


## Incremento 10: análisis y sensibilidad

Pasos 9–10 verificados para el motor abstracto: 1.700 corridas finales, 440 de sensibilidad y 990 pilotos separados. Intervalos, percentiles, emparejamiento por evento, factoriales, censura y control SI en [ANALISIS_PASO10.md](ANALISIS_PASO10.md). Suite completa: 150 pruebas aprobadas. Las conclusiones son sintéticas y no validan congestión ni tasas reales. El paso 11/E9, T1 y D1 completo siguen pendientes.
