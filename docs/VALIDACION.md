# Línea de base y validación

Registro del paso 0, 22 de noviembre de 2026. El registro preserva el estado
actual; no afirma que el MVP cumpla todavía el contrato experimental objetivo.

## Entorno y preservación

- Python 3.13.15, Windows de 64 bits; intérprete `.venv/Scripts/python.exe`.
- Mesa 3.5.1 y NetworkX 3.7 coinciden con `requirements-gui.txt`.
- Revisión Git: `d7120bfd802bba2aa0ce19d9b0a17893d6170b26`.
- El árbol ya tenía modificaciones locales y archivos sin seguimiento: no se
  restauraron ni descartaron. `README.md` estaba eliminado; existe `docs/README.md`.
- [Entorno completo](evidencia/paso0/base/entorno.json): paquetes instalados,
  configuración y hashes SHA-256 de las fuentes conservadas.
- [Estado Git inicial](evidencia/paso0/base/git-status.txt),
  [diff de archivos seguidos](evidencia/paso0/base/cambios-tracked.patch) y
  copias del código, pruebas y requisitos en `evidencia/paso0/base/fuentes/`.
  El diff por sí solo no incluye archivos sin seguimiento: las copias los preservan.

No se instalaron paquetes ni se modificaron los motores de simulación o GUI.
La lista instalada es evidencia del entorno usado, no una validación de que se
pueda reinstalar todo `requirements.txt` en una máquina limpia.

## Pruebas y separación de Tk

Comandos desde la raíz:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe -m unittest test.test_topologia test.test_router -v
.\.venv\Scripts\python.exe mvp_ransomworm.py
```

Resultado fuera del aislamiento: **27 pruebas correctas**, incluidas las cuatro
de integración con Tk real. [Salida completa](evidencia/paso0/pruebas-completas.txt).
Las pruebas cubren puertos, conexiones, asignación de IP, controles de GUI,
repetición y exportación; no verifican todavía las reglas futuras de VLAN,
servicios, defensor explícito o fases sincrónicas.

En el entorno restringido pasan las 23 pruebas de modelo y fallan cuatro al
crear `tk.Tk()` con `Can't find a usable init.tcl`. Los archivos `init.tcl` y
`tk.tcl` existen en la instalación base; establecer explícitamente TCL_LIBRARY
y TK_LIBRARY no resolvió ese fallo dentro del aislamiento. Ejecutar la suite
fuera de él, sin modificar Python ni esas variables, permite pasar las 27 pruebas.
Se identifica como limitación del entorno restringido, no como instalación rota
ni resultado de propagación. No se omiten ni marcan correctas pruebas fallidas.

El modelo ya estaba separado: `mvp_ransomworm.py` importa Mesa y topología;
`gui_ransomworm.py` importa el modelo y Tk. La captura comprueba que ejecutar
el modelo no carga `tkinter`; no hizo falta refactorizar para obtener consola.
La validación de GUI aquí es automatizada; no incluye revisión visual manual.
Mesa emite una advertencia de deprecación de `seed` a favor de `rng`; no impide
la corrida. Su migración debe conservar o versionar el historial de referencia.

## Corrida de referencia

Se ejecutó el caso de cinco PCs con semilla 42 y valores predeterminados:
vulnerabilidad 0,40; infección 0,60; defensa 0,20; bloqueo tras 3 activaciones.
Se guardaron t=0 y diez ticks en [historial.json](evidencia/paso0/base/historial.json).
Dos instancias independientes producen exactamente el mismo historial; todos
los registros conservan cinco PCs. La consola también se ejecutó correctamente.
Esto verifica repetibilidad del MVP en este entorno, no calibración ni validez
epidemiológica. El historial conserva las reglas actuales, incluido `shuffle_do`.

Para generar otra captura sin sobrescribir la evidencia original:

```powershell
.\.venv\Scripts\python.exe herramientas/registrar_base.py --salida resultados/base-nueva
```

