# Registro de parámetros

Versión 1 — 22 de noviembre de 2026. Complementa el
[contrato experimental](MODELO_SIMULACION.md). Los valores objetivo son decisiones
del proyecto, no mediciones de ransomware real ni valores extraídos de bibliografía.

Categorías: **observado** (medición con evidencia), **estimado** (inferencia con
método documentado), **bibliográfico** (fuente y condiciones identificadas),
**supuesto sintético** (decisión de exploración). Leer un valor del código no lo
convierte en observado del mundo real. En esta versión todos los valores del
modelo son supuestos sintéticos; no se atribuyen tasas a los trabajos revisados.

## Modelo objetivo y diseño experimental

Fuente P: [plan vigente, secciones 5–7](PLAN_PROYECTO_EXPERIMENTOS.md).
Fuente C: [contrato, versión 1](MODELO_SIMULACION.md). «Pendiente» impide usar
un valor implícito en una campaña: debe fijarse y versionarse antes de ejecutarla.
Todos los registros siguientes pertenecen a la categoría **supuesto sintético**.

| Parámetro | Valor inicial o estado | Unidad | Rango o niveles | Fuente y decisión |
|---|---|---|---|---|
| Inventario N | 28 | endpoints | Fijo en base | P: 24 estaciones, 3 servidores, 1 equipo técnico |
| VLAN | 10, 20, 30, 40 | identificador | Cuatro segmentos | P: Administración, Operaciones, servidores, técnica |
| Subredes | 192.168.{10,20,30,40}.0/24 | IPv4/prefijo | Fijas en base | P: gateway .1; no definen por sí solas permisos |
| Capacidad de switch | 8 | puertos | Fija en base | P: cinco switches; validar enlaces e inventario |
| Infección inicial | 1 paciente cero | endpoints | ID explícito por departamento | P: fijo entre variantes; parcheo no elimina su infección |
| Cobertura de parcheo | 0 en E0 | proporción | 0; 0,25; 0,50; 0,75; 1 | P: asignación anidada sobre N−1 endpoints elegibles; ceil(cobertura×(N−1)); informar cobertura realizada |
| Vulnerabilidades iniciales | Pendiente | atributo por endpoint y mecanismo | Protegido/vulnerable; sensibilidad de prevalencia pendiente | P: materializar configuración; sin aparición espontánea |
| Éxito condicionado a intento elegible | Pendiente | probabilidad por intento | [0,1]; controles 0 y 1 | P: no reutilizar automáticamente prob_infeccion del MVP |
| Presupuesto de intentos | Pendiente | intentos/origen/tick | 1, 3, 5 | P: elegir base antes del piloto |
| Presupuesto de descubrimiento | Pendiente | consultas/origen/tick | Entero no negativo | P: independiente de intentos |
| Preferencia por subred local | Pendiente | probabilidad | [0,1] | P: política fija sin consultar vulnerabilidades ocultas |
| Latencia de propagación | Pendiente | ticks | 1, 2, 3 | P: independiente del cifrado |
| Demora de cifrado | Pendiente | ticks desde compromiso | Entero positivo | P: fijar precedencia en paso 2 |
| Propagación tras cifrado | Pendiente | booleano | Continúa/se detiene | P: sensibilidad explícita |
| Demora de respuesta E4 | 1, 3, 5 | ticks | Tres niveles | P: desde alerta hasta elegibilidad para aislamiento; espera de cola adicional |
| Capacidad de respuesta E4 | 1, 3 | endpoints/tick | Dos niveles | P: seis combinaciones con demora |
| Cobertura del detector | Pendiente | proporción | [0,1] | P: congelar para comparar respuestas |
| Ventana y umbral del detector | Pendientes | ticks; destinos distintos/ventana | Enteros positivos | P: eventos observables, sin estado oculto |
| Falsas alertas y omisiones | Pendiente | mecanismo y tasas resultantes | [0,1] si se parametrizan probabilidades | P: especificar señal y generación; no inventar detección perfecta |
| Recuperación y reapertura | Pendientes | ticks y condiciones | Duraciones enteras positivas | P: separar limpieza, restauración y parcheo |
| Corte de switch E7 | Pendiente | umbral, ticks y regla | Fijar ventana, duración y reapertura | P: mismo detector que control |
| Prioridad E8 | FIFO como control | política | FIFO, criticidad, conectividad, combinada | P: pesos y criticidad pendientes; igual presupuesto |
| Demanda legítima | Pendiente por rol | solicitudes/rol/tick | No negativa | C: mismo calendario de solicitudes entre variantes |
| Datos y criticidad | Pendientes por recurso | unidades abstractas; peso | Cantidades no negativas; pesos positivos | C: permisos de escritura y recursos únicos |
| Horizonte piloto T | 200 | ticks | Ampliable mediante regla registrada antes de evaluación | P: igual horizonte de trabajo entre variantes |
| Réplicas piloto | 30 por configuración | corridas | Lista explícita pendiente | P: piloto separado de evaluación |
| Semillas finales y réplicas | Pendientes | enteros; corridas | Disjuntas del piloto; dimensionar después | P: streams por proceso y manifiesto |
| Umbral de brote extenso | 0,25 | proporción acumulada | Fijo; ceil(N/4) endpoints | C: incluye paciente cero |

