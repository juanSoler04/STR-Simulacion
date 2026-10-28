Codigo para la simulacion de un Ransomworm en una red corporativa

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