El script copia fuentes y registra paquetes, revisión, diferencias e historial;
no ejecuta las pruebas de Tk. Comparar el historial nuevo con la referencia
permite detectar cambios de comportamiento, que deberán explicarse si son
consecuencia deliberada de los pasos siguientes.

## Tecnología T1 y trabajo previsto

No hay evidencia de aceptación docente de Python/Mesa como sustituto de NetLogo.
Se continúa el desarrollo existente en Mesa, sin declarar resuelto el requisito
académico T1. A falta de esa aceptación, queda planificado un artefacto NetLogo
antes de cerrar D1/D2: agentes de endpoint e infraestructura, estados separados,
reglas de contacto y defensa, escenarios mínimos y experimentos obligatorios.
Su verificación deberá comparar casos deterministas (cadena, aislamiento,
parcheo, corte y reapertura), definiciones de métricas y exportaciones con Mesa.
No se exigirán trayectorias aleatorias idénticas entre generadores diferentes.
El esfuerzo de esa rama requiere reestimación cuando se concrete el motor;
no se ha implementado una migración en este paso.

## Matriz de avance al cerrar el registro

| ID | Planificado | Implementado actualmente | Validado para aceptar el requisito |
|---|---|---|---|
| P1 | Pasos 3–4 | Parcial: infraestructura e IP; sin VLAN explícitas | No; pruebas de red actuales son evidencia parcial |
| P2 | Pasos 2 y 5 | Parcial: contagio probabilístico | No; faltan intentos, servicios y estados separados |
| P3 | Paso 7 | Parcial: cuarentena sorteada | No; falta defensor y aislamiento independiente |
| S1 | Paso 7, E7 | No | No |
| S2 | Paso 7, E8 | No | No |
| S3 | Paso 11, E9 | No | No |
| T1 | Aceptación de Mesa o artefacto NetLogo | Mesa existente; NetLogo ausente | No; decisión académica pendiente |
| D1 | Pasos 8–11 | Referencia de diez ticks; sin campañas | No; captura base no sustituye experimentos |
| D2 | Paso 12 | Documentación de diseño; sin informe final | No |

## Cierre y siguiente paso

El paso 0 queda completado como registro del punto de partida: consola operativa,
fuentes y resultados preservados, pruebas ejecutadas y limitaciones identificadas.
T1 queda registrado con su trabajo pendiente, como permite la aceptación del
paso 0; no queda aprobado académicamente por cerrar este registro.

Junto con el contrato v1 del paso 1, esto permite avanzar al paso 2: separar
infección, vulnerabilidad, aislamiento, disponibilidad y daño; sustituir
vulnerabilidad espontánea por configuración; resolver por fases y fijar tiempos.
La primera prueba será una cadena de tres PCs: la tercera no puede contagiarse
en el tick en que se compromete la segunda. Antes de campañas siguen pendientes
los parámetros identificados en `PARAMETROS.md` y los mecanismos de pasos 2–8.

## Paso 2 — estados independientes y resolución por fases

Implementado y verificado el 22/11/2026. Se retiraron las transiciones inmediatas
de `ComputadoraAgent.step` y el recorrido `shuffle_do`. El motor v2 aplica
eventos → instantánea → decisiones → resolución → registro. Los atributos y
sus tiempos están definidos en [MODELO_SIMULACION.md](MODELO_SIMULACION.md).

La vulnerabilidad se configura al inicio o por eventos explícitos. Aislar no
limpia, limpiar no parchea ni restaura, y el cifrado no elimina infección.
Los sorteos de inicialización, contacto y detección se identifican por evento;
el constructor Mesa usa `rng` y deja de emitir la advertencia de `seed`.
La GUI muestra atributos separados y exporta el detalle por endpoint junto con
la versión. Una pausa automática no se etiqueta como extinción.

Comandos de validación desde la raíz:

```powershell
.\.venv\Scripts\python.exe -m unittest test.test_fases test.test_topologia test.test_router -v
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe mvp_ransomworm.py
```

