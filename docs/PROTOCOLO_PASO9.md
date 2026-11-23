# Protocolo previo a la campaña del paso 9

Motor v9, esquema v6. Se fija antes del piloto. Todos los valores son supuestos
sintéticos; no se calibran porcentajes para imitar una empresa real.

La referencia conserva los 28 equipos, VLAN, rutas y capacidades de la sección 5
del plan. Cada departamento trabaja con su servidor de archivos y depende del
dominio; se conservan administración y dependencias abstractas. Cada tick genera
28 solicitudes, aunque fallen. Hay 10 unidades locales por equipo y dos recursos
compartidos de 100. Los permisos de escritura se declaran por departamento.

Las vulnerabilidades se materializan verdaderas al inicio para estudiar contención
en un escenario expuesto. La sensibilidad de prevalencia queda para el paso 10.
Cada host conoce los dos servicios de archivos excepto su IP propia; no conoce
vulnerabilidades ni equipos infectados. Descubrimiento 3, intentos 1, preferencia
local 0,8; éxito condicionado 0,6, latencia 1, daño en 20 ticks y propagación
detenida tras cifrado. Los controles incluyen ausencia de paciente y probabilidades
0/1. El paciente base es ad01, con estratos adicionales op01, archivos01 y admin01.

El detector usa cobertura 0,8, observación 0,8, ruido 0,01, ventana 3 y umbral 4.
La respuesta base es FIFO, demora 3, capacidad 1, aislamiento de 8 ticks, limpieza
en inicio+1 y restauración en inicio+2. No parchea al responder: se separa así
parcheo preventivo de limpieza y contención. Espera entre intervenciones 8 ticks.

E1 compara orden aleatorio y criticidad con cobertura 25/50/75/100 %, además del
control 0, sin respuesta reactiva. El parcheo ahora es independiente de `activo`
(que controla detección/respuesta), incluida la ejecución de campañas. La ordenación
se congela y mantiene coberturas anidadas; excluye el paciente inicial.

E2 bloquea SMB entre estaciones. E3 permite tráfico dentro del departamento y
excepciones de negocio entre segmentos, incluyendo dominio→administración que
requiere la carga legítima. E3+E2 agrega el bloqueo entre estaciones al principio.
Los tests verifican que estas políticas conservan todo el trabajo sin infección.

E4 cruza demora 1/3/5 y capacidad 1/3. E5 usa el factorial completo 2×2×2 con
parcheo aleatorio 0/75 %, E2 y respuesta d3/c1. Se fija d3/c1 como demora intermedia
y capacidad mínima; el piloto verifica su viabilidad sin escogerla por el beneficio
observado. Los tratamientos repetidos se referencian, sin contarlos como réplicas nuevas.

E7 contrasta sin respuesta, solo PC y PC+S1. S1 agrega alertas por switch sobre los
mismos contactos observados y ventana/umbral 4, con la misma cola y capacidad.
No se interpreta como un efecto puro del interruptor: agrega señal agrupada y
corte de grupo. Conserva duración 8 y reapertura registrada.

E8 compara FIFO, criticidad, conectividad y combinación dentro de la misma política
E3 por roles. Esa referencia lógica tiene conectividades distintas; la permisiva
completa tendría grados iguales y no permitiría estudiar bien esta prioridad.
Se conservan cobertura, ventana, capacidad, demora, carga y pacientes.

Hay 33 configuraciones únicas y 44 filas de trazabilidad. Las ocho celdas E5
referencian cuatro configuraciones existentes y cuatro nuevas. Controles y
estratos de paciente quedan identificados en el catálogo generado.

El piloto usa semillas 1000–1029 y T=200. Antes de evaluar la campaña final se
revisan errores, dispersión, tiempo, infección residual, nuevos compromisos en
los últimos 20 ticks, latentes y recuperaciones pendientes. Si alguna configuración
tiene más de 5 % de corridas con propagación tardía o latencia al cierre, se amplía
T final a 400 para todas. La infección persistente ya cifrada se informa como tal;
no se confunde con propagación todavía en marcha ni se excluye del lote.

La evaluación usa semillas disjuntas 10000 en adelante. Para el contraste principal
E0-ad frente a E4-d3-c1 se fijan 385 réplicas por tratamiento: cota conservadora
normal de 95 % para una proporción, 1,96²·0,25/0,05² redondeada hacia arriba. Esto
no garantiza ese ancho para una diferencia emparejada ni reemplaza los intervalos
del paso 10. Las otras 31 configuraciones usan 30 réplicas exploratorias cada una;
no se afirma precisión de ±5 puntos en ellas. Son 990 corridas piloto y 1700 finales.
Se conservan todas, con y sin brote. No se buscan solo trayectorias favorables.

La ejecución cerrada reutiliza consultas de red por máscara defensiva e inventario
fijo. No almacena decisiones sobre infección, permisos de aplicación ni éxito del
exploit; esos atributos se comprueban en cada contacto. La opción se usa únicamente
en corridas sin ediciones externas del grafo dentro del tick. Los tests comparan
eventos e historias exactos con el evaluador original en E0, E4, E7 y E8. La GUI
mantiene el modo sin esa caché. Tres procesos ejecutan corridas independientes;
el orden de salida se conserva y cada una tiene semilla y carpeta propias.

Comandos desde la raíz:

```powershell
.\.venv\Scripts\python.exe herramientas/campana_paso9.py --fase piloto --salida resultados/paso9/piloto --trabajadores 3
.\.venv\Scripts\python.exe herramientas/campana_paso9.py --fase final --revision-piloto resultados/paso9/piloto/revision.json --salida resultados/paso9/final --trabajadores 3
```

Cada fase publica su protocolo antes de ejecutar y conserva fuentes, versiones,
planes, eventos, estados, pendientes y reportes. Los resultados grandes permanecen
en `resultados/`; la revisión y los resúmenes pequeños se conservarán como evidencia
versionable. Reanudar después de cambiar las fuentes exige usar la copia congelada
de esa fase o una nueva carpeta, según el contrato del paso 8.