La cobertura de parcheo se aplica a endpoints distintos del paciente cero para
estudiar contención posterior a la intrusión. Con N=28 y 100 % se protegen los
27 restantes; C(T)/N seguirá siendo al menos 1/28. La cobertura nominal y el
conteo realizado deben exportarse, sin redondear silenciosamente los resultados.

## Valores del MVP v1: referencia preservada del paso 0

Todos son **supuestos sintéticos**. Evidencia por inspección de
[`mvp_ransomworm.py`](evidencia/paso0/base/fuentes/mvp_ransomworm.py),
[`modelo_agentes.py`](evidencia/paso0/base/fuentes/modelo_agentes.py) y
[`topologia.py`](evidencia/paso0/base/fuentes/topologia.py); la ejecución del paso 0 está documentada en
[VALIDACION.md](VALIDACION.md).

| Parámetro | Valor por defecto | Unidad y rango actual | Interpretación actual |
|---|---|---|---|
| seed | 42 | semilla | Una fuente del modelo; no streams separados |
| num_nodos | 5 | PCs; enteros 3…100 | Caso didáctico, diferente del inventario objetivo |
| prob_vulnerabilidad | 0,40 | probabilidad/activación; [0,1] | Cambio espontáneo SANO → VULNERABLE, a sustituir |
| prob_infeccion | 0,60 | probabilidad/activación elegible; [0,1] | Sorteo del susceptible si hay vecino infectado; no probabilidad por intento del modelo objetivo |
| prob_defensa_it | 0,20 | probabilidad/activación infectada; [0,1] | Cuarentena sorteada por el propio infectado; no detector explícito |
| tiempo_t | 3 | activaciones infectadas; entero ≥1 | Bloqueo si antes no ocurre cuarentena |
| Estado inicial | 1 infectado, 2 vulnerables, resto sanos | PCs | Asignación fija en constructor |
| Demostración | 10 | ticks | Bucle principal; no horizonte de campaña |

## Valores implementados en el paso 2 — motor v2

Son **supuestos sintéticos**, no calibración. Fuentes: constructor y reglas de
[`mvp_ransomworm.py`](../mvp_ransomworm.py), semántica de
[MODELO_SIMULACION.md](MODELO_SIMULACION.md). No reemplazan los pendientes de
campaña de la tabla objetivo.

| Parámetro | Valor por defecto | Unidad y rango | Cambio frente a v1 |
|---|---|---|---|
| seed | 42 | Entero o None; None genera semilla registrable | Sorteos por identidad de evento y proceso; SHA-256 con versión 2; Mesa usa `rng` |
| num_nodos | 5 | Entero 3…100, sin booleanos | Conserva red didáctica |
| prob_vulnerabilidad | 0,40 | Probabilidad inicial [0,1], finita | Solo sortea el resto de PCs en inicialización; computadora2/3 vulnerables; explícito estado_inicial sustituye todo el escenario |
| prob_infeccion | 0,60 | Probabilidad por par dirigido elegible y tick [0,1], finita | Deja de ser un sorteo por susceptible con al menos un vecino infectado; sin presupuestos aún |
| prob_defensa_it | 0,20 | Probabilidad de alerta provisional por infectado no aislado y operativo/tick [0,1], finita | Respuesta en t+1, aislamiento persistente sin limpieza; no es defensor definitivo |
| tiempo_t | 3 | Ticks desde compromiso; entero ≥1 | Cifrado al cierre de c+tiempo_t; independiente de aislamiento y latencia |
| latencia | 1 | Ticks; entero ≥1 | Fin al cierre de c+latencia; primer contacto en c+latencia+1 |
| propaga_cifrado | False | Booleano | Si True puede seguir emitiendo; disponibilidad y aislamiento siguen restringiendo |
| estado_inicial | None | Diccionario completo por ID o caso didáctico | Infección, vulnerabilidad worm, aislamiento, disponibilidad y cifrado independientes |