Resultado: **40 pruebas de motor/red correctas** dentro del aislamiento;
**45 pruebas correctas** en la suite completa fuera de él, incluidas cinco
con Tk real. [Salida guardada](evidencia/paso2/pruebas-completas.txt).
Se verifican cadena con latencia, orden inverso de agentes y contactos con ocho
semillas, ruido en fuentes aleatorias, ausencia de infección espontánea,
probabilidades 0/1, aislamiento en origen/destino, parcheo, reinfección,
coincidencia de detección/cifrado/contacto, restauración, atributos iniciales,
eventos inválidos, inmutabilidad del historial y GUI/exportación.

Evidencia nueva, sin sobrescribir paso 0:

- [Cadena A–B–C](evidencia/paso2/cadena.json): configuración explícita,
  estados t=0…3, eventos y hashes de fuentes. Contactos controlados por el doble
  `Cadena` de `test/test_fases.py`; no es una topología física nueva.
- [Referencia v2](evidencia/paso2/referencia-v2.json): cinco endpoints, semilla
  42, diez ticks, configuración, atributos, eventos y acciones pendientes.
  El historial difiere deliberadamente de v1 por fases, latencia, sorteo inicial
  y por par, y aislamiento persistente. No es una regresión que deba igualarse
  al historial anterior.

Reproducción de la cadena por API:

```python
from test.test_fases import Cadena, inicial

modelo = Cadena(seed=42, num_nodos=3, estado_inicial=inicial(),
                prob_infeccion=1, prob_defensa_it=0, tiempo_t=20, latencia=1)
for _ in range(3):
    modelo.step()
print(modelo.historia)
```

La tercera PC sigue limpia al cierre de t=1 y t=2 y entra LATENTE al cierre
de t=3; B entra LATENTE en t=1 y pasa a PROPAGANDO al cierre de t=2.
Invertir agentes y destinos produce historias y eventos idénticos.
El paso 2 satisface su aceptación. H1 sigue abierto: faltan pasos 3–4.
El detector sigue consultando infección real de manera provisional; no se
declara implementado P3. El motor aún contacta todos los destinos elegibles,
sin descubrimiento, presupuestos, servicios ni políticas dirigidas. Los
experimentos y la calibración siguen pendientes; la prueba de la GUI es
automatizada, sin revisión visual manual.

## Paso 3 — escenarios, VLAN, direccionamiento y rutas

Implementado y verificado el 22/11/2026. El motor v3 carga diccionarios o JSON
con [esquema de red v1](../escenarios/esquema-v1.json), valida toda la
configuración antes de crear agentes y construye el grafo con puertos numerados.
[TOPOLOGIA.md](TOPOLOGIA.md) detalla formato, uso, decisiones y limitaciones.

Cambios y evidencia de aceptación:

| Criterio | Implementación y comprobación |
|---|---|
| VLAN explícitas | Puertos de acceso y troncales; equipos del mismo switch en VLAN distintas no tienen entrega local, aun compartiendo IP/prefijo |
| Ruta física insuficiente | Sin gateway, ruta o permiso de tránsito se rechaza la conexión; el router no reenvía como switch |
| Retorno explícito | Ida correcta con retorno ausente se rechaza; prefijo más específico, siguientes saltos y bucles verificados |
| IP estable | Dirección, máscara y gateway no cambian al apagar switches/routers, cortar enlaces, desconectar o conectar otro endpoint |
| Configuración inválida | Rechazo de puertos duplicados, capacidad insuficiente, referencias ausentes, múltiples interfaces de PC, subredes incompatibles y direcciones duplicadas en un dominio, incluso con enlaces caídos |
| Caso anterior | El ejemplo de cinco PCs mantiene exactamente el historial y los eventos de la referencia del paso 2 |
| GUI | Carga escenarios válidos, conserva corrida anterior al rechazar uno inválido, vuelve a red didáctica y muestra VLAN/departamento |

Se agregaron once escenarios mínimos y la red empresarial de 28 endpoints,
cinco switches y cuatro VLAN. La empresa base autoriza tránsito entre segmentos
y configura un paciente cero en ad01; no incorpora servicios ni carga legítima.
Los archivos son supuestos sintéticos de diseño.

