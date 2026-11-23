# Plan de proyecto: simulación y experimentos de defensa frente a ransomware

Fecha: 22 de noviembre de 2026. Estado: ejecución incremental; pasos 0–5 registrados; H1 verificado.
Revisión de alcance: contrastada con las 11 diapositivas de la propuesta inicial.

## 1. Resultado que vamos a entregar

Un simulador que permita definir una red empresarial, introducir una infección,
aplicar medidas defensivas y comparar resultados mediante experimentos repetibles.
Cada resultado tendrá escenario, parámetros, semillas, versión, eventos y métricas.

El alcance académico parte de la
[presentación inicial de RansomWORM](referencias/Propagacion_de_Ransomworm.pdf).
Sus objetivos definen el mínimo comprometido; la investigación posterior precisa
cómo implementarlo y evaluarlo. Se distinguen una primera entrega con los
objetivos principales y una entrega completa que también verifica los secundarios.
Las extensiones por credenciales se harán después de cubrir ese compromiso.
La comparación requisito por requisito y el estado actual están en
[ALINEACION_PRESENTACION.md](ALINEACION_PRESENTACION.md).

Este es el plan de ejecución que se seguirá paso a paso. Se apoya en la
[investigación realizada](INVESTIGACION_SIMULACIONES.md) y desarrolla el
[plan de investigación y validación](PLAN_INVESTIGACION_Y_VALIDACION.md).
El antiguo [plan de implementación](PLAN_IMPLEMENTACION.md) queda como antecedente;
para este alcance, el orden y los criterios de avance son los de este documento.

Las comparaciones serán experimentos propios inspirados en los trabajos revisados.
No se prometerá reproducir sus cifras, curvas o experimentos exactos sin disponer
de sus configuraciones, datos y condiciones originales. Tampoco se supondrá que
una simulación sintética predice porcentajes exactos para una empresa real.

## 2. Decisiones de partida y trazabilidad

Estas son decisiones del proyecto, no requisitos impuestos por las fuentes.

