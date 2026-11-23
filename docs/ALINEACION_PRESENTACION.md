# Alineación del plan con la presentación inicial

Revisión: 22 de noviembre de 2026.

Las secciones 1–5 conservan el diagnóstico inicial. El avance implementado y
validado se registra en las secciones de incrementos; el estado posterior al
paso 5 está en la sección 10.

Fuente: [Propagación de Ransomworm (1).pptx.pdf](referencias/Propagacion_de_Ransomworm.pdf),
11 diapositivas. Se leyó su texto y se inspeccionaron visualmente las diapositivas
7, 8 y 10 para confirmar objetivos y correspondencia de fechas.

El [plan de proyecto](PLAN_PROYECTO_EXPERIMENTOS.md) incorpora esta revisión.
La presentación describe la propuesta inicial: fija objetivos y etapas, pero no
especifica probabilidades, tamaño de red, duración de un tick ni algoritmos de IA.
Los detalles añadidos por la investigación y por el usuario son decisiones de
diseño, no requisitos que se atribuyan a las diapositivas.

## 1. Objetivos principales — diapositiva 7

| Requisito | Situación actual por inspección del repositorio | Ajuste al plan y aceptación pendiente |
|---|---|---|
| Departamentos segmentados con VLAN y subredes | Hay switches, router y direcciones; el escenario predeterminado tiene una subred y no configura VLAN | Pasos 3–4: departamentos y VLAN explícitas, entrega local e inter-VLAN verificadas; no basta cambiar IP |
| Movimiento lateral por vulnerabilidades | Hay propagación probabilística, pero mezcla estado sano/vulnerable y usa cualquier camino activo | Pasos 2 y 5: vulnerabilidad por mecanismo, servicios, descubrimiento, intentos limitados y tiempos explícitos |
| Agentes defensores que aíslan en estado confinado | El propio infectado sortea cuarentena; no hay agente defensor explícito | Paso 7: defensor con observaciones, cola y capacidad; confinamiento como aislamiento, independiente de limpieza |

La primera entrega funcional debe cubrir estos tres objetivos y permitir medir
una corrida. Las pruebas actuales de puertos y asignación de IP no acreditan
por sí solas cumplimiento de la diapositiva 7.

## 2. Objetivos secundarios — diapositiva 8

| Requisito | Diferencia detectada en el plan anterior | Corrección incorporada |
|---|---|---|
| Corte temporal de switches ante tráfico malicioso masivo | Se mencionaba un corte, sin una campaña propia ni contrato completo de activación/reapertura | Paso 7 y E7: detector observable, ventana, umbral, duración, reapertura y costo de disponibilidad |
| Priorizar nodos muy conectados o valiosos | La priorización aparecía brevemente y no tenía evaluación independiente | Paso 7 y E8: comparar FIFO, criticidad, conectividad lógica y combinación con recursos iguales |
| IA local que adapte comportamiento ante bloqueos reiterados | Se posponía la adaptación sin una etapa exigida; la extensión principal posterior era por credenciales | Paso 11 y E9: aprendizaje local acotado, registro de cambios y comparación fija/reactiva/aprendida; credenciales pasa a extensión posterior |

Los secundarios se implementan después de la base fija, pero siguen dentro del
alcance completo. No se afirmará cumplimiento total si únicamente se entrega
la primera versión. Un cambio heurístico de destino no se presentará como
aprendizaje sin una regla de actualización y evidencia de ese aprendizaje.

La conectividad de interés para priorizar PCs debe definirse en el grafo lógico
de contactos o dependencias. Su grado físico no las distingue: cada PC tiene
una interfaz, por decisión del usuario. La definición y sus supuestos quedarán
documentados y no darán al defensor información de infección no observada.

## 3. Etapas, tecnología y fechas — diapositiva 10

La inspección visual confirma esta correspondencia:

| Etapa | Fecha de la diapositiva | Correspondencia revisada |
|---|---|---|
| Investigación inicial y modelado de red | 30/9 | Investigación existente; pasos 0–4 para completar la especificación y verificar red |
| Implementación base: agentes en NetLogo | 14/10 | Base de agentes y resolución de la diferencia tecnológica T1 |
| Agentes defensivos y aislamiento | 4/11 | Paso 7 con defensor explícito y confinamiento verificable |
| Simulación integral y medición de escenarios | 25/11 | Pasos 8–10 y demostración del alcance implementado, con pendientes declarados |
| Entrega del informe | 9/12 | Paso 12 con resultados reproducibles y matriz de cumplimiento |

