# Prevención y respuesta — paso 7

Motor v7, escenario v5. Los esquemas y las evidencias anteriores se conservan.
Los escenarios v1–v4 reciben una configuración defensiva predeterminada al migrar.
`DefensorAgent` es un agente explícito con memoria, alertas, cola y capacidad,
agendado por las fases del motor; se mantiene separado del conjunto de endpoints
Mesa, por lo que no aumenta N ni aparece como computadora en la GUI.

## Uso

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_defensa.json --ticks 12
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_cuarentena_switch.json --ticks 12
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_defensa.json --sin-defensa --ticks 12
```

`--prioridad-defensa fifo|criticidad|conectividad|combinada` y
`--capacidad-defensa N` permiten contrastes puntuales. La GUI carga la configuración
del JSON, permite editar la probabilidad de observación y muestra alertas, cola y
capacidad. Su red dibuja los cortes efectivos sin borrar la topología física.
El CSV incorpora la configuración y memoria defensiva y la auditoría por tick.

## Qué puede observar

Una proyección de descubrimientos, intentos y contactos legítimos entrega solo
tick, origen, dirección destino y servicio. Excluye resultado del exploit,
vulnerabilidad, infección, contexto de ataque y cambios de estado. El detector
recibe también intentos sin respuesta; el sensor se abstrae en el origen. No hay
paquetes ni captura real. El tráfico legítimo de tareas usa la misma telemetría;
las consultas diagnósticas puras no generan tráfico observado.

La cobertura elige `ceil(cobertura*N)` orígenes mediante una ordenación por semilla
congelada. Para cada origen/destino/servicio/tick se sortea observación; contactos
repetidos en ese grupo comparten el resultado. En la ventana `[t-W+1,t]` se cuentan
direcciones destino distintas, sin duplicar descubrimiento e intento al mismo IP.
Se alerta al alcanzar el umbral. Puede haber falsos positivos por trabajo legítimo
y omisiones por cobertura, pérdida de observación, umbral o ausencia de contactos.
`falsas_alertas` añade ruido por origen cubierto/tick sin consultar infección;
es una probabilidad de ruido, no la tasa final medida de falsos positivos.

El evaluador del motor, separado de las decisiones del agente, clasifica alertas
como verdaderas o falsas según la foto previa a los nuevos compromisos. Registra
primera detección válida y demora desde compromiso; `comprometidos_sin_alerta`
cuenta equipos alguna vez comprometidos sin alerta válida hasta ese momento.
Para alertas de grupo, la clasificación corresponde al origen que disparó la
alerta, no a todos los integrantes. Nunca se devuelve esta verdad al detector.

## Cola y tiempos

Una alerta de t con demora d es elegible para atención al cierre de `t+d-1`.
Sin espera de cola, el bloqueo comienza en `t+d`. Cada tick se atienden como máximo
`capacidad` incidentes elegibles. Capacidad cero mantiene la cola sin responder.
La espera de cola se registra aparte; no se promete atender todas las alertas
dentro del horizonte. Se suprimen duplicados del mismo tipo/objetivo mientras
estén en cola y hasta el fin del bloqueo más `espera` ticks después de atenderlos.

Solo se generan nuevas alertas hasta `horizonte`; la cola, recuperaciones y campañas
ya previstas pueden continuar después. Si hay ruido pendiente, trabajo legítimo,
campañas, bloqueos, cola o progresión del ataque, el modelo conserva actividad.
El horizonte es sintético y debe congelarse entre políticas en los experimentos.

| Intervención | Efecto | Demora / duración predeterminada |
|---|---|---|
| PC | Aislamiento de emisión y recepción en el endpoint | 1 / 3 ticks |
| Puerto | Corte del enlace entre PC y su switch de acceso | 1 / 2 ticks |
| Segmento | Inhabilita contactos de todos los endpoints de la VLAN | 1 / 4 ticks |
| Switch | Impide tránsito por ese switch, también entre sanos | 1 / 3 ticks |

El puerto exige switch de acceso; no se degrada silenciosamente a otra acción en
una conexión directa a router. Segmento es una cuarentena lógica de endpoints de
VLAN, no un cambio de rutas. Los bloqueos de red son máscaras sobre una copia del
grafo físico: conservan nodos, enlaces, puertos e IP y no reactivan fallas físicas
preexistentes. Un bloqueo empieza en i, dura D ticks y se retira antes de evaluar
contactos en `i+D`, sin exigir conocimiento del malware. Un aislamiento manual
persiste al terminar el defensivo. El corte no limpia ni detiene el daño local.

Las acciones y sus plazos quedan en `atencion`, `inicio_intervencion`,
`fin_intervencion` y eventos `programado`. `intervencion_ticks` cuenta bloqueo-ticks
por tipo; `sanos_afectados_ticks` cuenta la unión de sanos del alcance directo de
los bloqueos cada tick. Para switch son sus endpoints de acceso: efectos indirectos
sobre equipos detrás de otros switches se ven en las solicitudes fallidas, no
en ese contador directo. Motivos de falla, recursos y solicitudes completadas
permiten observar servicios perdidos y su recuperación. No se asignan costos monetarios.

## Recuperación y prevención

Tras atender, se puede programar parcheo al inicio del bloqueo, limpieza con
demora propia desde ese inicio y restauración con otra demora. En bloqueos de
grupo estas acciones se aplican al origen que disparó la alerta, no a todos los
sanos afectados. Son tareas abstractas con plazos fijos; el presupuesto limita
inicios de incidentes por tick, no representa equipos de técnicos ocupados
durante toda la intervención.

Limpiar no parchea ni restaura. Restaurar no limpia ni reconecta. Al reabrir, un
equipo limpio pero vulnerable puede reinfectarse; uno infectado puede volver a
dañar sus datos. No se supone que toda reapertura sea una recuperación segura.

Parcheo inicial y campañas usan una ordenación anidada por semilla, independiente
del detector. La población elegible se congela al inicio excluyendo pacientes
iniciales; una campaña no consulta infecciones posteriores para elegir equipos.
Se parchean `ceil(cobertura*elegibles)` y se registra cobertura solicitada y realizada,
IDs y tick. Parchear nunca elimina una infección presente. Las campañas declaran
tick y cobertura, sin inventar una capacidad adicional de técnicos.

## S1 y S2

S1 agrega los contactos observados por switch de acceso y dispara al alcanzar
`umbral_switch` destinos distintos en la misma ventana. La alerta de switch usa
la misma cola y capacidad que las demás, no una vía de respuesta ilimitada.
Tiene duración y espera propias declaradas en las intervenciones. Reabre en el
tick fijado; el período de espera evita cortes consecutivos inmediatos.

S2 congela al inicio la criticidad declarada por activo (1 si se omite) y el grado
entrante más saliente del grafo dirigido de contactos de referencia: existe arco
si al menos un servicio ofrecido permite contacto en la configuración inicial.
Incluye estados iniciales de disponibilidad; no se recalcula al aislar. No se usa
el grado físico de las PCs ni infecciones futuras no detectadas. Los órdenes son:

- FIFO: tick de alerta y número de llegada.
- Criticidad: mayor criticidad del origen, desempate FIFO.
- Conectividad: mayor grado lógico del origen, desempate FIFO.
- Combinada: `criticidad*(1+grado lógico)`, desempate FIFO.

La prioridad de una alerta de grupo es la del origen disparador; S1 usa el primero
por identificador entre los orígenes que aportaron contactos a la ventana.
Son reglas fijas sintéticas, sin aprendizaje ni calibración empírica.

## Parámetros y verificación

La migración usa cobertura 1, observación 0,2, ruido 0, ventana 3, umbral 1,
capacidad 1, FIFO, respuesta PC, horizonte 20, espera 3 y recuperación automática
apagada. Es un ejemplo, no una recomendación de operación. El argumento heredado
`prob_defensa_it`, cuando se suministra sin `defensa`, reemplaza la probabilidad
de observación y activa/desactiva el agente según sea mayor que cero. Ya no sortea
detección por equipo infectado. Una configuración explícita `defensa` tiene precedencia.

Los ejemplos empresariales declaran otros valores sintéticos en el JSON. Los tests
comprueban límites, demoras, ventanas, permisos, conservación de la red, falsos
positivos, omisiones, memoria, independencia del estado oculto, prioridades,
campañas anidadas y acciones separadas. El registro reproducible está en
`evidencia/paso7/defensa.json`; no se sobrescriben los registros anteriores.

El control de prioridades usa las mismas observaciones, cobertura, capacidad y
latencia: FIFO atiende primero computadora1; criticidad y combinación atienden
computadora3. Un test separado comprueba que conectividad distingue un servidor
de estaciones con idéntico grado físico uno. El control S1 corta en t=2 y reabre
en t=5, registra dos sanos afectados y conserva direcciones y topología.
Estas verificaciones cierran la implementación de H2/P3. La campaña estadística
E7/E8 y la evaluación de beneficios de S1/S2 quedan para el paso 9; no se afirma
que alguna prioridad sea superior por estos controles mínimos.
