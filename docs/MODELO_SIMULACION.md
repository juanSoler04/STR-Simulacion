# Contrato experimental del modelo

Versión 1 — 22 de noviembre de 2026. Entregable documental del paso 1 del
[plan de proyecto](PLAN_PROYECTO_EXPERIMENTOS.md). Especifica el modelo objetivo;
no acredita que sus mecanismos estén implementados. La línea de base del paso 0
está registrada en [VALIDACION.md](VALIDACION.md).

## Alcance y unidad de observación

Simulación abstracta de propagación por vulnerabilidades y defensa de una red
empresarial. No ejecuta malware, exploits, tráfico de ataque ni cifrado real.
La unidad experimental es una corrida con escenario, intervención, configuración,
paciente cero, semillas y versión registrados. El tiempo se expresa en ticks,
sin equivalencia con segundos hasta disponer de calibración.

El inventario base previsto tiene 28 endpoints: 24 estaciones departamentales,
3 servidores y una estación técnica. Switches y routers no son endpoints
infectables. El denominador N incluye todos los endpoints iniciales, aunque
después queden aislados o indisponibles; no se elimina población para mejorar
una proporción. No habrá altas ni bajas de inventario en las comparaciones base.

## Preguntas y comparaciones

En todas las filas se informan las dos métricas primarias por separado, junto
con daño y costo de servicio. Una defensa puede reducir propagación y empeorar
disponibilidad; no se presume una mejora en cada corrida.

| ID | Pregunta e intervención | Control | Métrica adicional | Supuesto que debe conservarse |
|---|---|---|---|---|
| E0 | ¿Cuál es el alcance sin medidas? Paciente cero en cada departamento | Sin infección, para comprobar servicio y ausencia de contagio espontáneo | Brote extenso, daño, alcance departamental | Misma carga y red; reglas permisivas, sin respuesta ni parcheo |
| E1 | ¿Cuánto cambia al parchear 25/50/75/100 %? | E0, cobertura 0 % | Compromisos secundarios, daño | Paciente cero ya comprometido; parchear no lo limpia; coberturas anidadas |
| E2 | ¿Cuánto aporta bloquear el servicio de propagación entre estaciones? | E0 | Solicitudes fallidas por regla | Se conservan servicios, permisos y cables |
| E3 | ¿Cuánto aportan reglas entre segmentos necesarias por rol, solas y con E2? | E0 y E2 respectivamente | Alcance por departamento y servidores | Misma topología física, VLAN y subredes; solo cambian reglas |
| E4 | ¿Cómo afectan detección y aislamiento con demoras 1/3/5 y capacidad 1/3? | E0, respuesta apagada | Detección, contención, cola y aislamiento de sanos | Detector con observación parcial; cobertura, ventana y umbral constantes |
| E5 | ¿Cómo interactúan parcheo, E2 y respuesta? Factorial 2×2×2 | Celda sin medidas y contrastes entre celdas | Interacciones en compromisos y servicio | Parcheo 0/75 %; una respuesta congelada tras el piloto |
| E7 | ¿Qué aporta el corte temporal de switches? | Sin corte y aislamiento de PC | Servicio perdido y sanos afectados | Mismo detector; duración y reapertura explícitas |
| E8 | ¿Qué aporta priorizar por criticidad o conectividad frente a FIFO? | FIFO | Daño en activos críticos y espera | Igual cobertura, demora y capacidad; sin consultar infección oculta |
| E9 | ¿Qué cambia con aprendizaje local frente a política fija y heurística? | Política fija; heurística como segundo control | Estrategias elegidas y rechazos | Misma información, presupuesto y restricciones; no se exige superioridad |

E6, por credenciales, es posterior al alcance académico completo y necesita
una línea de base propia. No se mezclará con E0–E5 para atribuir efectos.

## Métricas primarias

**Compromiso acumulado:** C(T)/N, donde C(T) es la cantidad de identificadores
de endpoints que estuvieron comprometidos al menos una vez entre t=0 y T,
incluyendo el paciente cero. Reinfecciones no vuelven a sumarlos. Se informa
también C(T)−C(0) como conteo de compromisos secundarios. Parcheo, aislamiento,
limpieza y cifrado no reducen C(T).

