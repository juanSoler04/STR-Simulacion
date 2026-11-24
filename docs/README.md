# Gu?a de la simulaci?n de ransomworm

Esta es la gu?a del modelo actual, versi?n 11. El proyecto simula c?mo se expande
un ransomworm entre PCs de una red empresarial y permite comparar la velocidad,
el alcance y el impacto del brote seg?n la topolog?a y el estado de actualizaci?n
de los equipos. El malware, los contactos y el cifrado son abstractos: el programa
no ataca equipos ni cifra archivos reales.

## 1. Ejecutar la interfaz

Los comandos se ejecutan desde la ra?z del proyecto, en PowerShell.
Si el entorno ya est? instalado:

```powershell
.\.venv\Scripts\python.exe gui_ransomworm.py
```

Para preparar una instalaci?n nueva con Python y Tkinter:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-gui.txt
.\.venv\Scripts\python.exe gui_ransomworm.py
```

La interfaz usa Tkinter y Canvas; no necesita Jupyter ni Matplotlib.
Las dependencias del modelo est?n en [requirements-gui.txt](../requirements-gui.txt).

## 2. Los tres escenarios

Al abrir, la GUI carga autom?ticamente el primer caso. El selector contiene
?nicamente estos escenarios:

| Caso | Total de PCs | Distribuci?n |
|---|---:|---|
| `30pc-1redes` | 30 | Una subred de 30 |
| `30pc-2redes` | 30 | Dos subredes de 15 |
| `30pc-4redes` | 30 | Cuatro subredes de 8, 8, 7 y 7 |

Cada subred tiene un switch y todas se conectan mediante un router. Los switches
y el router no son equipos infectables. `pc01` es el paciente cero: comienza
infectada, en fase de propagaci?n y desactualizada. Las otras 29 PCs comienzan
sin infecci?n.

Las subredes usan VLAN e IP distintas. El router permite comunicaci?n entre
ellas y las reglas de los casos precargados son permisivas. **Separar PCs en
subredes no garantiza contener el brote**: si existe una ruta permitida y el
servicio es accesible, el worm puede cruzar el router. La topolog?a tambi?n
influye en qu? destinos se consideran locales para la selecci?n del worm.

No se modelan congesti?n, ancho de banda ni demoras adicionales por atravesar
switches o routers. Un recorrido con m?s saltos no consume m?s ticks por s? solo.

## 3. Actualizada y desactualizada

Se supone que una aplicaci?n tiene una falla que permite propagar el worm.
Una PC desactualizada conserva esa falla; una actualizada tiene ese fallo
parcheado. El estado se refiere a esa aplicaci?n y a esa falla espec?fica.

| Estado | Probabilidad de infecci?n por intento elegible |
|---|---|
| Actualizada | 0 % |
| Desactualizada | `prob_infeccion`: 60 % por defecto |

Estar desactualizada no provoca una infecci?n espont?nea. Debe existir un origen
infectado capaz de emitir, haber descubierto el destino y poder contactar su
servicio de propagaci?n. Entonces se realiza el sorteo de infecci?n.

La GUI ofrece **Desactualizadas entre otras PCs (0?1)**. La proporci?n se aplica
a las 29 PCs distintas del paciente cero y se redondea hacia arriba:

- Con `0`, solo `pc01` est? desactualizada; las otras 29 est?n actualizadas.
- Con `0.70`, se eligen `ceil(29 ? 0.70) = 21`, m?s `pc01`: 22 desactualizadas
  y 8 actualizadas en total.
- Con `1`, las 30 est?n desactualizadas.

La selecci?n usa una ordenaci?n estable por identificador, independiente de la
semilla de propagaci?n y de la topolog?a. A igual proporci?n, son las mismas PCs
en los tres casos. Al aumentar la proporci?n se agregan equipos sin cambiar los
que ya estaban seleccionados. No se instalan actualizaciones durante la corrida.

En el c?digo, `vulnerable=True` representa la aplicaci?n desactualizada.
La propiedad `actualizada` es su inversa. La tabla y el detalle del equipo
muestran expl?citamente su estado de actualizaci?n.

## 4. Qu? conoce el worm y c?mo descubre equipos

Cada PC empieza con su propia IP, m?scara y puerta de enlace. **No conoce las
IPs de los dem?s hosts**, y el router no le entrega una lista de equipos.
Cada PC conserva una memoria independiente de direcciones conocidas y consultadas.

En los tres casos, la estrategia de b?squeda prueba direcciones dentro del mismo
rango ciego `10.0.0.0/21`. El rango incluye las subredes posibles y muchas
direcciones vac?as: define d?nde buscar, no qu? PCs existen o est?n disponibles.
El presupuesto predeterminado es de tres consultas por origen emisor y tick.

Cada consulta sigue esta secuencia:

1. Elegir una direcci?n pendiente, excluyendo la propia y las ya conocidas o
   consultadas durante esa infecci?n.
2. Resolver si existe un endpoint y si puede contactarse su servicio SMB,
   considerando enlaces, VLAN, rutas de ida y vuelta y condiciones de acceso.
3. Si SMB resulta accesible, guardar la direcci?n al cierre del tick.
4. Desde el tick siguiente, esa direcci?n puede seleccionarse para un intento
   de infecci?n.

Una consulta fallida consume presupuesto y no incorpora un destino a la memoria.
En esta pol?tica no se repite durante la misma infecci?n, aunque despu?s cambie
la red. Una PC actualizada tambi?n puede descubrirse: el descubrimiento no revela
su vulnerabilidad al selector.

Conocer una IP no garantiza poder alcanzarla despu?s. El acceso se comprueba
nuevamente en cada intento. Una PC reci?n infectada no hereda las direcciones de
su infectante: debe descubrir sus propios objetivos. Limpiar o reinfectar un
equipo tambi?n vac?a su memoria.

El descubrimiento no se puede desactivar desde la GUI. Al cargar configuraciones
antiguas, se descartan las IPs precargadas; un presupuesto de consultas cero pasa
a tres y un rango vac?o se completa con las subredes del escenario. Si no quedan
direcciones pendientes, no se inventan nuevas consultas.

## 5. C?mo se intenta contagiar

Cada PC capaz de propagar puede realizar un intento por tick, por defecto.
Elige entre las direcciones conocidas sin consultar el estado oculto de infecci?n
o actualizaci?n del destino.

Si hay candidatos locales y remotos, la preferencia local predeterminada de
`0.8` da un 80 % de probabilidad de elegir la clase local. Dentro de la clase se
elige una direcci?n uniformemente. Si una clase est? vac?a se utiliza la otra.
Esta preferencia se aplica tanto al descubrimiento como a los intentos.

Un intento contra un destino accesible, desactualizado y a?n no comprometido
usa la probabilidad configurada. Con el valor `0.6`, cada intento elegible tiene
un 60 % de ?xito. Los intentos pueden repetirse en ticks posteriores. Bajo las
mismas condiciones, la probabilidad acumulada tras `k` intentos es:

```text
P(infecci?n tras k intentos) = 1 - (1 - p)^k
p = 0.6: 60 % tras uno, 84 % tras dos y 93.6 % tras tres.
```

La f?rmula cuenta intentos elegibles, no ticks transcurridos. Puede pasar un tick
sin que esa PC sea elegida, o el intento puede ser impedido por la red.
Los porcentajes son supuestos de simulaci?n, no tasas medidas en una empresa.

## 6. Tiempo, infecci?n y cifrado

El tiempo se expresa en **ticks**, ciclos abstractos sin equivalencia calibrada
con segundos o minutos. El tick inicial es `0`.

Las decisiones de un tick usan una foto com?n del estado. Los descubrimientos y
compromisos se aplican al cierre, evitando que un equipo reci?n contagiado
contagie a otro dentro del mismo tick.

Una PC comprometida en el tick `c` entra en estado latente. Con latencia `L`,
pasa a propagaci?n al cierre de `c + L` y puede emitir desde `c + L + 1`, si sus
otras condiciones lo permiten. La latencia predeterminada es de un tick.

El cifrado ocurre tras `tiempo_t` ticks desde el compromiso, 20 por defecto.
El tick que alcanza esa demora todav?a usa el estado previo para decidir
contactos. El cifrado no elimina el worm. Por defecto, una PC ya cifrada no
emite en ticks posteriores; la opci?n **Cifrado contin?a propagando** permite
mantener esa actividad si sigue disponible y sin aislamiento.

La infecci?n y el da?o se mantienen por separado: eliminar el worm no restaura
los datos autom?ticamente.

## 7. Estados que se muestran

La PC guarda por separado infecci?n, actualizaci?n, aislamiento, disponibilidad
y cifrado. La etiqueta visual resume esos atributos:

| Etiqueta | Significado |
|---|---|
| Actualizado | Sin infecci?n y con la falla parcheada; clave interna `SANO` |
| Desactualizado | Sin infecci?n y con la falla presente; clave interna `VULNERABLE` |
| Latente | Infectada, esperando el fin de la latencia |
| Infectado | En fase de propagaci?n |
| Bloqueado | Afectada por el cifrado simulado |
| Cuarentena | Aislada; puede conservar la infecci?n |
| Eliminado | Infecci?n eliminada; no implica restauraci?n de datos o actualizaci?n |

La prioridad visual es bloqueado, cuarentena, latencia, infecci?n, eliminado y,
por ?ltimo, actualizado/desactualizado. Por eso la tabla muestra atributos
independientes: una etiqueta no describe todo el estado de la PC.

**La defensa autom?tica est? deshabilitada siempre.** El motor no ejecuta
antivirus, detector, aislamiento, cortes, limpieza ni campa?as de parcheo
autom?ticos, aunque un escenario antiguo o par?metros heredados los soliciten.
La API conserva eventos manuales para controles de pruebas; estos pueden generar
estados de cuarentena o eliminaci?n, pero no ocurren espont?neamente en los tres
casos de la GUI.

## 8. Usar la GUI y sus par?metros

1. Elegir uno de los tres casos y pulsar **Cargar experimento**.
2. Ajustar par?metros y pulsar **Aplicar y reiniciar**. Esto borra el historial
   actual y vuelve a generar el estado inicial.
3. Usar **Iniciar**, **Avanzar un tick**, **Pausar** o **Completar hasta horizonte**.
4. Seleccionar una PC para ver su detalle y revisar **Eventos** para distinguir
   descubrimientos, intentos, compromisos y cifrado.

| Par?metro | Valor inicial del caso | Efecto |
|---|---:|---|
| Semilla | 42 | Permite repetir los sorteos bajo igual configuraci?n |
| Desactualizadas entre otras PCs | 0.70 | Proporci?n entre las 29 PCs no iniciales |
| Infecci?n por intento | 0.60 | Probabilidad contra una PC desactualizada elegible |
| Ciclos hasta el bloqueo | 20 | Demora desde compromiso hasta cifrado |
| Latencia | 1 | Demora antes de entrar en propagaci?n |
| Consultas por origen/tick | 3 | M?ximo de consultas de descubrimiento |
| Intentos por origen/tick | 1 | M?ximo de intentos hacia direcciones conocidas |
| Preferencia por subred local | 0.8 | Preferencia por destinos locales si hay ambas clases |
| Horizonte de la GUI | 400 | Cierre de la corrida; admite 1 a 10000 ticks |
| Intervalo entre ticks | 600 ms | Velocidad de animaci?n; no cambia el tiempo del modelo |

Cargar un caso restablece sus valores. Los par?metros de probabilidad y proporci?n
van de cero a uno. El descubrimiento debe tener al menos una consulta por tick;
los intentos pueden quedar en cero para observar solo descubrimiento.

Los casos cargados conservan el horizonte aunque desaparezca la actividad del
worm, para medir tambi?n el trabajo leg?timo. Sin esa opci?n, la pausa autom?tica
por falta de actividad prevista no garantiza que se haya eliminado la infecci?n.

Las vistas son **Simulaci?n**, **Equipo**, **Reglas**, **Eventos**, **Resultados**
y **Velocidad de propagaci?n**. La cantidad de PCs del caso se muestra como dato
sin edici?n. Los escenarios JSON personalizados tambi?n pueden abrirse; la GUI
aplica su control de desactualizaci?n al estado inicial y mantiene deshabilitada
la defensa autom?tica.

## 9. Trabajo leg?timo, da?o y m?tricas

Cada PC genera una solicitud SMB por tick hacia la siguiente PC del inventario,
con retorno desde la ?ltima hacia la primera. Las solicitudes se resuelven en
ese tick como completadas o fallidas. Cada PC tiene diez unidades abstractas de
datos locales. El cifrado puede da?ar esos recursos y afectar el trabajo.

Las m?tricas principales permiten distinguir velocidad, alcance y costo:

| M?trica | Lectura |
|---|---|
| Comprometidos acumulados | PCs que estuvieron comprometidas alguna vez, incluyendo `pc01`; no disminuye por limpieza |
| Nuevos compromisos por tick | Aumento del acumulado; en `t=0` se registra cero |
| Tiempo al 25 % y al 50 % | Primer tick con al menos 8 o 15 PCs comprometidas, respectivamente |
| Alcance final | Comprometidos acumulados / 30 al cierre |
| Pico de nuevos compromisos | M?ximo n?mero de compromisos nuevos en un tick |
| Trabajo completado | Solicitudes completadas / generadas; sin demanda se informa no aplicable |
| Da?o acumulado | Unidades abstractas de datos da?adas al menos una vez |
| Actualizadas/desactualizadas iniciales | Distribuci?n del estado de parcheo al comenzar |

Los res?menes tambi?n admiten el primer compromiso de un servidor cr?tico.
Los tres casos actuales no tienen servidores, por lo que esa medida no aplica.

Un umbral no alcanzado se guarda como `null` con indicador de censura, nunca
como cero ni como el horizonte. En la tabla, `NR` significa no alcanzado durante
la observaci?n y `NA`, no aplicable. El gr?fico de impacto permite ver infecci?n,
cifrado, trabajo y disponibilidad; el gr?fico de estados usa las etiquetas
visuales. Disponibilidad local no garantiza que una solicitud alcance su destino.

## 10. Exportar y comparar

**Exportar historial CSV** guarda los conteos visuales y estados/configuraciones
de cada tick. **Exportar corrida cient?fica** crea una carpeta nueva con:

| Archivo | Contenido |
|---|---|
| `configuracion.json` | Escenario efectivo, par?metros, semilla, versiones y estado de actualizaci?n |
| `estados.json` | Estados de cierre, incluido el tick inicial |
| `eventos.jsonl` | Descubrimientos, intentos, compromisos, solicitudes y da?o |
| `serie.json` / `serie.csv` | M?tricas por tick |
| `resumen.json` | M?tricas finales, tiempos y distribuci?n inicial de actualizaciones |
| `pendientes.json` | Estado pendiente al cerrar |
| `manifiesto.json` | Identidad y hashes de los archivos de la corrida |

Una exportaci?n antes del horizonte es una captura parcial y lo declara en la
configuraci?n. Los campos heredados de defensa se conservan para compatibilidad
de formato; no significan que haya un agente defensivo activo.

En **Velocidad de propagaci?n**, agregar hasta cinco carpetas de corridas
cient?ficas. Las curvas superponen el porcentaje comprometido acumulado por tick.
La vista exige igual inventario, semilla, paciente cero, horizonte y versi?n del
motor. Cada curva es una corrida individual, no una media de r?plicas.

Para comparar topolog?as, mantener iguales la proporci?n de desactualizadas,
las PCs seleccionadas, el paciente cero y los dem?s par?metros. Para comparar
actualizaciones, conservar la topolog?a y cambiar solo la proporci?n. Repetir
con varias semillas permite observar variabilidad. Ninguna mejora se presume
antes de ver los resultados.

## 11. Ejecutar una campa?a por consola

La campa?a preparada ejecuta los tres casos con horizonte 200 y semillas
42, 43, 44, 45 y 46: quince corridas en total.

```powershell
.\.venv\Scripts\python.exe herramientas/ejecutar_experimentos.py --campana campanas/comparacion_30pc.json --salida resultados/comparacion_30pc
```

Se pueden editar par?metros, semillas y horizonte en
[campanas/comparacion_30pc.json](../campanas/comparacion_30pc.json). Las carpetas de
cada intento completo contienen los mismos artefactos cient?ficos que la GUI.
Usar una carpeta de salida nueva si cambian fuentes, par?metros o entorno; el
sistema de reanudaci?n evita mezclar configuraciones diferentes.

## 12. C?digo, comprobaciones y l?mites

| Archivo | Responsabilidad |
|---|---|
| [mvp_ransomworm.py](../mvp_ransomworm.py) | Motor, fases, tiempo y resoluci?n de estados |
| [escenarios_comparacion.py](../escenarios_comparacion.py) | Construcci?n de los tres casos de 30 PCs |
| [actualizaciones.py](../actualizaciones.py) | Distribuci?n estable de PCs desactualizadas |
| [propagacion.py](../propagacion.py) | Descubrimiento, selecci?n y contagio |
| [conectividad.py](../conectividad.py) | VLAN, rutas y conexi?n de ida y vuelta |
| [modelo_agentes.py](../modelo_agentes.py) | PCs, switches y routers |
| [actividad_empresarial.py](../actividad_empresarial.py) | Solicitudes leg?timas y da?o abstracto |
| [metricas.py](../metricas.py) | Reconstrucci?n de m?tricas desde estados y eventos |
| [experimentos.py](../experimentos.py) | Corridas, exportaciones y reproducibilidad |
| [gui_ransomworm.py](../gui_ransomworm.py) / [gui_paneles.py](../gui_paneles.py) | Interfaz y comparaci?n de resultados |
| [defensor.py](../defensor.py) | Adaptador pasivo usado por el motor; la implementaci?n defensiva heredada no se instancia |

Para ejecutar las pruebas, incluida la integraci?n con Tkinter:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s test -q
```

El modelo sirve para comparar escenarios bajo supuestos controlados. No predice
cu?ntos minutos tardar?a un ataque real: faltan calibraci?n temporal, tiempos de
protocolo, congesti?n y otros mecanismos de propagaci?n. La selecci?n de rangos,
la preferencia local, los presupuestos, el parcheo binario y las probabilidades
son supuestos expl?citos que influyen en los resultados.

Los datos heredados en `docs/evidencia/` corresponden a versiones anteriores y
no validan el motor actual ni deben mezclarse con sus nuevas corridas. Esta gu?a
reemplaza la documentaci?n explicativa anterior.