Comandos desde la raíz:

```powershell
.\.venv\Scripts\python.exe -m unittest test.test_escenarios test.test_fases test.test_topologia test.test_router -v
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/dos_segmentos_router.json --ticks 3
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/sin_ruta.json --ticks 1
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_base.json --ticks 0
```

Resultado final: **64 pruebas correctas**, incluidas seis de GUI con Tk real,
ejecutadas fuera del aislamiento por la limitación de Tcl registrada en paso 0.
[Salida de pruebas](evidencia/paso3/pruebas-completas.txt).
Se ejecutaron también los comandos de consola de escenarios con ruta, sin ruta
y empresa base. La revisión de GUI es automatizada, sin inspección visual manual.

[resumen-red.json](evidencia/paso3/resumen-red.json) conserva las configuraciones
de los doce escenarios, versiones de motor y sorteos, entorno, direcciones,
consultas representativas de ida/retorno, estados t=0…3 y hashes de fuentes y
escenarios. Incluye el corte y reapertura de sw-ad1 con igualdad de direcciones
de toda la empresa. Las referencias de pasos 0 y 2 no se sobrescribieron.

La prueba antigua que esperaba no asignar IP a través de un switch apagado se
actualizó: la asignación queda separada de disponibilidad. El asignador de la
API anterior mantiene reservas y rechaza que un gateway ocupe la IP reservada
a un endpoint. En escenarios declarativos las direcciones son explícitas.

El paso 3 satisface su aceptación; **H1 sigue abierto hasta completar el paso 4**.
P1 tiene evidencia implementada de departamentos, VLAN y rutas; su aceptación
completa espera las políticas dirigidas del paso 4. P2/P3, S1–S3, campañas y
resolución académica T1 mantienen los pendientes ya registrados.

## Paso 4 — servicios y políticas dirigidas; cierre de H1

Implementado y verificado el 22/11/2026. El motor v4 comparte
`consultar_contacto` entre propagación por SMB y evaluación de solicitudes
legítimas. La consulta revisa estado, aislamiento, ida/retorno de red, política
global, firewall de salida/entrada y servicio ofrecido. Devuelve motivo y regla
sin consumir sorteos ni modificar el modelo. Las reglas y la semántica de
retorno están documentadas en [POLITICAS_RED.md](POLITICAS_RED.md).

Se agregó el esquema de escenario v2 con catálogo de servicios, roles, servicios
ofrecidos y firewalls. Los archivos v1 se conservan; se validan y normalizan en
memoria a estaciones con SMB y política permisiva. Los roles de servidores no
se infieren por nombres. [empresa_servicios.json](../escenarios/empresa_servicios.json)
declara explícitamente los servicios de los 28 endpoints. Se conserva la versión
aleatoria 2, el historial del caso didáctico y la proyección de sus eventos;
los eventos nuevos agregan servicio, contexto, permiso, motivo, regla y caminos.

Aceptación demostrada en
[servicios_smb.json](../escenarios/minimos/servicios_smb.json):

- Dos estaciones del mismo switch tienen red alcanzable, pero SMB entre ellas
  queda denegado sin apagar enlaces. El acceso SMB al servidor sigue permitido.
- Con probabilidad de compromiso 1, la segunda estación sigue limpia y el
  servidor entra en latencia al cierre de t=1.
- Permitir A→B no permite un nuevo inicio B→A. La respuesta atómica de la misma
  solicitud usa el retorno de red sin reevaluar reglas de inicio inversas.
- Primera regla coincidente, acción predeterminada, selectores combinados,
  firewall de salida/entrada, ruta ausente, retorno ausente, servicio cerrado,
  disponibilidad, cifrado y aislamiento están verificados por separado.
- Los perfiles permisivo, restricción entre estaciones, separación de
  departamentos y empresa con excepciones están materializados y probados.