**Trabajo legítimo completado:** L_ok(T)/L_generado(T). Se cuentan solicitudes
programadas para ticks 1…T, incluso si el origen está aislado o indisponible.
Cada solicitud tiene ID, origen, destino, servicio, tick y un resultado terminal.
En esta primera abstracción se resuelve en su tick: completada o fallida con
motivo, sin reintentos implícitos ni colas de solicitudes. Si se incorporan,
requerirán nueva versión del contrato. Con cero solicitudes el resultado es
no aplicable, nunca 100 %. La demanda se genera independientemente del ataque
y se conserva entre variantes. Se informa además por rol y servicio.

Las dos proporciones no se agregan en una puntuación ni se ponderan para elegir
una defensa. El horizonte de trabajo debe ser igual entre variantes, aunque
la infección se extinga antes.

## Métricas secundarias y eventos

| Medida | Definición |
|---|---|
| Pico de infección | Máximo de endpoints con infección presente, incluidos latentes y aislados; registrar aparte propagadores y primer tick del máximo |
| Daño | Unidades abstractas de datos afectadas únicas / unidades iniciales; daño local y compartido separados, sin doble conteo del mismo recurso |
| Daño crítico | Conteo de activos críticos afectados y daño ponderado por criticidad fijada antes de la corrida |
| Indisponibilidad | Suma de endpoint-ticks fuera de servicio; separar sanos y comprometidos, causa defensiva y daño |
| Costo de respuesta | Acciones por tipo, endpoint-ticks de aislamiento y switch-ticks de corte; sin convertir a dinero |
| Intentos y rechazos | Conteo por origen, servicio y motivo; distinguir contacto denegado de intento elegible fallido |
| Detección y respuesta | Demora desde compromiso hasta primera alerta válida y desde alerta hasta aislamiento efectivo; omitidos y falsos positivos separados |
| Extinción | Primer tick sin infección presente, incluida latencia; no equivale a restauración del servicio |

Registrar estado inicial t=0 y resultados al cierre de cada tick. Los futuros
eventos deben permitir reconstruir compromisos, solicitudes, daño y acciones
con identificadores estables. El paso 2 implementa las fases y precedencias
descritas a continuación; el historial del paso 0 conserva el motor anterior.

## Brote extenso y contención

**Brote extenso:** C(t)/N ≥ 0,25 en cualquier tick. Equivale a C(t) ≥ ceil(N/4);
con 28 endpoints, al menos 7 comprometidos únicos. Incluye al paciente cero.
Se registra indicador por corrida y primer tick del cruce; la frecuencia entre
réplicas se informa con incertidumbre. El umbral es sintético y previo a resultados.

**Contención estructural:** al cierre del tick no existe un contacto autorizado
capaz de producir un nuevo compromiso desde algún endpoint con infección
presente, bajo la configuración vigente. Se consideran también latentes que
podrían propagar tras su latencia; exigir destino susceptible, servicio,
vulnerabilidad, ruta, permisos y probabilidad de éxito mayor que cero. Para este
diagnóstico se evalúan contactos potenciales, sin limitarse al destino sorteado
ni al conocimiento actual del atacante. Es una métrica del evaluador, no
información disponible para el defensor.

Se registra la condición en cada tick, su primera aparición mientras hay
infección y sus pérdidas posteriores. Una reapertura o nueva vulnerabilidad
puede romperla. Solo se denomina sostenida hasta T si no vuelve a perderse
en el intervalo observado; no se afirma permanencia futura. Sin infección
se registra extinción, evitando presentar contención como intervención exitosa.
Los tiempos no observados se guardan como ausentes con indicador de censura,
no como cero ni como el horizonte. Extinción, contención, limpieza y recuperación
del servicio son resultados diferentes.

## Reproducción y decisiones previas a campañas

Conservar inventario, paciente cero, vulnerabilidades iniciales, demanda y todos
los parámetros ajenos a la intervención. Materializar ordenaciones de parcheo
y fuentes aleatorias por proceso; compartir una semilla sola no garantiza
emparejamiento de eventos. Conservar corridas con y sin brote, fallidas y censuradas,
indicando su estado; los fallos de ejecución no se interpretan como cero daño.

El piloto previsto es de 30 semillas por configuración y 200 ticks. Semillas
finales distintas; tamaño final, horizonte, detector y niveles aún pendientes
deben congelarse en un manifiesto antes de la evaluación. Cambios motivados por
errores o costo se registran con versión y justificación; no ajustar parámetros
para obtener curvas o ganadores deseados. Los resultados son condicionales a
supuestos sintéticos, sin predicción cuantitativa de una empresa real.