| Referencia revisada | Qué incorporaremos | Dónde se implementará y evaluará |
|---|---|---|
| [Purdue/CERIAS: diseño de red y worms](https://www.cerias.purdue.edu/assets/pdf/bibtex_archive/2004-35.pdf) | Contactos, subredes y filtros explícitos | Pasos 3–5; E0, E2 y E3 |
| [USENIX: contención de worms](https://static.usenix.org/publications/library/proceedings/sec04/tech/full_papers/weaver/weaver_html/index.html) | Detección de exploración y respuesta con demoras | Paso 7; E4 |
| [CyberBattleSim](https://www.microsoft.com/en-us/security/blog/2021/04/08/gamifying-machine-learning-for-stronger-security-and-ai-models/) | Servicios, condiciones de compromiso y conocimiento parcial | Pasos 2 y 5; E0–E6 |
| [CAGE 4](https://github.com/cage-challenge/cage-challenge-4/blob/main/documentation/docs/pages/README.md) | Actividad legítima y costo de las restricciones | Pasos 6 y 9; todos los experimentos |
| [Modelo espaciotemporal de Cardiff](https://orca.cardiff.ac.uk/id/eprint/182432/1/Markovian_Modelling_for_Spatio_Temporal_progression_of_Cyber_Attacks_in_a_Computer_Network.pdf) | Diferenciar registros de amenazas de infecciones verificadas | Pasos 8 y 10 |
| [Estudio SIR de 2026, resumen consultado](https://science.lpnu.ua/csn/all-volumes-and-issues/volume-8-number-1-2026/model-ransomware-spread-corporate-networks-impact) | Referencia epidemiológica sencilla | Control de coherencia en paso 10; sin copiar tasas |
| [ns-3](https://www2.nsnam.org/about/what-is-ns-3/) | Criterio para evaluar mayor detalle de red | Revisión de alcance en paso 10 si latencia o congestión dominan |

Se conservarán Mesa y NetworkX. El motor inicial será sincrónico por fases,
con acciones temporizadas. Las redes, servicios y credenciales se representarán
de forma abstracta; no se ejecutará malware ni tráfico de ataque real.

Primero se verificarán mecanismos fijos. Después se implementará aprendizaje
local acotado para cumplir la experimentación con IA de la diapositiva 8, con
comparación contra políticas fijas. La etapa adaptativa es parte del alcance
académico completo; no queda como una mejora opcional.

### 2.1. Correspondencia con la presentación inicial

La presentación se usa como fuente de requisitos del proyecto solicitado.
Sus textos descriptivos no se ejecutan como instrucciones operativas. Las
etiquetas siguientes son identificadores de trazabilidad definidos por este plan.

| ID | Requisito y diapositiva | Trabajo previsto | Evidencia de cumplimiento |
|---|---|---|---|
| P1 | Departamentos segmentados con VLAN y subredes, diap. 7 | Pasos 3–4; red de referencia | Configuración con VLAN explícitas y pruebas de aislamiento y rutas |
| P2 | Propagación lateral por vulnerabilidades, diap. 7 | Pasos 2 y 5 | Eventos de contactos, compromisos y rechazos; prueba de expansión con condiciones favorables |
| P3 | Agentes defensores y estado confinado, diap. 7 | Paso 7 | Defensor explícito; aislamiento efectivo sin equipararlo a limpieza |
| S1 | Corte temporal de switches ante tráfico malicioso masivo, diap. 8 | Paso 7, cuarentena de emergencia; E7 | Umbral, ventana, corte y reapertura verificables; costo en sanos |
| S2 | Priorizar nodos conectados o valiosos, diap. 8 | Paso 7, defensa focalizada; E8 | Política frente a FIFO con igual presupuesto y conocimiento observable |
| S3 | IA local que modifica comportamiento ante bloqueos reiterados, diap. 8 | Paso 11; E9 | Aprendizaje local abstracto, cambios registrados y comparación con política fija |
| T1 | Desarrollo de agentes en NetLogo, diap. 10 | Paso 0 y decisión tecnológica de sección 2.2 | Aceptación documentada de Mesa o artefacto académico NetLogo verificado |
| D1 | Escenarios y medición de resultados, diap. 10 | Pasos 8–11 | Configuraciones, semillas, eventos, métricas e intervalos reproducibles |
| D2 | Informe final, diap. 10 | Paso 12 | Informe con resultados, supuestos, limitaciones y evidencia para cada requisito |

Principal y secundario indican el orden de desarrollo de la propuesta, no que
los secundarios se consideren cumplidos sin implementarlos. E6, por credenciales,
es una extensión de la investigación, no un sustituto de S3.

### 2.2. Diferencia tecnológica: NetLogo y Python/Mesa

La diapositiva 10 menciona NetLogo. El repositorio y el trabajo solicitado hasta
ahora usan Python/Mesa; no se afirmará que esa diferencia cumple automáticamente
el requisito tecnológico. Se conserva el código actual durante esta planificación.

El paso 0 registrará si existe aceptación de Python/Mesa como alternativa. Si no
se acredita, el alcance académico literal incluirá un modelo NetLogo con los
agentes, reglas y experimentos obligatorios. Se documentará el mapeo entre ambos
motores y se verificarán casos deterministas y métricas compatibles, sin exigir
trayectorias aleatorias idénticas con generadores diferentes. Esta rama debe
resolverse antes de cerrar la aceptación académica y puede requerir reestimar
el esfuerzo; un cambio de motor no se declara realizado por escribir este plan.

## 3. Entregables y estructura prevista

Los nombres siguientes son destinos de trabajo propuestos; los archivos que aún
no existen se crearán durante las etapas correspondientes.

```text
docs/
  MODELO_SIMULACION.md        Estados, reglas, tiempos y alcance
  PARAMETROS.md               Unidades, valores, procedencia e incertidumbre
  EXPERIMENTOS.md             Catálogo definitivo y reproducción
  VALIDACION.md               Pruebas, contrastes y límites
  RESULTADOS.md               Análisis de resultados generados
  ALINEACION_PRESENTACION.md   Evidencia y estado de requisitos académicos
escenarios/
  minimos/                   Casos pequeños con resultados conocidos
  empresa_base.json          Inventario, topología y servicios
  experimentos.json          Variantes, factores y semillas
politicas_red.py             Contacto permitido y motivo de rechazo
propagacion.py               Descubrimiento, intentos y compromisos
defensas.py                  Parcheo, detección, aislamiento y recuperación
adaptacion.py                Aprendizaje local abstracto ante bloqueos
metricas.py                  Eventos y medidas derivadas
ejecutar_experimentos.py     Interfaz por consola, sin necesidad de Tk
analizar_resultados.py       Tablas, intervalos y figuras reproducibles
resultados/<campaña>/        Configuraciones y salidas de cada campaña
test/                       Pruebas del modelo y su integración
```

Se reutilizarán `modelo_agentes.py`, `topologia.py`, `mvp_ransomworm.py` y
`gui_ransomworm.py`. Los módulos nuevos se separarán cuando haya responsabilidad
propia; no se duplicará lógica entre la GUI y la ejecución por consola.

## 4. Secuencia de trabajo

Cada paso termina con una comprobación concreta. Si falla, se corrige antes de
usar su comportamiento como base del siguiente experimento.

### Paso 0 — Registrar el punto de partida

**Tareas:**

- [x] Registrar versión de Python, dependencias, revisión de Git y diferencias
  locales; conservar el código existente y los resultados de referencia.
- [x] Ejecutar las pruebas actuales y guardar el resultado de la línea de base.
- [x] Separar la ejecución del modelo de Tk para que un problema gráfico no impida
  ejecutar campañas. Resolver el entorno Tcl/Tk antes de validar la GUI.
- [x] Registrar el historial del escenario actual de cinco PCs con semilla fija.
- [x] Resolver T1: registrar aceptación de Python/Mesa si existe; en caso contrario,
  planificar el artefacto NetLogo requerido y su verificación antes de cerrar D1/D2.
- [x] Usar la matriz P1–D2 para revisar los hitos; marcar por separado lo planificado,
  implementado y validado, sin confundir esta revisión con ejecución completada.

**Entregable:** registro de línea de base en `docs/VALIDACION.md`.

**Aceptación:** se puede ejecutar el modelo por consola; las fallas conocidas
están identificadas y no se confunden con resultados de la simulación. La decisión
sobre T1 y su evidencia o trabajo pendiente están registrados.

**Dependencia:** ninguna. La revisión anterior encontró 23 pruebas de modelo
correctas y cuatro errores de inicialización de Tk; se comprobará de nuevo al iniciar.

**Cierre del 22/11/2026:** ver [VALIDACION.md](VALIDACION.md): 27 pruebas
correctas fuera del aislamiento, consola y referencia repetible preservadas;
T1 registrado con trabajo pendiente, sin acreditar aceptación académica.

### Paso 1 — Cerrar las preguntas y el contrato experimental

**Tareas:**

- [x] Especificar preguntas: cuánto cambia el alcance y el daño con parcheo,
  restricciones de contacto, segmentación, detección y aislamiento.
- [x] Fijar métricas primarias: proporción de equipos comprometidos únicos y
  proporción de solicitudes legítimas completadas. Mantener ambas separadas.
- [x] Definir métricas secundarias: pico de infectados, daño, tiempos y costos.
- [x] Definir qué significa brote extenso y contención antes de ver los resultados.
  Propuesta inicial sintética: brote extenso = al menos 25 % de endpoints únicos;
  contención estructural = no queda contacto autorizado capaz de propagar desde
  los infectados activos, bajo la configuración vigente. No confundir con extinción.
- [x] Mantener el tiempo en ticks; no convertirlo a segundos hasta calibrarlo.
- [x] Crear registro de parámetros con valor, unidad, rango, fuente y categoría:
  observado, estimado, bibliográfico o supuesto sintético.

**Entregables:** primeras versiones de `MODELO_SIMULACION.md` y `PARAMETROS.md`.

**Aceptación:** cada pregunta tiene intervención, control, métrica y supuesto
identificados; no se empieza a ajustar parámetros para conseguir una curva deseada.

**Dependencia:** paso 0.

**Registro del 22/11/2026:** contrato documental v1 en
[MODELO_SIMULACION.md](MODELO_SIMULACION.md) y
[PARAMETROS.md](PARAMETROS.md). Preguntas, controles, denominadores,
censura y procedencia revisados contra el plan y el MVP; enlaces locales
verificados. Valores pendientes identificados para fijar antes de las
campañas. Sin cambios al motor ni experimentos ejecutados.
El paso 0 fue registrado posteriormente en [VALIDACION.md](VALIDACION.md).

### Paso 2 — Separar estados y fijar la semántica temporal

**Tareas:**

- [x] Separar infección, vulnerabilidad por mecanismo, aislamiento, disponibilidad
  y cifrado. Una PC puede estar infectada y aislada simultáneamente.
- [x] Reemplazar la vulnerabilidad espontánea por configuración inicial y eventos.
- [x] Definir estados de infección, por ejemplo: limpio, comprometido en latencia,
  propagando y eliminado; representar el parcheo como atributo independiente.
- [x] Reemplazar el cambio inmediato durante `shuffle_do` por fases: eventos
  programados → instantánea efectiva → decisiones → resolución → métricas.
- [x] Fijar qué sucede si detección, aislamiento, infección y cifrado coinciden.
  La respuesta generada durante un tick no cancela retroactivamente un contacto.
- [x] Añadir fuentes aleatorias reproducibles y separar inicialización, contacto
  y detección para evitar cambios accidentales al modificar la GUI.

**Aceptación:** en una cadena de tres PCs, el último equipo no se infecta en el
mismo tick en que se infectó el intermedio. Cambiar el orden de iteración no
cambia el resultado cuando se mantienen los mismos sorteos por evento.

**Dependencia:** paso 1.

**Cierre del 22/11/2026:** motor v2 implementado en `mvp_ransomworm.py` y
`modelo_agentes.py`, GUI y exportación adaptadas. Ver semántica en
[MODELO_SIMULACION.md](MODELO_SIMULACION.md) y evidencia en
[VALIDACION.md](VALIDACION.md). Cadena, orden inverso, tiempos y fuentes
aleatorias verificados; 45 pruebas correctas, incluidas cinco de GUI.
Detector provisional y conectividad heredada siguen pendientes de pasos 4–7.

### Paso 3 — Construir topologías declarativas y direcciones estables

**Tareas:**

- [x] Definir un esquema JSON versionado para dispositivos, puertos, interfaces,
  enlaces, departamentos, VLAN, subredes y configuración inicial de equipos.
- [x] Representar VLAN por identificador y pertenencia de puertos; distinguir
  puertos de acceso y enlaces que transportan las VLAN configuradas. No deducir
  segmentación de capa 2 únicamente de la dirección IP.
- [x] Validar puertos numerados, capacidad, interfaz única de PC, direcciones
  duplicadas en un mismo dominio y redes incompatibles.
- [x] Mantener direcciones estables: deshabilitar un switch o conectar otro equipo
  no renumera las PCs existentes. Separar asignación de IP de disponibilidad.
- [x] Representar entrega local y enrutamiento entre subredes; no tratar el router
  como un switch transparente. Definir ida y retorno de una conexión abstracta.
- [x] Añadir escenarios mínimos: dos PCs, dos PCs con switch y dos segmentos
  unidos por router, incluyendo enlaces cortados y rutas ausentes.
- [x] Mantener el ejemplo de cinco PCs para uso didáctico y regresiones.

**Aceptación:** una ruta física no habilita por sí sola comunicación entre redes;
un switch apagado corta el camino y no cambia las IP. Una topología inválida se
rechaza antes de comenzar una corrida. Equipos en VLAN distintas no tienen entrega
local entre sí; el cruce requiere enrutamiento y permisos, incluso compartiendo switch.

**Dependencia:** paso 2.

**Cierre del 22/11/2026:** esquema v1, carga validada antes de crear agentes,
VLAN de acceso/troncales, IP estables y rutas con permisos y retorno. Once
casos mínimos y empresa base de 28 endpoints. GUI y consola permiten cargar
JSON; 64 pruebas correctas, incluidas seis de GUI. Ver
[TOPOLOGIA.md](TOPOLOGIA.md) y [VALIDACION.md](VALIDACION.md).
H1 espera el paso 4; permisos por servicio siguen pendientes.

### Paso 4 — Incorporar servicios y políticas dirigidas

**Tareas:**

- [x] Implementar una consulta única de contacto: origen, destino, servicio,
  contexto y resultado con motivo. Compartirla con ataques y trabajo legítimo.
- [x] Evaluar disponibilidad, camino local o ruta, restricciones entre segmentos,
  firewall de host, aislamiento y servicio ofrecido por el destino.
- [x] Distinguir servicio cerrado, regla denegada, ruta ausente y equipo inaccesible.
- [x] Definir política predeterminada y precedencia de reglas de forma explícita.
- [x] Crear perfiles: permisivo, restricción entre estaciones, separación de
  departamentos y excepciones de servidores/administración.

**Aceptación:** dos PCs del mismo switch pueden tener bloqueado el contacto SMB
sin desactivar el enlace; sigue funcionando una conexión autorizada a un servidor.
Una regla A→B no autoriza automáticamente iniciar B→A; las respuestas de una
sesión permitida se modelan según la semántica documentada.

**Dependencia:** paso 3.

**Cierre del 22/11/2026:** consulta de contacto compartida, servicios,
política dirigida con primera coincidencia y firewalls de entrada/salida.
Cuatro perfiles materializados; respuesta atómica y nuevo inicio inverso
verificados. Escenario v2 con compatibilidad v1; 81 pruebas correctas,
incluidas siete de GUI. Ver [POLITICAS_RED.md](POLITICAS_RED.md) y
[VALIDACION.md](VALIDACION.md). H1 cerrado; actividad empresarial es paso 6.

### Paso 5 — Implementar el mecanismo autónomo por vulnerabilidad

**Tareas:**

- [x] Modelar conocimiento de destinos y descubrimiento limitado. El atacante no
  consulta directamente qué máquinas son vulnerables para elegir siempre aciertos.
- [x] Separar presupuesto de descubrimiento del presupuesto de intentos.
- [x] Seleccionar destinos con política fija documentada, inicialmente con
  preferencia configurable por la subred local.
- [x] Exigir servicio, permiso y vulnerabilidad específica antes de evaluar éxito.
- [x] Introducir latencia hasta poder propagar y demora de cifrado como parámetros
  independientes. Registrar también intentos fallidos y destinos inexistentes.
- [x] Hacer configurable si el equipo cifrado sigue propagando; evitar asumir que
  se detiene automáticamente por tener archivos afectados.

**Aceptación:** sin infectado inicial no aparece infección; con protección contra
este mecanismo no hay compromiso; con probabilidad cero nunca se infecta y con
probabilidad uno un intento elegible tiene éxito. Cada origen respeta su presupuesto.

**Dependencia:** paso 4.

**Cierre del 22/11/2026:** motor v5 con memoria local por IP, consultas
e intentos acotados, preferencia local y seleccion sin estados ocultos.
Servicio, permiso y vulnerabilidad se exigen antes del sorteo. Se registran
fallos y direcciones inexistentes; latencia/cifrado y persistencia verificadas.
Escenario v3 compatible con v1/v2; 102 pruebas correctas, incluidas ocho
de GUI. Ver [PROPAGACION.md](PROPAGACION.md) y
[VALIDACION.md](VALIDACION.md). P2 verificado; H2 espera pasos 6–7.

### Paso 6 — Representar actividad empresarial y daño

**Tareas:**

- [x] Definir roles: estación de usuario, servidor de archivos, servicio de dominio
  y equipo de administración, con dependencias abstractas documentadas.
- [x] Generar solicitudes legítimas por rol: acceso a archivos, servicios de dominio
  y administración autorizada; registrar éxito o motivo de falla.
- [x] Distinguir infección de un equipo de daño en archivos locales o compartidos.
  La capacidad de dañar un recurso compartido requiere permiso de escritura.
- [x] Definir datos y criticidad como unidades abstractas, sin cifrar archivos reales.
- [x] Registrar indisponibilidad de sanos por acciones defensivas y recuperación.

**Aceptación:** cortar todas las comunicaciones elimina contactos, pero también
reduce trabajo legítimo. Cifrar datos remotos no cambia automáticamente el estado
de infección del servidor que los almacena.

**Dependencia:** paso 5.

**Registro:** motor v6, escenario v4 y aceptaci?n en [ACTIVIDAD_EMPRESARIAL.md](ACTIVIDAD_EMPRESARIAL.md).

### Paso 7 — Incorporar prevención y respuesta defensiva

**Tareas:**

- [x] Añadir parcheo inicial y campañas temporizadas, con cobertura explícita.
- [x] Añadir detector basado en eventos observables, por ejemplo cantidad de
  destinos contactados en una ventana, sin acceso directo al estado oculto.
- [x] Modelar alertas, falsos positivos, cobertura, demora y cola de atención.
- [x] Crear un agente defensor explícito con cobertura, memoria de alertas, cola
  y capacidad; el sorteo del propio infectado no sustituye a ese agente.
- [x] Implementar aislamiento de PC, puerto, segmento y corte de switch como
  intervenciones diferentes, con tiempos y costos propios.
- [x] Separar aislamiento, eliminación del malware, restauración y parcheo;
  definir qué permite la reinfección tras recuperar un equipo.
- [x] Añadir reglas fijas de priorización de incidentes, comenzando por orden
  de llegada y después comparando criticidad con igual capacidad.

**Cuarentena de emergencia — S1:**

- [x] Definir una ventana y un umbral de actividad sospechosa por switch a partir
  de eventos observables, con posibles errores; no consultar el malware oculto.
- [x] Cuando se supera el umbral, programar corte temporal, duración y condición
  de reapertura. Añadir espera para evitar cortes repetidos sin estabilización.
- [x] Conservar nodos, enlaces físicos, estados e IP durante el corte; registrar
  qué servicios y equipos sanos pierden disponibilidad y cuándo se restituye.

**Defensa focalizada — S2:**

- [x] Definir criticidad de activos y conectividad relevante en el grafo lógico
  de contactos permitidos de referencia. El grado físico de una PC con interfaz
  única vale uno y no distingue su importancia para este objetivo.
- [x] Priorizar alertas con una puntuación explícita de criticidad y conectividad;
  congelar la referencia o registrar sus actualizaciones para no cambiar prioridades
  accidentalmente por un aislamiento. No usar infecciones no detectadas.
- [x] Comparar FIFO, criticidad, conectividad y combinación con la misma cobertura,
  observaciones, capacidad y latencia del defensor.

**Aceptación:** el defensor no atiende más incidentes que su capacidad; un equipo
aislado no transmite ni recibe contactos prohibidos; recuperarlo respeta los
plazos; apagar un switch afecta también a usuarios sanos. El switch se restituye
en el tick especificado y E8 verifica el orden de atención cuando faltan recursos.

**Dependencia:** paso 6.

**Orden de entrega dentro de este paso:** verificar primero el defensor y el
confinamiento P3 para una demostración principal; añadir después S1 y S2 sin
presentarlos como requisitos ya completados. Esa demostración no espera a E9.

**Registro:** defensor v7, escenarios v5 y controles en [DEFENSA.md](DEFENSA.md). H2/P3 verificados; las campañas E7/E8 siguen en paso 9.

### Paso 8 — Registrar eventos y construir el ejecutor reproducible

**Tareas:**

- [x] Derivar todas las métricas de eventos y estados consistentes, con tick inicial.
- [x] Implementar ejecución individual y por lotes sin interfaz gráfica.
- [x] Materializar configuración efectiva por corrida: topología, roles, defensa,
  semilla del paciente cero, semillas de los procesos y horizonte.
- [x] Guardar manifiesto, serie temporal, resumen y eventos. Registrar versión de
  código, dependencias y hash de configuración; si hay cambios locales, conservarlos.
- [x] Permitir continuar una campaña sin repetir ni sobrescribir corridas completas.
  Registrar errores como errores, sin contarlos como escenarios con cero infecciones.
- [x] Ajustar `.gitignore` al decidir qué datos se versionan: actualmente ignora
  todos los CSV. Versionar al menos escenarios, semillas y resultados de referencia
  pequeños; documentar la conservación del resto de artefactos.

**Aceptación:** repetir la misma configuración con las mismas semillas produce
los mismos eventos y métricas, excluyendo identificadores de ejecución y tiempos
de reloj. Los eventos reconstruyen los conteos publicados.

**Dependencia:** paso 7. La instrumentación básica empieza en paso 2 y crece con
cada módulo; este paso consolida su contrato de salida.

**Registro:** motor v8, ejecutor y contrato de artefactos en [EXPERIMENTOS.md](EXPERIMENTOS.md). Repetición, reconstrucción y reanudación verificadas; D1 continúa con la campaña estadística.

### Paso 9 — Ejecutar los experimentos E0–E5, E7 y E8

- [x] Crear la red empresarial de referencia definida en la sección 5.
- [x] Ejecutar casos mínimos y comprobar los resultados antes de lanzar lotes.
- [x] Ejecutar un piloto de 30 semillas por configuración principal.
- [x] Revisar horizonte, varianza, costo y errores; fijar parámetros de la campaña
  final antes de examinar o seleccionar sus resultados.
- [x] Ejecutar la matriz de la sección 6, incluyendo combinaciones de medidas.
- [x] Ejecutar E7 y E8 para medir los objetivos secundarios S1 y S2; reservar
  E9 para el paso 11 y E6 para la extensión posterior del paso 13.
- [x] Conservar todas las corridas, con y sin brote, y señalar horizontes truncados.

**Orden de campaña:** generar primero una comparación medible de alcance principal
(por ejemplo, E0 frente a E4 con parámetros fijados) y después completar E0–E5,
E7 y E8. La demostración inicial no se confunde con el cierre de toda la campaña.

**Aceptación:** cada fila del catálogo tiene entradas, salidas, réplicas y versión
identificadas. Ninguna mejora se declara solo por una corrida o por una captura.

**Dependencia:** paso 8.

**Registro:** paso 9 cerrado con 2.690 corridas verificadas y 144 pruebas aprobadas. Ver [CAMPANA_PASO9.md](CAMPANA_PASO9.md). H3/D1 quedan sujetos al análisis del paso 10.

### Paso 10 — Analizar, contrastar y revisar la validez

- [x] Comparar distribución, media, mediana y percentiles de cada métrica; calcular
  intervalos para proporciones y para diferencias entre políticas con método declarado.
- [x] Mantener mundo inicial y paciente cero comparables. Usar sorteos emparejados
  por evento cuando proceda; la misma semilla sola no garantiza emparejamiento.
- [x] Reservar semillas distintas para piloto y evaluación; dimensionar las réplicas
  finales con la precisión buscada, propuesta inicial de ±5 puntos porcentuales
  para la probabilidad de brote extenso con confianza del 95 %.
- [x] Analizar sensibilidad a propagación, tiempo de respuesta, vulnerabilidad,
  ubicación inicial y estructura de la red. Reportar efectos conjuntos.
- [x] Contrastar controles del modelo con casos analíticos pequeños, incluida una
  referencia SI/SIR compatible cuando sus supuestos coincidan.
- [x] Si hay observaciones reales comparables, separar calibración y evaluación;
  si no existen, marcar todos los resultados como exploratorios sintéticos.
- [x] Evaluar si omitir congestión o tiempos de protocolo cambia las conclusiones;
  solo entonces justificar un estudio complementario con mayor detalle de red.

**Aceptación:** conclusiones acotadas a parámetros, mecanismo y topología; no se
copian tasas de estudios anteriores ni se usan alertas como infecciones confirmadas.
Para tiempos no observados antes del horizonte, informar censura en vez de asignar cero.

**Dependencia:** paso 9.

**Registro:** análisis sintético y sensibilidad verificados en [ANALISIS_PASO10.md](ANALISIS_PASO10.md): 2.140 corridas de evaluación, 1.000 controles SI y 150 pruebas. La congestión real no se modela; no se extrapola a desempeño de red. T1 y D1 completo siguen pendientes.

### Paso 11 — Implementar IA local adaptativa y ejecutar E9

**Decisión del usuario:** omitido en esta entrega. Se continúa con la GUI y los
experimentos de política fija del paso 9. Las tareas siguientes permanecen
pendientes; S3/E9 no se presenta como implementado ni validado.

- [ ] Definir qué observa cada infectado: destinos descubiertos, éxitos, rechazos
  observables y contadores locales. No darle acceso a reglas o estados ocultos.
- [ ] Definir bloqueo reiterado como parámetro de ventana y cantidad de rechazos;
  registrar cuándo se activa la adaptación.
- [ ] Implementar aprendizaje local acotado, inicialmente un bandido con estrategias
  abstractas de selección de destinos conocidos. Definir exploración, actualización
  y recompensa; no generar código, exploits ni nuevas vulnerabilidades.
- [ ] Mantener las mismas restricciones de red, servicios y presupuesto de intentos
  que la política fija; variar la elección de destinos, no los permisos.
- [ ] Comparar política fija, heurística reactiva y política que aprende. Reiniciar
  memoria por corrida y separar escenarios de ajuste de la evaluación final.
- [ ] Registrar elecciones, recompensas y evolución de parámetros; distinguir un
  cambio manual o heurístico de un cambio producido por aprendizaje.

**Aceptación:** rechazos reiterados pueden cambiar la selección aprendida de forma
reproducible, sin atravesar bloqueos ni violar presupuestos. E9 mide su efecto con
réplicas; superar a la política fija no es requisito ni resultado garantizado.

**Dependencia:** paso 10 y verificación de S1/S2. Este paso cumple S3 dentro del
alcance académico completo; se entrega después de la base fija, no se elimina.

### Paso 12 — Integrar la GUI y cerrar la entrega

- [x] Cargar escenarios y mostrar reglas, roles, servicios, eventos y motivos de
  rechazo; distinguir estado real de lo que conoce el defensor.
- [x] Mostrar departamentos/VLAN, estado confinado, cortes/reapertura de switches
  y prioridades defensivas. La estrategia adaptativa se omite junto con el paso 11.
- [x] Añadir selección de experimentos y comparación de resultados existentes.
- [x] Comprobar que la GUI usa el mismo motor y exporta los mismos datos que la CLI.
- [x] Generar figuras y tablas desde archivos de resultados, sin edición manual.
- [x] Redactar `RESULTADOS.md`, `VALIDACION.md` y comandos de reproducción para el alcance actual.
- [ ] Completar la evidencia P1–D2 y resolver el requisito tecnológico T1.
- [ ] Ejecutar la reproducción completa desde un entorno limpio y registrar su resultado.

**Aceptación:** otra persona genera las tablas y figuras desde configuraciones
versionadas, sin modificar el código. Cada conclusión enlaza datos, configuración
y límites. La entrega principal cubre P1–P3 y la completa además S1–S3, D1/D2 y T1.
La interfaz se valida cuando Tk funcione; las campañas no dependen de ella.

**Dependencia:** paso 10 para una entrega principal; paso 11 para la completa.

**Registro de integración:** [GUI.md](GUI.md) y `evidencia/gui/`. Se integran
las 33 configuraciones del paso 9, ejecución acotada por horizonte, inspección,
comparación y exportación científica compartida con la CLI. No se cierra la
entrega académica completa: T1 y S3/E9 mantienen su estado pendiente/omitido.

### Paso 13 — Extensión posterior por credenciales y E6

- [ ] Representar identidades, permisos y exposición de credenciales como relaciones
  abstractas. Una pertenencia al dominio no equivale a privilegio en todos los equipos.
- [ ] Incorporar un mecanismo alternativo de compromiso que requiera permisos y
  servicio accesible; el parche de otra vulnerabilidad no lo neutraliza por definición.
- [ ] Comparar permisos amplios frente a permisos limitados, manteniendo el mismo
  trabajo legítimo requerido y documentando excepciones administrativas.
- [ ] Repetir E0 y las defensas seleccionadas bajo este mecanismo; incorporar el
  mecanismo mixto solo después de verificar cada uno por separado.

**Aceptación:** credenciales sin permisos suficientes no comprometen destinos;
la comparación permite distinguir efectos del parcheo de efectos de autorización.

**Dependencia:** paso 12 con alcance académico completo. E6 amplía la investigación
y no bloquea ni sustituye la entrega de objetivos de la presentación.

## 5. Red empresarial de referencia

Diseño sintético inicial, modificable por escenario, con 28 endpoints:

- 12 estaciones en Administración: VLAN 10, `192.168.10.0/24`.
- 12 estaciones en Operaciones: VLAN 20, `192.168.20.0/24`.
- Dos servidores de archivos y un servicio de dominio abstracto: VLAN 30,
  `192.168.30.0/24`.
- Una estación de administración técnica: VLAN 40, `192.168.40.0/24`.

El router tendrá cuatro puertos configurados, uno por segmento, usando `.1` como
gateway. Cada departamento tendrá dos switches de ocho puertos en cadena, con
seis estaciones por switch. Los tres servidores compartirán un quinto switch;
la estación administrativa podrá conectarse directamente al router.
Los enlaces entre switches transportarán las VLAN autorizadas por configuración;
las conexiones de estaciones tendrán pertenencia de acceso explícita. En el enlace
directo de administración se configurará el segmento de su interfaz de router.

Se verificarán capacidades antes de correr. Este inventario no implementa Active
Directory real; sus servicios y permisos se abstraen y sus dependencias se documentan.

Política empresarial de referencia propuesta:

| Origen | Destino | Acceso legítimo que se debe conservar |
|---|---|---|
| Estaciones | Servidor de archivos autorizado | Servicio de archivos y permisos según rol |
| Estaciones | Servicio de dominio | Servicios abstractos necesarios del escenario |
| Estación técnica | Equipos administrados | Administración explícitamente autorizada |
| Estación | Otra estación | Según la intervención E2 |
| Administración | Operaciones | Según la intervención E3 y sus excepciones |

La línea de base será **permisiva entre segmentos**, manteniendo estas mismas
subredes y cables. No la llamaremos físicamente plana: conservar la topología
permite atribuir a las reglas las diferencias observadas. Las variantes de
topología física serán experimentos de sensibilidad identificados por separado.

## 6. Catálogo inicial de experimentos

Los valores de esta sección son niveles sintéticos de exploración. Se registrarán
como supuestos y se congelarán en el catálogo definitivo antes de las campañas.

Para E0–E5 se conserva el mismo mecanismo por vulnerabilidad, inventario, carga
legítima y distribución inicial de equipos. El escenario base no tiene respuesta
reactiva; la cobertura de parcheo de referencia se propone en 0 % para aislar
efectos, sin afirmar que represente una empresa real. No se igualará acceso
permitido con éxito garantizado.

| ID | Pregunta e intervención | Niveles iniciales | Control y resultado principal |
|---|---|---|---|
| E0 | ¿Cómo se comporta la línea de base? | Políticas permisivas; paciente cero en cada departamento | Referencia para alcance, daño y servicio |
| E1 | ¿Qué cambia al parchear? | Cobertura 0, 25, 50, 75 y 100 %; ubicación aleatoria y luego priorizada con igual cobertura | E0; diferencia de equipos comprometidos |
| E2 | ¿Qué aporta restringir estaciones entre sí? | Sin restricción; bloqueo del servicio del worm entre estaciones | E0; alcance y solicitudes legítimas |
| E3 | ¿Qué aportan reglas entre segmentos? | Permisivas; necesarias por rol; mismas reglas más E2 | E0 y E2; alcance por departamento y servidores |
| E4 | ¿Qué aporta responder a alertas? | Demora 1, 3 y 5 ticks; capacidad 1 y 3 equipos/tick | E0; seis configuraciones y costo de respuesta |
| E5 | ¿Cómo interactúan las medidas? | Factorial 2×2×2: parcheo 0/75 %, E2 apagado/activo y respuesta apagada/activa | Ocho combinaciones; compromisos y trabajo legítimo |
| E6 | ¿Qué ocurre con permisos comprometidos? | Mecanismo por credenciales; permisos amplios/limitados; luego variante mixta | Nueva línea de base del mecanismo; repetir defensas seleccionadas |
| E7 | ¿Qué aporta cortar switches temporalmente? | Sin corte; aislamiento de PC; corte por umbral con duración y reapertura registradas | Misma observación y detector; contagios y servicio perdido; S1 |
| E8 | ¿Qué aporta focalizar la defensa? | FIFO; criticidad; conectividad lógica; puntuación combinada | Igual cobertura, capacidad y demora; activos críticos y total afectados; S2 |
| E9 | ¿Qué cambia con adaptación local? | Política fija; heurística ante rechazos; aprendizaje local | Misma red, información inicial e intentos; estrategias, daño y contención; S3 |

El orden de ejecución es E0–E5 → E7/E8 → E9 → entrega académica → E6 opcional.
Los identificadores se conservan para mantener trazabilidad con el catálogo previo.

En E4 se congelan cobertura, ventana y umbral del detector; se registra cómo
producen alertas falsas y omisiones. El piloto permite elegir esos parámetros,
sin reutilizar sus semillas en la evaluación final. Se comparará después aislar
PCs frente a cortar switches con igual configuración del detector.

En E5 se usa una única configuración de respuesta, elegida y registrada después
del piloto de E4. Las configuraciones idénticas a E0/E1/E2 se reutilizan cuando
comparten exactamente manifiesto y semillas; no se ejecutan dos veces para
presentarlas como muestras independientes.

Ejes de sensibilidad posteriores: presupuesto de intentos `{1, 3, 5}` por tick,
latencia de propagación `{1, 2, 3}` ticks y daño con propagación persistente o
detenida. Estos valores no se atribuyen al malware real. La probabilidad de éxito
condicionada al intento tendrá rango registrado y controles 0/1; su valor central
se decidirá según evidencia disponible o se declarará sintético.

No se cruzarán todos los factores desde el principio. Se comienza por variaciones
individuales y un factorial pequeño; se amplía si aparece una interacción relevante.

## 7. Protocolo obligatorio de cada corrida

1. Validar escenario y registrar mecanismo, reglas, parámetros y versión.
2. Crear el mundo inicial con inventario y vulnerabilidades materializados.
3. Seleccionar paciente cero por identificador guardado; en una comparación,
   conservarlo infectado aunque la campaña de parcheo proteja otros equipos.
   Este diseño estudia contención posterior a la intrusión, no probabilidad de entrada.
4. Aplicar la intervención conservando todo lo ajeno a ella. Si se amplía parcheo,
   usar una ordenación fija de equipos para que las coberturas sean anidadas.
5. Ejecutar desde tick cero hasta extinción o horizonte. Si la infección se extingue,
   seguir cuando queden recuperación, daño o trabajo legítimo que medir.
6. Guardar eventos, serie y resumen. Señalar si el horizonte termina con infección activa.
7. Validar invariantes y registrar si la corrida es válida, fallida o incompleta.
8. Incorporar la corrida al análisis sin eliminar resultados desfavorables.

Propuesta para el piloto: horizonte de 200 ticks. Si hay truncamiento relevante,
ampliarlo mediante una regla registrada antes de la evaluación final y conservar
la tasa de censura. Un tiempo de contención no observado no se sustituye por 200.

## 8. Contrato de reproducción y comandos previstos

Los comandos siguientes son el contrato que debe implementar la CLI en el paso 8.
**Todavía no existen esos scripts ni argumentos; no son instrucciones ejecutables hoy.**

```powershell
# Validar entradas sin correr la simulación
.\.venv\Scripts\python.exe ejecutar_experimentos.py validar --escenario escenarios/empresa_base.json

# Ejecutar una configuración con semilla y salida identificadas
.\.venv\Scripts\python.exe ejecutar_experimentos.py corrida --experimentos escenarios/experimentos.json --id E0 --semilla 42 --salida resultados/demo

# Ejecutar campaña completa según manifiesto y lista de semillas
.\.venv\Scripts\python.exe ejecutar_experimentos.py campaña --experimentos escenarios/experimentos.json --salida resultados/campaña_01

# Reproducir una corrida guardada y comprobar resultados
.\.venv\Scripts\python.exe ejecutar_experimentos.py reproducir --manifiesto resultados/demo/manifiesto.json

# Regenerar las tablas y figuras del informe
.\.venv\Scripts\python.exe analizar_resultados.py --entrada resultados/campaña_01 --salida resultados/campaña_01/analisis
```

El manifiesto de campaña incluirá lista explícita de configuraciones y semillas,
criterio de parada, versión del esquema y las salidas esperadas. Cada corrida
guardará `configuracion.json`, `manifiesto.json`, `eventos.jsonl`, `serie.csv` y
`resumen.json`. Las figuras se generarán exclusivamente a partir de esos datos.

## 9. Hitos de entrega y seguimiento

| Hito | Pasos | Evidencia exigida para cerrarlo | Estado inicial |
|---|---|---|---|
| H0 — Base reproducible | 0–1 | Línea de base, preguntas y registro de parámetros | Registro completado: [VALIDACION.md](VALIDACION.md) y contrato v1; valores de campaña pendientes |
| H1 — Red y estados verificables | 2–4 | VLAN, subredes, rutas, políticas y pruebas de tiempo; P1 | Verificado: pasos 2–4; 81 pruebas y evidencia en VALIDACION.md |
| H2 — Propagación y defensa | 5–7 | P2/P3, corte temporal y prioridades implementados y verificados | Verificado: pasos 5–7; controles en evidencia/paso7 |
| H3 — Campañas de base y defensa | 8–10 | E0–E5 y E7/E8, datos, sensibilidad y análisis; D1 y evidencia S1/S2 | Pasos 8–10 verificados en el modelo abstracto; T1/D1 completo pendientes |
| H4 — Adaptación local | 11 | E9 verificable, aprendizaje registrado y límites respetados; S3 | Omitido por decisión del usuario; S3/E9 no implementado |
| H5 — Entrega académica completa | 12 | Evidencia P1–D2, T1 resuelto, GUI e informe reproducible | GUI de política fija integrada; T1 y alcance académico completo pendientes |
| H6 — Extensión por credenciales | 13 | E6 con comparaciones separadas; ampliación posterior | Pendiente |

La secuencia prioriza una base fija hasta H3, seguida de adaptación local y cierre
académico H4/H5; las credenciales H6 son posteriores.
Cada paso se cerrará marcando sus tareas, enlaces a cambios, comando de validación,
resultado y decisiones pendientes. Un hito no se cierra porque exista su código:
se cierra cuando se cumple su criterio de aceptación.

### 9.1. Correspondencia con la planificación inicial

La diapositiva 10 contiene estas fechas sin indicar año. Se conservan como
referencias de la propuesta inicial, no como hitos ya alcanzados o compromisos
nuevos de ejecución.

| Etapa de la presentación | Fecha mostrada | Correspondencia con este plan |
|---|---|---|
| Investigación y modelado topológico | 30/9 | Investigación existente y H0/H1 |
| Implementación base y agentes en NetLogo | 14/10 | H1/H2 y resolución explícita de T1 |
| Agentes defensivos y aislamiento | 4/11 | H2, con P3 verificado |
| Simulación integral y medición | 25/11 | H3, demostración del alcance principal y registro de secundarios pendientes |
| Informe | 9/12 | H5 con evidencia y limitaciones; si algo falta, declararlo como pendiente |

Si el calendario corresponde a 2026, al revisar el 22/11 la prioridad inmediata
es P1–P3 y una ejecución medible para el 25/11. El trabajo S1–S3 se desarrolla
por incrementos y debe estar evaluado para afirmar alcance completo en el informe.
No se deduce que las tres primeras etapas se hayan terminado ni que el esfuerzo
restante quepa en esas fechas: el paso 0 debe registrar estado y reestimar con
evidencia. La ausencia de año y la diferencia de tecnología quedan visibles.

## 10. Riesgos y respuesta prevista

| Riesgo | Cómo se detectará | Respuesta |
|---|---|---|
| Parámetros sin evidencia dominan resultados | Sensibilidad y registro de procedencia | Publicar rangos y conclusiones condicionales |
| Modelo demasiado favorable a una defensa | Pruebas de costos, excepciones y fallos de cobertura | Añadir restricciones de capacidad y escenarios adversos |
| Dirección IP cambia al aislar equipos | Pruebas de estabilidad | Separar direccionamiento de estado de enlace |
| Orden de agentes cambia el contagio | Casos de cadena y permutación | Resolución por fases y sorteos por evento |
| Tiempo de ejecución crece demasiado | Medición en piloto | Perfilar y reducir búsquedas repetidas antes de ampliar escenarios |
| GUI y consola discrepan | Comparación de eventos con igual escenario | Motor compartido y lógica de vista separada |
| Se interpreta como réplica de una empresa real | Revisión de cada conclusión y sus datos | Declarar alcance sintético o documentar calibración y evaluación |
| Se omite un objetivo secundario de la propuesta | Matriz P1–D2 y evidencia E7–E9 | No cerrar alcance completo ni sustituir IA local por E6 |
| NetLogo resulta exigencia académica literal | Resolución de T1 en paso 0 | Entregar adaptación verificada o aceptación documentada de alternativa |

## Próxima acción de implementación

Pasos 0–10 registrados; GUI integrada con E0–E5/E7/E8. El paso 11 se omite por
decisión del usuario; no se retoma automáticamente. Uso y exportación en
[GUI.md](GUI.md), datos e informe en [RESULTADOS.md](RESULTADOS.md).
La inspección visual de escritorio requiere el permiso de acceso a Python de
la herramienta de control. T1 y el cierre académico completo siguen pendientes.