Resultado final: **81 pruebas correctas**, incluidas siete de GUI con Tk real.
La suite completa se ejecutó fuera del aislamiento por la limitación de Tcl ya
registrada. [Salida de pruebas](evidencia/paso4/pruebas-completas.txt).
La GUI carga v1/v2, permite elegir perfil al reiniciar, conserva la corrida ante
una selección inválida y exporta perfil y tabla global. Se agregó desplazamiento
vertical para mantener accesibles los controles. La revisión es automatizada;
no se realizó inspección visual manual.

Comandos desde la raíz:

```powershell
.\.venv\Scripts\python.exe -m unittest test.test_politicas test.test_fases test.test_escenarios test.test_router test.test_topologia -v
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/servicios_smb.json --consultar computadora1 computadora2 smb
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/servicios_smb.json --consultar computadora1 computadora3 smb
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_servicios.json --perfil empresa --consultar admin01 op01 administracion
```

Se ejecutaron los tres diagnósticos de consola: denegado, permitido y permitido,
respectivamente. [contactos.json](evidencia/paso4/contactos.json) conserva las
tablas materializadas de los cuatro perfiles, consultas, caso de aceptación,
configuración, parámetros, estados, eventos, entorno y hashes. Se generó con
`herramientas/verificar_politicas.py`; usar `--salida` con otro nombre para
repetir sin sobrescribir. La evidencia anterior no se modificó.

**Paso 4 y H1 completados.** P1 queda implementado y validado para este motor:
departamentos, VLAN/subredes, rutas y políticas explícitas con pruebas de
aislamiento. La aceptación académica completa sigue dependiendo de T1 y del
resto de requisitos. La evaluación de una solicitud registra acceso permitido,
no trabajo empresarial completado; la generación de actividad es paso 6.
P2/P3 siguen parciales: faltan descubrimiento, presupuestos y condiciones de
propagación del paso 5, y defensor observable del paso 7. S1–S3, campañas e
informe siguen pendientes. No se presentan estos diagnósticos como experimentos
finales ni como predicción de una empresa real.

## Paso 5 — conocimiento parcial y mecanismo por vulnerabilidad

Implementado y verificado el 22/11/2026. El motor v5 utiliza
`PropagacionVulnerabilidad`: selecciona direcciones desde memoria local y rangos
de descubrimiento, sin filtrar destinos por susceptibilidad. El evaluador consulta
existencia, servicio, permisos, estado y vulnerabilidad `worm` después de elegir.
[PROPAGACION.md](PROPAGACION.md) especifica tiempos, política, presupuesto y límites.

| Criterio | Evidencia verificada |
|---|---|
| Conocimiento parcial | Caché por origen; descubrimientos disponibles desde t+1; sin herencia global al comprometer o limpiar |
| Sin selección por vulnerabilidad | Cambiar vulnerabilidades con iguales direcciones y semillas conserva la selección; se intentan protegidos y ya infectados |
| Presupuestos separados | Contadores por origen/tick para descubrimiento e intentos; fallos y direcciones inexistentes consumen sus presupuestos |
| Política fija | Preferencia local 0…1, elección dentro de clase y alternativa si una clase se agota; sin repetición dentro del tick |
| Precondiciones | Ruta, servicio y reglas se comprueban antes del sorteo; solo susceptibles vulnerables al mecanismo son elegibles |
| Controles 0/1 | Con éxito 0 no hay nuevos compromisos; con 1 un intento elegible tiene éxito; protegido no se compromete y sin fuente no hay propagación |
| Resolución temporal | Latencia y cifrado independientes; emisión tras cifrado configurable; múltiples éxitos al mismo destino generan un compromiso único |

Resultado: **102 pruebas correctas**, incluidas ocho de GUI con Tk real.
La suite completa se ejecutó fuera del aislamiento por la limitación de Tcl
registrada en el paso 0. [Salida completa](evidencia/paso5/pruebas-completas.txt).
Las pruebas de fases/políticas anteriores usan ahora cachés declaradas en sus
fixtures, sin volver a introducir conocimiento omnisciente en el motor.

