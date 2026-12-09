# Abrir la GUI del simulador

Desde la raíz del proyecto, en PowerShell:

```powershell
.\.venv\Scripts\python.exe main.py
```

Para una instalación nueva con Python y Tkinter:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
.\.venv\Scripts\python.exe main.py
```

La GUI usa Tkinter y Canvas; no necesita Jupyter ni Matplotlib. El script de
gráficos estadísticos sí requiere Matplotlib como dependencia opcional.

## Sobre el simulador

El modelo actual, versión 12, estudia cómo se expande un ransomworm según la
topología y el estado de actualización de las PCs. Los casos precargados tienen
**100 PCs**. Los contactos, el malware y el cifrado son abstractos: el programa
no ataca equipos ni cifra archivos reales.

## Los tres escenarios

| Caso | Distribución |
|---|---|
| `100pc-1redes` | Una subred con 100 PCs |
| `100pc-2redes` | Dos subredes con 50 PCs cada una |
| `100pc-4redes` | Cuatro subredes con 25 PCs cada una |

La GUI abre el primer caso. Cada subred tiene un switch y se conecta al router
por una interfaz propia. Switches y router no son infectables. `pc01` empieza
infectada, propagando y desactualizada; las otras 99 PCs no tienen infección.

Las subredes usan VLAN e IP diferentes, pero el router permite comunicación
entre ellas. Las reglas de los casos son permisivas. **Separar en subredes no
garantiza detener el brote**: si hay ruta y servicio accesible, el worm puede
cruzar el router. También cambia qué destinos se consideran locales al elegir.
No se simulan congestión, ancho de banda ni demoras adicionales por salto.

## Actualizaciones y probabilidad de infección

La falla simulada pertenece a una aplicación. Una PC desactualizada conserva
esa falla; una actualizada la tiene parcheada:

| Estado | Probabilidad por intento elegible |
|---|---|
| Actualizada | 0 % por esta vía |
| Desactualizada | `prob_infeccion`, 60 % por defecto |

Estar desactualizada no produce contagio espontáneo. El worm debe descubrir el
destino, poder contactar su servicio y realizar un intento elegible.

**Desactualizadas entre otras PCs (0–1)** aplica una proporción a las 99 PCs
distintas del paciente cero, redondeando hacia arriba:

- Con `0`, solo `pc01` está desactualizada; las otras 99 están actualizadas.
- Con `0.70`, se eligen `ceil(99 × 0.70)=70`, más `pc01`: 71 desactualizadas
  y 29 actualizadas en total.
- Con `1`, las 100 PCs están desactualizadas.

Se usa una ordenación estable por identificador, independiente de topología y
semilla. Aumentar la proporción agrega PCs sin reemplazar las ya seleccionadas.
No se instalan actualizaciones durante una corrida. El campo interno
`vulnerable=True` representa desactualización; `actualizada` es su inversa.

## Defensa automática deshabilitada siempre

El motor utiliza un adaptador pasivo, no un antivirus activo: no observa, alerta,
aísla, corta, limpia, restaura ni parchea automáticamente. Los escenarios y
parámetros antiguos no pueden reactivar esas funciones. La GUI no ofrece sus
controles. La API conserva acciones manuales para pruebas, pero los tres casos
no las generan por su cuenta.

## Descubrimiento obligatorio

Cada PC dispone de su propia IP, máscara y puerta de enlace, **sin conocer las
IPs de los demás hosts**. El router no entrega un inventario de equipos.

Los tres casos prueban direcciones del mismo rango ciego `10.0.0.0/21`, que
incluye direcciones ocupadas y vacías. Define dónde buscar, no qué hosts existen.
Cada origen emisor puede realizar tres consultas por tick, por defecto:

1. Elegir direcciones pendientes, excluyendo la propia, conocidas y ya consultadas.
2. Comprobar existencia, servicio SMB, enlaces, VLAN y ruta de ida y vuelta.
3. Guardar la dirección al cierre si el servicio es accesible.
4. Poder intentar infectarla desde el tick siguiente.

Una consulta fallida consume presupuesto y no se repite en esa infección,
aunque cambie el acceso después. Una PC actualizada también puede descubrirse:
el selector no aprende su vulnerabilidad. El acceso se comprueba de nuevo en
cada intento.

La memoria es independiente por origen. Un recién infectado no hereda las
direcciones de su infectante; debe descubrir sus propios objetivos. Limpiar o
reinfectar también vacía la memoria. Sin direcciones pendientes no se inventan
consultas. Una PC latente, aislada o sin capacidad de emitir no escanea.

Al cargar configuraciones antiguas se descartan direcciones precargadas; cero
consultas pasa a tres y un rango vacío se completa con las subredes del escenario.
La GUI exige al menos una consulta por tick.

## Selección y contagio

Por defecto, cada emisor intenta contagiar una dirección conocida por tick,
sin consultar antes el estado oculto de infección o actualización del objetivo.
Si hay destinos locales y remotos, la preferencia `0.8` da un 80 % de
probabilidad de elegir la clase local; dentro de ella la elección es uniforme.
Si una clase está vacía se usa la otra. Esto se aplica también al descubrimiento.

Un destino accesible, desactualizado y susceptible se compromete según el
sorteo de `prob_infeccion`. Los intentos pueden repetirse en ticks posteriores.
Con probabilidad constante `p`, tras `k` intentos elegibles la probabilidad
acumulada es `1-(1-p)^k`. Con `p=0.6`: 60 %, 84 % y 93,6 % tras uno, dos y tres.
Son intentos, no ticks: una PC puede no ser elegida o resultar inaccesible.
Los valores son supuestos del modelo, no tasas medidas en una empresa real.

## Tiempo, latencia y cifrado

Un **tick** es un ciclo abstracto sin equivalencia calibrada en segundos o
minutos. El estado inicial es `t=0`. Las decisiones usan una foto común y sus
efectos se aplican al cierre: un recién infectado no contagia en el mismo tick.

Una PC comprometida en `c` entra en latencia. Con demora `L`, pasa a propagación
al cierre de `c+L` y puede emitir desde `c+L+1` si sigue habilitada.
La latencia predeterminada es un tick.

El cifrado ocurre a los 20 ticks del compromiso, por defecto. Ese tick aún
decide contactos con el estado previo. Después deja de emitir, salvo que se
active **Cifrado continúa propagando**. Cifrar no elimina la infección y limpiar
no restaura datos automáticamente.

## Estados de una PC

Infección, actualización, aislamiento, disponibilidad y cifrado se guardan por
separado. La etiqueta visual resume esos atributos:

| Etiqueta | Significado |
|---|---|
| Actualizado | Sin infección y con la falla parcheada; clave interna `SANO` |
| Desactualizado | Sin infección y susceptible; clave interna `VULNERABLE` |
| Latente | Infectada, esperando para propagar |
| Infectado | En fase de propagación |
| Bloqueado | Afectada por el cifrado simulado |
| Cuarentena | Aislada mediante controles manuales |
| Eliminado | Infección eliminada mediante controles manuales |

La prioridad visual es bloqueado, cuarentena, latente, infectado, eliminado y
actualizado/desactualizado. La tabla conserva los atributos independientes.
Cuarentena y eliminación no aparecen automáticamente en estos escenarios.

## Usar la GUI y sus parámetros

Elegir un caso y pulsar **Cargar experimento**. Editar parámetros y usar
**Aplicar y reiniciar**, que borra el historial. Luego usar **Iniciar**,
**Avanzar un tick**, **Pausar** o **Completar hasta horizonte**.

| Parámetro | Valor inicial |
|---|---:|
| Semilla | 42 |
| Desactualizadas entre otras PCs | 0.70 |
| Infección por intento elegible | 0.60 |
| Consultas por origen/tick | 3 |
| Intentos por origen/tick | 1 |
| Preferencia local | 0.8 |
| Latencia | 1 tick |
| Ciclos hasta el bloqueo | 20 ticks |
| Horizonte de la GUI | 400 ticks |
| Intervalo de animación | 600 ms; no cambia los sorteos ni el tiempo del modelo |

Cargar un caso restablece valores. Probabilidades y proporciones van de cero a
uno. Los intentos pueden ser cero para observar solo descubrimiento. El horizonte
admite de 1 a 10000 ticks.

Las vistas son **Simulación**, **Equipo**, **Reglas**, **Eventos**, **Resultados**
y **Velocidad de propagación**. Seleccionar una PC permite consultar sus
atributos y conocimientos; los eventos separan descubrimientos de intentos.
Los casos conservan el horizonte para seguir midiendo trabajo. Una pausa por
falta de actividad prevista no garantiza limpieza.
La GUI también abre JSON personalizados, aplica el control de desactualización
y mantiene la defensa automática deshabilitada.

## Trabajo y métricas

Cada PC genera una solicitud SMB por tick hacia la siguiente PC del inventario,
con retorno desde la última a la primera. Se resuelve como completada o fallida
en ese tick. Cada equipo posee diez unidades abstractas de datos locales,
que pueden dañarse por el cifrado.

| Métrica | Interpretación |
|---|---|
| Comprometidas acumuladas | Comprometidas alguna vez, incluyendo el paciente cero |
| Nuevos compromisos | Aumento por tick; en `t=0` se registra cero |
| Tiempo al 25 % / 50 % | Primer tick con 25 o 50 PCs comprometidas |
| Alcance final | Comprometidas acumuladas / 100 |
| Pico de contagios | Máximo de nuevos compromisos en un tick |
| Trabajo completado | Solicitudes completadas / generadas; no aplicable sin demanda |
| Daño acumulado | Unidades dañadas al menos una vez |
| Actualizadas/desactualizadas iniciales | Distribución del parcheo al comenzar |

No hay servidores en estos casos: el tiempo al primer servidor crítico no aplica.
Un tiempo no observado se guarda como `null` con indicador de censura, nunca
como cero o el horizonte. `NR` significa no alcanzado; `NA`, no aplicable.

## Exportar y comparar

**Exportar historial CSV** guarda conteos y estados/configuraciones por tick.
**Exportar corrida científica** crea una carpeta con configuración, estados,
eventos, series, resumen, pendientes y manifiesto con hashes. Si se exporta antes
del horizonte, se identifica como captura parcial. Los campos heredados de
defensa son compatibilidad de formato, no funciones activas.

**Velocidad de propagación** superpone hasta cinco corridas. Exige igual
inventario, semilla, paciente cero, horizonte y versión. Para comparar topologías,
conservar el parcheo y otros parámetros; para comparar actualizaciones, conservar
la topología. Repetir semillas permite observar variabilidad. Cada curva de la
GUI es una corrida individual, no una media de réplicas.

## Campañas y matriz de resultados

La campaña general ejecuta los tres casos con cinco semillas y horizonte 400:

```powershell
.\.venv\Scripts\python.exe main.py experimentos --campana campanas/comparacion_100pc.json --salida resultados/comparacion_100pc
```

La comparación específica utiliza 15, 30 o 45 PCs actualizadas sobre 100,
dejando 85, 70 o 55 susceptibles, incluido `pc01`. Los conjuntos de parches
son los mismos entre topologías y están anidados.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-analisis.txt
.\.venv\Scripts\python.exe main.py actualizaciones --salida resultados/comparacion_actualizaciones --replicas 30 --horizonte 400 --trabajadores 6
```