La GUI permite configurar latencia y el resto de parámetros numéricos; escenarios
explícitos y persistencia tras cifrado están disponibles por la API Python. Los
eventos temporizados reciben ticks futuros y validan sus tipos; los mecanismos
de detección, restauración y parcheo con presupuesto siguen pendientes del paso 7.

## Control de cambios

Actualización del paso 5: motor v5, protocolo de sorteos v2 y escenario v3
compatible con v1/v2. Se implementa `propagacion` materializada antes de crear
agentes. Todos los niveles siguientes son **supuestos sintéticos**; fuente:
[PROPAGACION.md](PROPAGACION.md), `propagacion.py` y esquema v3.

| Parámetro | Valor inicial | Unidad y rango |
|---|---|---|
| presupuesto_descubrimiento | 3 | Consultas/origen activo/tick; enteros 0…4096 |
| presupuesto_intentos | 1 | Intentos/origen activo/tick; enteros 0…4096; sensibilidad prevista 1/3/5 |
| preferencia_local | 0,8 | Probabilidad finita 0…1 de elegir clase local si ambas existen |
| redes_descubrimiento | Primer /28 de cada subred de endpoints, o subred completa si menor | Rangos IPv4 explícitos sin superposición, hasta 4096 direcciones candidatas; no son reglas de red |
| conocimiento_inicial | Vacío al normalizar archivos previos | IP declaradas por origen; pueden no existir; el archivo de empresa añade dos endpoints y un dato obsoleto en ad01 |
| mecanismo / servicio | worm / smb | Mecanismo admitido y servicio declarado; solo se sortea éxito tras permiso y vulnerabilidad específica |
| Propagación tras cifrado | False por defecto; True disponible en constructor | Booleano; disponibilidad y aislamiento siempre restringen |

Las consultas e intentos fallidos gastan presupuesto; no se selecciona según
vulnerabilidad. La caché descubierta se usa desde el tick siguiente. No se han
calibrado las ventanas ni congelado una campaña: esta configuración implementada
no sustituye la elección de niveles y sensibilidad de los pasos 9–10.

Actualización del paso 4: motor v4, sorteos v2 y escenario v2 compatible con
archivos v1. El nuevo registro de configuración incluye los siguientes
**supuestos sintéticos**, documentados en [POLITICAS_RED.md](POLITICAS_RED.md):

| Parámetro | Valor y niveles | Unidad y procedencia |
|---|---|---|
| Perfil global | Del escenario por defecto; permisivo/restringir_estaciones/separar_departamentos/empresa como alternativas | Tabla de reglas dirigida, materializada antes de corrida |
| Precedencia de reglas | Primera coincidencia; luego predeterminada explícita | Orden de archivo; decisión de diseño del paso 4 |
| Servicios | Catálogo y oferta por endpoint; empresa con smb/dominio/administracion | Identificadores abstractos, no protocolos implementados |
| Firewall | Entrada/salida; permitir/denegar; predeterminada explícita | Tabla por host; empresa de referencia comienza permisiva para aislar efecto global |
| Rol de endpoint | estacion/servidor_archivos/dominio/administracion | Etiqueta de inventario para seleccionar reglas; sin criticidad ni carga aún |
| Respuesta | Atómica en la consulta; retorno físico y tránsito obligatorios | No hay sesiones persistentes ni latencia de red calibrada |

La compatibilidad v1 asigna todos los roles a estación, ofrece solo SMB y usa
reglas permisivas. `empresa_servicios.json` define los roles y servicios de
forma explícita. El propósito ataque/legítimo no habilita excepciones de política.
No se han congelado campañas ni completado los parámetros pendientes del modelo.

