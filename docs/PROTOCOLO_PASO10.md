# Protocolo del paso 10

Este incremento analiza resultados sintéticos; no hay observaciones empresariales
comparables ni calibración empírica. No representa tasas de un malware real.

La unidad de análisis es la corrida, nunca el tick ni un contacto. Se separan
piloto y evaluación. Las 385 réplicas de E0-ad y E4-d3-c1 sostienen el contraste
principal previamente declarado; las otras comparaciones son exploratorias.
Los intervalos individuales de 95 % no tienen corrección por comparaciones múltiples.
En esta empresa de 28 hosts, brote extenso significa al menos siete hosts
comprometidos acumulados, incluido el paciente inicial, según el contrato del motor.

Se exportan media, desvío, mínimo, máximo, mediana y percentiles 5/25/75/95 de
las métricas escalares. Las proporciones de brote, infección residual y cierre
truncado usan Wilson, incluso si hay cero o todos los éxitos. Las diferencias
continuas usan Student sobre diferencias por semilla (aproximación), y las de
brote una cota bilateral de Hoeffding para variables en [-1,1], conservadora y
válida también en muestras sin variación. Un intervalo continuo degenerado solo
describe la muestra observada, no demuestra ausencia universal de incertidumbre.

Se audita el mundo inicial por identificador, departamento, interfaces, servicios,
estado y paciente. El motor usa funciones hash independientes por proceso y clave
de evento: el sorteo de éxito se identifica por tick, origen, dirección y mecanismo.
Se reutilizan así sorteos para eventos comunes; al divergir las trayectorias no se
supone que los contactos distintos compartan el mismo resultado. Una semilla
igual, por sí sola, no acredita este contrato. Se usan las semillas comunes
10000–10029 en comparaciones exploratorias y las 385 solo en el contraste principal.
E1 modifica la protección como intervención, conservando los demás atributos.

Los efectos factoriales E5 se calculan por semilla: diferencias marginales y
diferencias de diferencias, promediando los niveles ajenos al contraste. Se
reutilizan sus ocho celdas según el catálogo, sin pseudorreplicar controles.
En los factoriales se usa Student sobre el contraste por semilla, también para
brote, con interpretación exploratoria y aproximada; no se confunde con la cota
Hoeffding de las diferencias binarias simples, cuyo rango es distinto.

Los tiempos `primer_tick_sin_infeccion` y `tick_brote_extenso` se analizan por
Kaplan–Meier con censura administrativa al horizonte, sin sustituir faltantes
por cero ni tratar el horizonte como evento. El primer tick sin infección no
significa recuperación empresarial. Las medianas observadas se distinguen de
las medianas KM; si la curva no baja a 0,5, la mediana queda sin estimar.

## Sensibilidad adicional congelada

22 configuraciones de 20 réplicas exploratorias, semillas nuevas 20000–20019,
horizonte 400: 440 corridas. No se busca ±5 puntos en estos grupos pequeños.
El diseño se guarda antes de ejecutar en `resultados/paso10/sensibilidad/plan.json`
y `factores.json`, junto con copias de fuentes al comenzar la campaña.

- Factorial 2×2×2×2: probabilidad de éxito 0,3/0,9, umbral de vulnerabilidad
  0,5/1, latencia 1/3 y respuesta desactivada/activada d3-c1: 16 celdas.
- Referencias centrales sin/con respuesta, p=0,6 y vulnerabilidad total: dos celdas.
- Presupuesto de intentos 3 frente al central 1, sin/con respuesta: dos celdas.
- E7 con dos switches de ocho puertos en cadena por departamento frente a uno
  de dieciséis: dos celdas. Se mantienen hosts, VLAN, roles, rutas y tareas.

La vulnerabilidad reducida usa un subconjunto fijo anidado definido por SHA256
de `paso10-vulnerabilidad:<host>`; el paciente ad01 permanece vulnerable e infectado.
El valor 0,5 es un umbral de asignación, no una garantía de exactamente 50 %.
La realización efectiva se informa; no se generaliza a otras ubicaciones de
vulnerabilidades. E0 ya estratifica paciente inicial y E4 demora/capacidad.

La latencia y el presupuesto exploran sensibilidad temporal y de presión de
contactos. **No implementan colas, ancho de banda ni congestión real**. Si los
resultados dependen de esos factores se acotan las conclusiones al motor abstracto
y se propone un estudio de red con tiempos y capacidad explícitos. Aun si fueran
estables no se da por demostrada la irrelevancia de congestión en redes reales.

## Control analítico compatible

Dos hosts, uno infectado inicial y otro vulnerable, conocimiento completo explícito,
un intento por tick, sin defensa, recuperación ni daño durante la observación.
Es una referencia SI de dos hosts para **compromiso acumulado**: la probabilidad
de infectar al susceptible hasta t es `1-(1-p)^t`. La latencia del receptor no
altera esta cantidad porque no hay un tercer host que pueda contagiar.
Se contrastan 1.000 semillas nuevas 30000–30999 con p=0,3 y cinco ticks, además
de los extremos deterministas p=0/1. No se compara la empresa de 28 hosts con
una curva homogénea SI que presupone otro mecanismo de contactos.

## Reproducción

```powershell
.\.venv\Scripts\python.exe -m pip install --target resultados/paso10/dependencias -r requirements-analisis.txt
.\.venv\Scripts\python.exe herramientas/sensibilidad_paso10.py --trabajadores 3
.\.venv\Scripts\python.exe herramientas/analizar_paso10.py
```

La segunda orden exige el cierre verificado del paso 9 y la campaña de sensibilidad
completa. Exporta tablas, figuras y un informe a `docs/evidencia/paso10/`.