El script genera matriz PNG/PDF, resúmenes y corridas CSV, series y un manifiesto
con diseño, semillas y hashes de fuentes. Requiere una carpeta de salida nueva.
Los tiempos son medianas **solo entre las corridas que alcanzaron el objetivo**,
acompañadas por cantidad de logros sobre el total; no son tiempos garantizados.
Infectar 100 PCs es imposible con equipos parcheados en este modelo, por lo que
también se mide el tiempo hasta todas las susceptibles.

Si todos los infectados ya se cifraron y no hay eventos que los reactiven, el
acumulado no puede aumentar. El script completa esa trayectoria constante hasta
el horizonte y registra desde qué tick aplica esta continuación exacta.
No extrapola estadísticas de trabajo legítimo.

## Código y comprobaciones

| Archivo | Función |
|---|---|
| [mvp_ransomworm.py](../source/mvp_ransomworm.py) | Motor, tiempo y estados |
| [escenarios_comparacion.py](../source/escenarios_comparacion.py) | Topologías |
| [actualizaciones.py](../source/actualizaciones.py) | Distribución inicial de desactualizadas |
| [propagacion.py](../source/propagacion.py) | Descubrimiento, selección y contagio |
| [conectividad.py](../source/conectividad.py) | VLAN y rutas de ida y vuelta |
| [modelo_agentes.py](../source/modelo_agentes.py) | PCs, switches y routers |
| [actividad_empresarial.py](../source/actividad_empresarial.py) | Trabajo y daño |
| [metricas.py](../source/metricas.py) | Reconstrucción de métricas |
| [experimentos.py](../source/experimentos.py) | Exportación y reproducibilidad |
| [main.py](../main.py) / [gui_paneles.py](../source/gui_paneles.py) | Interfaz |
| [defensor.py](../source/defensor.py) | Adaptador pasivo del motor |

Pruebas, incluida integración con Tkinter:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s test -q
```

El modelo compara supuestos controlados, no minutos de un ataque real. No
representa protocolos, congestión u otras vías de infección. Rangos, presupuestos,
preferencias, parcheo binario y probabilidades influyen en los resultados.
Variar semillas no explora otras ubicaciones de parches salvo que se modifique
el diseño. En `docs/evidencia/` solo se conservan referencias usadas por las pruebas y
evidencia de topolog?as. Los resultados finales est?n en `resultados_07_11/`. Esta es la única guía vigente.

## Comparar actualizacion automatica

La pestana **Actualizacion automatica** permite comparar porcentajes exactos de PCs con actualizacion automatica en 1, 2 y 4 redes, con replicas y semillas comunes. Ver [instrucciones y lectura de resultados](comparacion_automatica.md).