No se indica año. El plan conserva las fechas y trata su asociación a 2026 como
condicional. La fecha de un hito no demuestra que se haya completado y no autoriza
a declarar resultados inexistentes. El calendario operativo debe revisarse contra
el estado real y el esfuerzo restante.

### NetLogo frente al repositorio Python/Mesa

El documento inicial nombra NetLogo; el repositorio actual usa Python/Mesa. La
conversación posterior desarrolla este último, pero no contiene una acreditación
de equivalencia académica o aceptación docente. La revisión no cambia el motor.

El plan exige registrar una aceptación documentada de la alternativa o, si no se
acredita, preparar el artefacto NetLogo para cubrir el requisito literal, con
verificación del mismo contrato de agentes, reglas y experimentos. Este punto
queda pendiente antes de cerrar la aceptación académica. No requiere detener
esta revisión documental ni asumir que ya se hizo una migración.

## 4. Relación entre propuesta inicial y ampliaciones

- Compromiso inicial principal: topología departamental con VLAN/subredes,
  propagación por vulnerabilidades y defensores con confinamiento.
- Alcance completo de la propuesta: añade cuarentena de switches, defensa
  focalizada e IA local adaptativa, con medición e informe.
- Detalles para verificar esos objetivos: servicios, políticas dirigidas, semilla,
  eventos, costo operativo y evaluación estadística, tomados como decisiones de diseño.
- Extensiones posteriores: mecanismo por credenciales, mayor detalle de paquetes
  y otros métodos avanzados que no deben desplazar los objetivos de la presentación.

El inventario sintético de 28 endpoints, los valores de los pilotos y las
estrategias de aprendizaje propuestas no aparecen en la presentación. Deben
permanecer identificados como supuestos o parámetros del proyecto.

## 5. Estado de esta revisión

Se completó la comparación documental y se ajustaron pasos, dependencias,
experimentos e hitos. Se conservó una copia de la fuente en `docs/referencias/`.
Los objetivos funcionales siguen pendientes de implementación o de verificación
según las tablas anteriores; editar el plan no marca esos objetivos como cumplidos.

Antes de cerrar cada requisito, su registro en el plan deberá enlazar escenario,
prueba, corrida y sección del informe. La entrega completa requiere evidencia
P1–P3, S1–S3, D1/D2 y resolución explícita de T1.

## 6. Registro de ejecución del paso 0

[VALIDACION.md](VALIDACION.md) incorpora entorno, fuentes preservadas,
27 pruebas correctas fuera del aislamiento, historial reproducible y matriz
P1–D2 con planificación, implementación y validación separadas.
T1 sigue pendiente de aceptación o artefacto NetLogo verificado.

## 7. Incremento del paso 2

El motor v2 separa estados y resuelve por fases. Se validaron latencia, ausencia
de contagio encadenado, orden de iteración y aislamiento independiente con
45 pruebas correctas; ver [VALIDACION.md](VALIDACION.md). Es evidencia parcial
adicional para P2/P3 y D1: no cierra esos requisitos, porque siguen pendientes
servicios, propagación con presupuestos, defensor observable y campañas.

## 8. Incremento del paso 3

P1 dispone ahora de inventario empresarial declarativo, departamentos, VLAN
explícitas, puertos de acceso/troncales y rutas de ida/retorno. Las pruebas
incluyen aislamiento entre VLAN del mismo switch, falta de rutas, cortes y
estabilidad de direcciones. El motor v3 conserva los sorteos de versión 2 y el
ejemplo previo de cinco PCs. [VALIDACION.md](VALIDACION.md) enlaza los doce
escenarios y la suite de 64 pruebas correctas. P1 y H1 esperan las políticas
por servicio del paso 4; esto no acredita defensor ni campañas terminadas.

## 9. Incremento del paso 4 y cierre de H1

P1 queda implementado y validado en el motor Python/Mesa: inventario empresarial,
departamentos, VLAN, subredes, rutas y políticas dirigidas por servicio. Se
verifican dos estaciones del mismo switch con SMB bloqueado y acceso autorizado
a servidor, inicio dirigido y retorno, firewalls de host y cuatro perfiles.
[VALIDACION.md](VALIDACION.md) registra 81 pruebas correctas y evidencia.
H1 se cierra; la aceptación académica global sigue dependiendo de T1.