## Estado de aceptación

Las preguntas tienen intervención, control, métricas y supuestos identificados;
las definiciones y el [registro de parámetros](PARAMETROS.md) constituyen la
primera versión del contrato del paso 1. Su implementación y validación quedan
para los pasos siguientes. Los parámetros marcados pendientes y los mecanismos a
implementar impiden declarar una campaña lista para ejecución.

## Semántica implementada en el paso 2 — motor v2

Cada PC mantiene atributos independientes:

| Atributo | Valores y significado |
|---|---|
| `infeccion` | `LIMPIO`, `LATENTE`, `PROPAGANDO`, `ELIMINADO`; los dos centrales indican infección presente |
| `vulnerabilidades` | Diccionario por mecanismo; inicialmente solo `worm`, booleano; parchear lo desactiva sin limpiar infección |
| `aislado` | Bloquea emisión y recepción de contagios; no detiene progresión local, no elimina infección ni vulnerabilidad |
| `disponible` | Disponibilidad operativa del endpoint; si es falsa impide emitir y recibir; no modifica infección, aislamiento o cifrado |
| `cifrado` | Daño local abstracto; no limpia infección ni cambia por sí solo la disponibilidad operativa. El daño afecta al servicio aunque el proceso del endpoint siga ejecutándose; trabajo legítimo se incorpora en paso 6 |
| `comprometido_en` | Tick de último compromiso; se reinicia al reinfectarse |

La proyección `state` es de solo lectura y sirve para colores y conteos
exclusivos de la GUI: cifrado → BLOQUEADO, aislamiento → CUARENTENA, luego
LATENTE/INFECTADO/ELIMINADO y finalmente VULNERABLE/SANO. No permite inferir
infección real a partir del color: un cifrado puede seguir infectado y aislado.
La tabla, el contador de infección, `model.historia` y `equipos_json` del CSV
conservan los atributos independientes. Los CSV incluyen `version_modelo=2`.

Para cada tick t (el inicial es 0):

1. Aplicar los eventos programados para t en orden de inserción; en escrituras
   contradictorias sobre un mismo atributo prevalece la última. Una restauración
   no reconecta ni limpia; una limpieza no restaura, reconecta o parchea.
2. Capturar una instantánea inmutable de todos los endpoints.
3. Decidir contactos y detección provisional leyendo exclusivamente esa foto.
   Solo emiten los que ya están PROPAGANDO, disponibles y sin aislamiento.
   Los destinos deben estar LIMPIO/ELIMINADO, vulnerables, disponibles, sin
   cifrado ni aislamiento. Sigue usándose conectividad física heredada; servicios,
   reglas dirigidas y presupuesto de intentos corresponden a pasos 4–5.
4. Resolver juntos progresión local, nuevos compromisos y alertas. Registrar
   cada compromiso una vez aunque varios contactos tengan éxito. Una alerta
   provisional agenda aislamiento para t+1; no cancela contactos de t.
5. Registrar eventos y foto final en `historia`, sin consumir aleatoriedad.

Un compromiso al cierre de c entra LATENTE. Al cierre de c+latencia pasa a
PROPAGANDO; su primer contacto posible es c+latencia+1, porque las decisiones
leen la foto previa. La latencia mínima es 1. El paciente cero predeterminado
ya está PROPAGANDO en t=0. Un escenario explícito puede iniciarlo LATENTE.
El cifrado ocurre al cierre de c+tiempo_t, incluso estando aislado o latente;
no cancela contactos decididos en ese tick. `propaga_cifrado=False` impide
emisión desde el siguiente tick; con True la permite, siempre que esté disponible
y sin aislamiento. Si coincide fin de latencia y cifrado se registran ambos.

Ejemplo de aceptación con contactos lógicos A↔B↔C, latencia=1 y éxito=1:

| Cierre | A | B | C |
|---|---|---|---|
| 0 | PROPAGANDO | LIMPIO vulnerable | LIMPIO vulnerable |
| 1 | PROPAGANDO | LATENTE | LIMPIO vulnerable |
| 2 | PROPAGANDO | PROPAGANDO | LIMPIO vulnerable |
| 3 | PROPAGANDO | PROPAGANDO | LATENTE |

La prueba utiliza un doble de contactos en `test/test_fases.py`: no introduce
reenvío físico por PCs, que contradice el modelo de una interfaz por equipo.
La futura política de red reemplazará ese doble con permisos declarativos.