Los escenarios v1/v2 originales se mantienen; se validan y normalizan a v3 con
la configuración sintética documentada. Se agregaron tres mínimos y
[empresa_propagacion.json](../escenarios/empresa_propagacion.json). La GUI respeta
los presupuestos del JSON al cargar, permite cambiarlos al reiniciar y exporta
la configuración y memoria por tick. Rechaza cambios inválidos sin perder la
corrida. La pausa automática conserva la progresión de una infección latente
aunque ya se haya cifrado; no se interpreta una pausa como eliminación.
La revisión de GUI es automatizada, sin inspección visual manual.

Comandos desde la raíz:

```powershell
.\.venv\Scripts\python.exe -m unittest test.test_propagacion test.test_fases test.test_politicas test.test_escenarios test.test_router test.test_topologia -v
.\.venv\Scripts\python.exe -m unittest discover -v
.\.venv\Scripts\python.exe herramientas/verificar_propagacion.py --salida resultados/propagacion-nueva.json
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_propagacion.json --descubrimientos 3 --intentos 1 --preferencia-local 0.8 --ticks 4
```

[propagacion.json](evidencia/paso5/propagacion.json) contiene siete casos: descubrimiento
y éxito, probabilidad cero, protegido, sin infectado, caché explícita, destino
inexistente y empresa. Cada caso conserva configuración materializada, parámetros,
semilla, estados, memoria, eventos, acciones pendientes y hashes de fuentes; el
generador comprueba conteos contra presupuestos. En el caso mínimo, pc-b se
descubre en t=1 y se compromete al cierre de t=2. Los controles de protección,
probabilidad cero y ausencia de infección no producen compromisos nuevos.

Se conserva el protocolo de sorteos v2, pero cambian las identidades de eventos
y las decisiones por conocimiento/presupuesto. El historial v5 no pretende ser
idéntico al de v4 o anteriores. El ejemplo de cinco PCs conserva su inventario,
direcciones y estado inicial; se verifica repetición entre dos instancias y entre
su versión didáctica y declarativa. La evidencia de pasos previos no se sobrescribe.

**Paso 5 completado; P2 implementado y validado para este mecanismo abstracto.**
H1 sigue verificado y H2 espera actividad empresarial/daño (paso 6) y prevención/
respuesta defensiva (paso 7). Los valores 3 consultas, 1 intento, preferencia 0,8
y ventanas iniciales /28 son supuestos de diseño, no calibración ni ajuste para
producir una curva. No se ejecutaron campañas estadísticas ni se implementó aún
aprendizaje, defensor observable o propagación por credenciales.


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

## Integración de la GUI con el paso 9

Por decisión del usuario se omite el paso 11/E9 y se integra la interfaz con el
alcance de política fija. [GUI.md](GUI.md) describe controles, inspección,
comparación y exportación; [RESULTADOS.md](RESULTADOS.md) enlaza los informes.

La suite ampliada contiene 156 pruebas, incluidas 15 con Tk real. Comprueba
temporizadores, pausa/reinicio, entradas inválidas, horizonte fijo, tratamiento
de errores del motor, carga de catálogo/resultados e inspección. En E7 los siete
artefactos científicos GUI/CLI coinciden byte por byte para el mismo caso,
semilla y horizonte. La demo materializa vulnerabilidades al exportar y reproduce
historia y eventos. Las exportaciones parciales declaran su horizonte solicitado.

Evidencia: `evidencia/gui/pruebas-completas.txt`, `validacion.json` y
`arranque-externo.txt`, generados por `herramientas/verificar_gui.py` en un
entorno aislado instalado solamente con `requirements-gui.txt`. Se verifica
además la carga y ejecución de un caso empresarial desde una carpeta externa.
Esta comprobación no sustituye la reproducción de las campañas completas desde
cero, que sigue siendo un requisito separado del cierre académico.

La revisión visual mediante Computer Use mostró el permiso de acceso a Python
en lugar de la ventana solicitada; permanece pendiente de esa autorización.
No se declara una inspección visual completada. T1 y S3/E9 no se dan por resueltos.