| Requisito | Implementado | Validado / trabajo pendiente |
|---|---|---|
| P1 | Sí en Mesa | Sí para la topología y políticas del alcance actual |
| P2 | Parcial | Faltan descubrimiento, presupuestos y condiciones del paso 5 |
| P3 | Parcial | Detector provisional; falta defensor observable y respuesta del paso 7 |
| S1/S2/S3 | No completos | Corte automático, prioridades y aprendizaje pendientes |
| T1 | Mesa existente | Falta aceptación docente o artefacto NetLogo verificado |
| D1 | Diagnósticos y referencias | Faltan campañas y evaluación estadística |
| D2 | Documentación de diseño y validación | Falta informe final con resultados |

## 10. Incremento del paso 5

P2 queda implementado y validado para el mecanismo abstracto por vulnerabilidad:
conocimiento local, descubrimiento acotado, presupuestos, servicio/permiso,
vulnerabilidad worm y controles de éxito 0/1. Se registran fallos y direcciones
inexistentes; no se filtran objetivos por estado oculto. Ver evidencia y 102
pruebas correctas en [VALIDACION.md](VALIDACION.md).

P1 y H1 conservan su verificación. H2 sigue abierto hasta pasos 6–7. P3 mantiene
el detector provisional: falta defensor observable. S1–S3, campañas D1, informe
D2 y aceptación tecnológica T1 siguen pendientes. No se equipara el mecanismo
verificado con una predicción real ni con aceptación académica completa.


## Incremento 6 ? actividad empresarial y da?o

Motor v6 y escenarios v4: tareas por rol, dependencias, permisos de datos, da?o local y compartido, restauraci?n y m?tricas separadas de infecci?n y trabajo. Contrato, par?metros sint?ticos y controles en [ACTIVIDAD_EMPRESARIAL.md](ACTIVIDAD_EMPRESARIAL.md). Evidencia en `evidencia/paso6/actividad.json`; suite completa: 110 pruebas. Pr?ximo paso: defensor expl?cito (7).


## Incremento 7: defensor observable y respuesta

Motor v7, esquema v5. H2 y P3 verificados mediante los controles de [DEFENSA.md](DEFENSA.md): memoria de contactos sin etiquetas de infección, cobertura y omisiones, alertas y falsos positivos, cola con capacidad y demoras, aislamiento de PC/puerto/VLAN/switch, reapertura, limpieza, restauración y parcheo separados. Prevención inicial y campañas con cobertura anidada explícita. S1 y cuatro prioridades S2 implementados y verificados en controles; su evaluación estadística E7/E8 sigue pendiente del paso 9.

Evidencia: `evidencia/paso7/defensa.json` y `evidencia/paso7/pruebas-completas.txt` (126 pruebas, incluidas 9 de GUI). El argumento heredado `prob_defensa_it` ahora controla observación de contactos; las descripciones de detección por infectado de los incrementos anteriores son históricas. El próximo paso es el ejecutor reproducible (8). T1 y el cierre académico completo mantienen sus requisitos pendientes.


## Incremento 8: ejecutor reproducible

Motor v8; formatos de salida y métricas v1. [EXPERIMENTOS.md](EXPERIMENTOS.md) define corridas y lotes sin GUI, horizonte fijo con t=0, configuración efectiva, semillas por proceso, paciente inicial declarado o sorteado, copias de fuentes y cambios locales, manifiestos y hashes. Las métricas se reconstruyen desde eventos y estados y se verifican contra el motor. Las corridas completas se reutilizan tras validar integridad; errores e interrupciones conservan intentos nuevos, sin sobrescribir ni convertirse en cero infecciones.

Referencia: `evidencia/paso8/campana/` y `evidencia/paso8/validaciones.json`: cuatro corridas completas, repetición idéntica y reanudación de las cuatro; dos errores deliberados separados. Suite: 139 pruebas, incluidas 9 de GUI. Se versionan referencias pequeñas, incluidos CSV; las campañas voluminosas van en `resultados/`, ignorado. El paso 9 y el análisis del paso 10 siguen pendientes, al igual que el cierre D1/H3 y T1.


## Incremento 10: análisis y sensibilidad

Pasos 9–10 verificados para el motor abstracto: 1.700 corridas finales, 440 de sensibilidad y 990 pilotos separados. Intervalos, percentiles, emparejamiento por evento, factoriales, censura y control SI en [ANALISIS_PASO10.md](ANALISIS_PASO10.md). Suite completa: 150 pruebas aprobadas. Las conclusiones son sintéticas y no validan congestión ni tasas reales. El paso 11/E9, T1 y D1 completo siguen pendientes.