`estado_inicial` permite configurar todos los endpoints por identificador;
omitir un atributo usa LIMPIO, no vulnerable, disponible, sin aislamiento ni
cifrado. Si se proporciona el diccionario, debe contener todos los endpoints;
no se mezcla silenciosamente con el caso didáctico. Sin él, computadora1 inicia
propagando, computadora2 y 3 son vulnerables, y el resto sortea vulnerabilidad
una sola vez con `prob_vulnerabilidad`. No hay vulnerabilidad espontánea por tick.

`programar(tick, accion, equipo, valor=None)` admite `vulnerabilidad`
(booleano para worm), `parchear`, `aislar`, `reconectar`, `limpiar`, `restaurar`
y `disponibilidad` (booleano). Solo acepta ticks futuros enteros. Limpiar sin
parchear permite reinfección ese mismo tick si queda contacto elegible; evitarlo
requiere programar también parcheo o aislamiento. Restaurar sin limpiar permite
que el daño reaparezca al resolver el tick si ya venció la demora de cifrado.

Los sorteos usan SHA-256 de versión, semilla entera, proceso e identidad del
evento. Se separan `inicializacion`, `contacto` y `deteccion`; contactos usan
tick, origen y destino. Consumir `model.random` o consultar la vista no altera
estas decisiones. Invertir el recorrido no reasigna sorteos a eventos distintos.
Con seed=None se genera y expone una semilla en `model.semilla` para registrarla.
No se promete conservar las trayectorias aleatorias del motor v1.

`prob_defensa_it` sigue siendo un detector provisional que consulta infección
real; se etiqueta así en GUI y eventos. No cumple el defensor de observaciones
parciales del paso 7. `prob_infeccion` ahora se evalúa por par elegible y tick,
sin descubrimiento ni presupuestos todavía: no equivale a la tasa anterior por
susceptible con algún vecino infectado. Es una transición de implementación,
no un experimento terminado.

La GUI pausa cuando no quedan eventos programados ni progresión local o emisión
potencial prevista. No se detiene por ausencia del color INFECTADO: una PC latente
o aislada puede tener progresión pendiente. La pausa no certifica extinción,
contención estructural ni recuperación; puede seguir habiendo infección presente.

## Incremento del paso 3 — motor v3, esquema de red v1

El motor carga escenarios declarativos y valida el inventario antes de crear
agentes. La entrega local exige VLAN y subred compatibles; el tránsito exige
gateway, rutas y permisos explícitos, con ida y retorno verificables. La
[documentación de topología](TOPOLOGIA.md) especifica el formato, limitaciones
y comandos. Se incluye la red empresarial de 28 endpoints y once casos mínimos.

Este incremento reemplaza la conectividad física heredada mencionada en la
sección v2. Conserva las fases, atributos y tiempos del paso 2. La versión de
sorteo sigue siendo 2, independiente de la versión 3 del motor, para no cambiar
trayectorias por incorporar un cargador de escenarios. El CSV exporta ahora
`version_modelo=3`; el caso de cinco PCs mantiene estados y eventos de v2.
Los estados iniciales de un JSON son explícitos: no se combinan con el sorteo
del escenario didáctico ni con otro `estado_inicial` pasado por separado.

Los permisos de tránsito entre VLAN no implementan todavía servicios,
firewall de host o permisos de datos. El defensor sigue siendo provisional.
H1 necesita el paso 4 antes de declararse cerrado.

## Incremento del paso 4 — motor v4, esquema de escenario v2

`consultar_contacto(origen, destino, servicio, contexto)` unifica el acceso
para ataques y solicitudes legítimas. La precedencia y las respuestas de una
transacción atómica se especifican en [POLITICAS_RED.md](POLITICAS_RED.md).
La red del paso 3 sigue siendo necesaria, pero no suficiente: se comprueban
aislamiento, disponibilidad, reglas globales dirigidas, firewall de cada host
y servicio ofrecido. Los perfiles se aplican antes de comenzar una corrida.

Los JSON v1 se normalizan a v2 con compatibilidad permisiva, sin inferir roles
por los nombres; la empresa con servicios se declara en un archivo v2 separado.
La versión de sorteos sigue siendo 2. La exportación indica motor 4 y tabla de
políticas. El caso didáctico preserva los estados y sorteos anteriores; sus
eventos incluyen ahora diagnóstico de contacto adicional.