Actualización del paso 3: el motor es v3 y mantiene `VERSION_ALEATORIA=2`
para conservar los sorteos y el historial didáctico del paso 2. La red usa
[esquema v1](../escenarios/esquema-v1.json); un escenario explícito define
inventario, departamentos, VLAN, direcciones, rutas, permisos y estados.
No se aplica en ese caso el sorteo inicial `prob_vulnerabilidad`.
`num_nodos` admite ahora 2…100; con escenario se deriva de su inventario.
La [empresa base](../escenarios/empresa_base.json) materializa N=28, VLAN
10/20/30/40 y gateways .1. Sus 28 endpoints son vulnerables, uno ya propagando;
es un supuesto sintético de referencia, no una prevalencia observada.
Las políticas por servicio y campañas definitivas siguen pendientes.

Antes de cada campaña, reemplazar pendientes en su manifiesto con valores,
unidades, categoría, justificación, rangos y versión. Un valor observado necesita
datos y método; uno bibliográfico necesita una referencia concreta y condiciones
de aplicabilidad. Registrar también fechas, semillas, escenario y revisión Git.
Los valores derivados (N, conteo de parcheados, umbral entero) se calculan de la
configuración y se verifican, evitando duplicarlos como constantes independientes.

No elegir valores por la forma de la curva ni por favorecer una defensa.
El piloto puede orientar horizonte, costo y tamaño muestral; toda modificación
se documenta antes de usar semillas finales. Los parámetros pendientes no se
consideran implementados por aparecer en este registro.


## Incremento 6 ? actividad empresarial y da?o

Motor v6 y escenarios v4: tareas por rol, dependencias, permisos de datos, da?o local y compartido, restauraci?n y m?tricas separadas de infecci?n y trabajo. Contrato, par?metros sint?ticos y controles en [ACTIVIDAD_EMPRESARIAL.md](ACTIVIDAD_EMPRESARIAL.md). Evidencia en `evidencia/paso6/actividad.json`; suite completa: 110 pruebas. Pr?ximo paso: defensor expl?cito (7).


## Incremento 7: defensor observable y respuesta

Motor v7, esquema v5. H2 y P3 verificados mediante los controles de [DEFENSA.md](DEFENSA.md): memoria de contactos sin etiquetas de infección, cobertura y omisiones, alertas y falsos positivos, cola con capacidad y demoras, aislamiento de PC/puerto/VLAN/switch, reapertura, limpieza, restauración y parcheo separados. Prevención inicial y campañas con cobertura anidada explícita. S1 y cuatro prioridades S2 implementados y verificados en controles; su evaluación estadística E7/E8 sigue pendiente del paso 9.

Evidencia: `evidencia/paso7/defensa.json` y `evidencia/paso7/pruebas-completas.txt` (126 pruebas, incluidas 9 de GUI). El argumento heredado `prob_defensa_it` ahora controla observación de contactos; las descripciones de detección por infectado de los incrementos anteriores son históricas. El próximo paso es el ejecutor reproducible (8). T1 y el cierre académico completo mantienen sus requisitos pendientes.


## Incremento 8: ejecutor reproducible

Motor v8; formatos de salida y métricas v1. [EXPERIMENTOS.md](EXPERIMENTOS.md) define corridas y lotes sin GUI, horizonte fijo con t=0, configuración efectiva, semillas por proceso, paciente inicial declarado o sorteado, copias de fuentes y cambios locales, manifiestos y hashes. Las métricas se reconstruyen desde eventos y estados y se verifican contra el motor. Las corridas completas se reutilizan tras validar integridad; errores e interrupciones conservan intentos nuevos, sin sobrescribir ni convertirse en cero infecciones.

Referencia: `evidencia/paso8/campana/` y `evidencia/paso8/validaciones.json`: cuatro corridas completas, repetición idéntica y reanudación de las cuatro; dos errores deliberados separados. Suite: 139 pruebas, incluidas 9 de GUI. Se versionan referencias pequeñas, incluidos CSV; las campañas voluminosas van en `resultados/`, ignorado. El paso 9 y el análisis del paso 10 siguen pendientes, al igual que el cierre D1/H3 y T1.