Una evaluación de solicitud legítima no representa éxito garantizado de trabajo
empresarial ni permisos para modificar archivos. La carga y daño compartido
corresponden al paso 6. La selección de destinos sigue consultando susceptibilidad
real en este incremento; el conocimiento limitado y los presupuestos son paso 5.
H1 queda cerrado con la evidencia de los pasos 2–4, registrada en VALIDACION.md.

## Incremento del paso 5 — motor v5, escenario v3

Se reemplaza la selección por susceptibilidad real del motor v4 por memoria
local de IP, descubrimiento e intentos con presupuestos independientes. La
política fija recibe direcciones y subred propia; las condiciones de compromiso
se verifican después de elegir. Los detalles y los controles están en
[PROPAGACION.md](PROPAGACION.md) y [VALIDACION.md](VALIDACION.md).

Un descubrimiento permitido incorpora la dirección al cierre del tick y permite
intentar desde el siguiente; no conoce vulnerabilidad. Los intentos pueden fallar
por inexistencia, servicio/regla, protección, estado previo o sorteo, y todos
consumen presupuesto. Se mantienen las fases, aislamiento independiente y tiempos
de latencia/cifrado. Los eventos distinguen descubrimiento, intento y compromiso;
la memoria local queda registrada por tick.

El motor admite escenarios v1/v2/v3; los anteriores normalizan configuración
sintética explícita en memoria. El protocolo aleatorio sigue en versión 2, con
claves nuevas para selección y éxito por dirección/mecanismo. Las trayectorias
de versiones previas no son una aceptación exigida a v5. La referencia didáctica
de cinco PCs conserva inventario, direcciones, estado inicial y repetibilidad.
La GUI exporta motor 5, parámetros y conocimiento; el manifiesto de campañas
completo continúa siendo el paso 8. El siguiente incremento es actividad y daño.


## Incremento 6 ? actividad empresarial y da?o

Motor v6 y escenarios v4: tareas por rol, dependencias, permisos de datos, da?o local y compartido, restauraci?n y m?tricas separadas de infecci?n y trabajo. Contrato, par?metros sint?ticos y controles en [ACTIVIDAD_EMPRESARIAL.md](ACTIVIDAD_EMPRESARIAL.md). Evidencia en `evidencia/paso6/actividad.json`; suite completa: 110 pruebas. Pr?ximo paso: defensor expl?cito (7).


## Incremento 7: defensor observable y respuesta

Motor v7, esquema v5. H2 y P3 verificados mediante los controles de [DEFENSA.md](DEFENSA.md): memoria de contactos sin etiquetas de infección, cobertura y omisiones, alertas y falsos positivos, cola con capacidad y demoras, aislamiento de PC/puerto/VLAN/switch, reapertura, limpieza, restauración y parcheo separados. Prevención inicial y campañas con cobertura anidada explícita. S1 y cuatro prioridades S2 implementados y verificados en controles; su evaluación estadística E7/E8 sigue pendiente del paso 9.

Evidencia: `evidencia/paso7/defensa.json` y `evidencia/paso7/pruebas-completas.txt` (126 pruebas, incluidas 9 de GUI). El argumento heredado `prob_defensa_it` ahora controla observación de contactos; las descripciones de detección por infectado de los incrementos anteriores son históricas. El próximo paso es el ejecutor reproducible (8). T1 y el cierre académico completo mantienen sus requisitos pendientes.


## Incremento 8: ejecutor reproducible

Motor v8; formatos de salida y métricas v1. [EXPERIMENTOS.md](EXPERIMENTOS.md) define corridas y lotes sin GUI, horizonte fijo con t=0, configuración efectiva, semillas por proceso, paciente inicial declarado o sorteado, copias de fuentes y cambios locales, manifiestos y hashes. Las métricas se reconstruyen desde eventos y estados y se verifican contra el motor. Las corridas completas se reutilizan tras validar integridad; errores e interrupciones conservan intentos nuevos, sin sobrescribir ni convertirse en cero infecciones.

Referencia: `evidencia/paso8/campana/` y `evidencia/paso8/validaciones.json`: cuatro corridas completas, repetición idéntica y reanudación de las cuatro; dos errores deliberados separados. Suite: 139 pruebas, incluidas 9 de GUI. Se versionan referencias pequeñas, incluidos CSV; las campañas voluminosas van en `resultados/`, ignorado. El paso 9 y el análisis del paso 10 siguen pendientes, al igual que el cierre D1/H3 y T1.
