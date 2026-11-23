# Investigación de simulaciones de propagación y defensas empresariales

Consulta: 22 de noviembre de 2026. Revisión dirigida de fuentes primarias;
no es una revisión sistemática ni una reproducción experimental de sus resultados.
Plan de trabajo: [PLAN_INVESTIGACION_Y_VALIDACION.md](PLAN_INVESTIGACION_Y_VALIDACION.md).

El alcance de implementación se concretó después en el
[plan de proyecto](PLAN_PROYECTO_EXPERIMENTOS.md), revisado contra la
[presentación inicial](ALINEACION_PRESENTACION.md). En esa revisión, las VLAN y
la experimentación con IA local forman parte del compromiso académico completo;
las recomendaciones exploratorias de esta investigación se subordinan a él.

## Recomendación para este proyecto

Continuar con Mesa y NetworkX, incorporando un modelo estocástico de contactos
por servicio y políticas de acceso. La recomendación es una decisión de diseño
para nuestras preguntas: comparar medidas defensivas con resultados reproducibles.
No implica que este motor sea más fiel que cualquier alternativa.

La prioridad es representar correctamente por qué un contacto puede ocurrir,
por qué puede comprometer un equipo y cuándo una defensa interviene. Dibujar
routers, asignar IP y contar vecinos no permite todavía responder esas preguntas.

Se propone un primer escenario de propagación autónoma por un servicio vulnerable,
inspirado en el mecanismo de WannaCry. Después se añadirá una variante separada
que utilice permisos de credenciales comprometidas. No se mezclarán ambos casos
en una probabilidad universal de infección.

## 1. Qué hacen trabajos y herramientas comparables

### 1.1. Impact of Network Design on Worm Propagation — Carrier, Jeyaraman y Sellke

El trabajo de Purdue/CERIAS compara diseños empresariales de aproximadamente
10.000 equipos con worms semejantes a Code Red II y Nimda. Amplía NWS con
subredes, enrutamiento y filtrado. Trabaja por ciclos: los infectados exploran
destinos y los filtros pueden impedir la entrega del contacto. Distingue
propagación por exploración de red de propagación por correo.

También declara tiempos elegidos arbitrariamente. Por eso sus tiempos concretos
no deben trasladarse a nuestra simulación como mediciones. Su resultado sobre
la eficacia de filtros depende de los mecanismos incluidos; un canal lógico
alternativo puede cambiar la conclusión.

**Aplicación propuesta:** contactos explícitos, descubrimiento limitado y
políticas independientes de los cables; separar mecanismos de propagación.

Fuente: [informe original, CERIAS 2004-35](https://www.cerias.purdue.edu/assets/pdf/bibtex_archive/2004-35.pdf),
especialmente secciones 3, 4 y 6. Se consultó el texto del informe; no se ejecutó
su simulador ni se comprobó una distribución de código.

### 1.2. Very Fast Containment of Scanning Worms — Weaver, Staniford y Paxson

Este trabajo de USENIX Security 2004 estudia detección de exploraciones y
contención mediante bloqueo, incluyendo cooperación entre dispositivos. Combina
análisis de trazas y simulaciones; distingue sensibilidad, falsos positivos y
condiciones en las que el brote puede superar la capacidad de contención.

Una limitación explícita es que las trazas evaluadas corresponden al enlace de
acceso, no a tráfico interno empresarial. También idealiza en parte el tiempo
de comunicación entre dispositivos cooperantes. Es evidencia metodológica útil,
no una tasa de detección transportable a cualquier empresa actual.

**Aplicación propuesta:** detector por ventana temporal, demora de respuesta,
falsos positivos y capacidad limitada. Evitar que detectar equivalga a curar.

Fuente: [artículo original en USENIX](https://static.usenix.org/publications/library/proceedings/sec04/tech/full_papers/weaver/weaver_html/index.html).
Se revisaron descripción, evaluación y limitaciones; no se reprodujo el algoritmo.

### 1.3. CyberBattleSim — Microsoft

Es un entorno abstracto de movimiento lateral posterior a una intrusión. Define
máquinas con propiedades, vulnerabilidades y valor; representa comunicaciones
por protocolo y un atacante que descubre información progresivamente. Incluye
acciones defensivas y permite estudiar agentes mediante aprendizaje por refuerzo.

**Aplicación propuesta:** separar lo que realmente existe de lo que conoce el
atacante; representar condiciones de acceso y activos con diferente importancia.
No hace falta introducir aprendizaje por refuerzo para aprovechar este diseño.

Su abstracción no equivale a reproducir el comportamiento de Windows ni los
tiempos de un ransomware. La documentación del repositorio indica que sus
topologías y modelos son ficticios.

Fuentes: [explicación original de Microsoft](https://www.microsoft.com/en-us/security/blog/2021/04/08/gamifying-machine-learning-for-stronger-security-and-ai-models/)
y [repositorio oficial](https://github.com/microsoft/CyberBattleSim).
Se revisó la documentación; no se instaló ni se evaluaron sus agentes.

### 1.4. CybORG / CAGE Challenge 4

CAGE 4 utiliza CybORG para representar una empresa dividida en zonas con
políticas de comunicación y agentes ofensivos, defensivos y usuarios legítimos.
Las acciones de los usuarios requieren servicios. Si una defensa bloquea una
conexión legítima o deja un equipo indisponible, también existe una penalización.
Contempla observaciones imperfectas, falsas alertas y cambios de prioridades.

**Aplicación propuesta:** medir trabajo legítimo completado y pérdida de servicio,
además de infecciones. Evita declarar ganadora a una política que apaga toda la red.
Las capacidades de observación del defensor deben ser explícitas.

Es un escenario sintético para evaluar agentes; no demuestra que sus parámetros
reproduzcan una red Windows concreta ni constituye por sí mismo un modelo de worm.

Fuentes: [especificación oficial del escenario](https://github.com/cage-challenge/cage-challenge-4/blob/main/documentation/docs/pages/README.md)
y [CybORG](https://github.com/cage-challenge/CybORG).
Se revisó la especificación; no se ejecutó el entorno.

### 1.5. Modelling Spatio-Temporal Progression of Cyberattacks in Data Networks

Awan, Knight, Rana y Burnap combinan un modelo por máquina con un modelo
markoviano entre subredes, utilizando registros IDS/IPS de una universidad.
Analizan cambios de aislamiento y recuperación, y contrastan parte de la
simulación con resultados analíticos.

La limitación decisiva está en su sección de datos: suponen que cada instancia
de amenaza infecta una máquina distinta. Una alerta de intento o consulta
sospechosa no prueba por sí sola una infección. Por ello no adoptaremos esas
tasas como probabilidad de compromiso de Windows.

**Aplicación propuesta:** calibrar por segmento y configuración con evidencia
observable; separar alertas, intentos e infecciones confirmadas.

Fuente: [manuscrito de los autores en Cardiff](https://orca.cardiff.ac.uk/id/eprint/182432/1/Markovian_Modelling_for_Spatio_Temporal_progression_of_Cyber_Attacks_in_a_Computer_Network.pdf).
Se revisó el texto disponible, especialmente sus supuestos de datos. No se
verificaron los registros originales ni se reprodujeron sus resultados.

### 1.6. Modelo SIR de ransomware y segmentación — Harasymchuk y Kasatkin, 2026

El resumen editorial describe un grafo en Python/NetworkX con dinámica SIR y
compara red plana, segmentada y controles asociados a Zero Trust. Es cercano
al objetivo educativo del repositorio.

**Aplicación propuesta:** mantener un escenario epidemiológico sencillo como
referencia de comparación. No asumir que SIR basta para describir servicios,
credenciales, cifrado y actividad empresarial.

Alcance de lectura: se consultó el resumen editorial, no el artículo completo,
sus datos o su código. No se verificaron parámetros ni porcentajes de mejora.
No se utiliza como evidencia cuantitativa de eficacia real.

Fuente: [página editorial y DOI](https://science.lpnu.ua/csn/all-volumes-and-issues/volume-8-number-1-2026/model-ransomware-spread-corporate-networks-impact).

### 1.7. ns-3 como alternativa de nivel de red

La documentación oficial presenta ns-3 como simulador de redes de eventos
discretos orientado a investigación. Permite estudiar protocolos y componentes
de red con mayor detalle que un grafo de contactos.

**Decisión propuesta:** reservar una integración o migración para preguntas sobre
congestión, colas, pérdidas o latencias de protocolo. Para comparar permisos,
parcheo y reacción defensiva, comenzar con contactos abstractos verificables.
Cambiar de motor no aporta automáticamente un modelo de ransomware válido.

Fuente: [descripción oficial de ns-3](https://www2.nsnam.org/about/what-is-ns-3/).
Se consultó su alcance; no se evaluó ni instaló un modelo de malware.

## 2. Comportamientos Windows que deben fundamentar el diseño

### Dos mecanismos diferentes

El análisis de WannaCry documenta propagación mediante una vulnerabilidad de
SMB en equipos accesibles sin el parche. Para el escenario correspondiente,
tener un servicio alcanzable no será suficiente: deberá existir la debilidad
requerida. [Análisis original de Microsoft](https://www.microsoft.com/en-us/security/blog/2017/05/12/wannacrypt-ransomware-worm-targets-out-of-date-systems/).

El análisis de Petya describe propagación por vulnerabilidades y mediante
credenciales o sesiones existentes. Por tanto, un parche contra una vulnerabilidad
no equivale a protección contra todos los mecanismos. Para nuestra extensión,
la autorización asociada a identidades será una condición distinta del estado
de parcheo. [Análisis original de Microsoft](https://www.microsoft.com/en-us/security/blog/2017/06/27/new-ransomware-old-techniques-petya-adds-worm-capabilities/).

Estas referencias describen incidentes históricos. Se usarán como casos definidos,
no como prueba de que todas las redes Windows actuales tengan esa exposición.

### Prevención sin anular el funcionamiento empresarial

Microsoft diferencia bloquear SMB entrante en equipos que no ofrecen recursos
de mantener conexiones necesarias hacia servidores y controladores de dominio.
La política del simulador debe representar esas excepciones y su costo operativo.
[Guía de Microsoft](https://support.microsoft.com/en-gb/servicing/os/windows-server/2020/03/preventing-smb-traffic-from-lateral-connections-and-entering-or-leaving-the-network).

No llamaremos Zero Trust a un simple interruptor que bloquea PCs. NIST distingue
la ubicación de red de la confianza y exige considerar autorización y recursos.
En la primera versión usaremos nombres concretos: aislamiento entre estaciones,
reglas por servicio y restricciones entre segmentos.
[NIST SP 800-207](https://csrc.nist.gov/pubs/sp/800/207/final).

## 3. Auditoría de nuestra implementación

Los siguientes hallazgos provienen del código local, no de las fuentes externas.

| Implementación actual | Implicación para el experimento | Cambio propuesto |
|---|---|---|
| `SANO` pasa a `VULNERABLE` por sorteo cada tick | El paso del tiempo introduce debilidades espontáneas | Vulnerabilidad inicial y eventos explícitos de parcheo |
| El destino consulta si existe algún infectado alcanzable | No hay presupuesto ni registro de intentos por origen | Acciones limitadas de descubrimiento y contacto |
| `computadoras_alcanzables()` recorre infraestructura activa | Un camino basta aunque IP, servicio o políticas no permitan el contacto | Consulta dirigida por servicio con motivos de rechazo |
| `shuffle_do("step")` modifica estados durante el recorrido | El orden puede habilitar contagios dentro del mismo tick | Lectura del estado anterior y aplicación conjunta, o eventos temporales |
| `CUARENTENA` vuelve a `SANO` en una activación | Se mezclan aislamiento, limpieza y recuperación | Variables y plazos independientes |
| `BLOQUEADO` deja de actuar | Se supone que el cifrado detiene el worm | Daño y capacidad de propagación separados |
| La defensa se decide por sorteo del propio infectado | La defensa no observa, inspecciona ni consume recursos | Detectores con evidencia, demoras y capacidad |
| El router asigna IP, pero no evalúa rutas para el contagio | El direccionamiento todavía no restringe movimiento | Reglas de subred y encaminamiento, con validación |
| La IP se recalcula por nombre al cambiar conexiones | El aislamiento podría provocar renumeraciones artificiales | Direcciones estables; asignación separada de conectividad |
| `nx.Graph` admite un enlace por pareja de nodos | No representa enlaces paralelos entre dos dispositivos | Mantener esta restricción explícita; evaluar `MultiGraph` solo si hace falta |

Línea de base verificada con:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s test -v
```

Resultado: 27 pruebas descubiertas; 23 de router/topología pasan y 4 de GUI
fallan al inicializar Tk porque el entorno no encuentra `init.tcl`. Esto verifica
parte de la implementación actual; no valida que la propagación reproduzca un
incidente real. Esta entrega no cambia el código del simulador.

## 4. Modelo propuesto para especificar antes de programar

Lo que sigue es nuestra propuesta de diseño, motivada por la comparación anterior;
no es una descripción de funciones ya implementadas ni una norma de los artículos.

### Entidades y capas

- Infraestructura: puertos, enlaces, switches y routers, con disponibilidad.
- Direccionamiento y políticas: subredes, VLAN si corresponde, rutas y reglas
  dirigidas por origen, destino y servicio.
- Equipos: estación, servidor de archivos, servicio de dominio y equipo de
  administración; servicios, parcheo, criticidad y datos asociados.
- Identidades, en una segunda versión: permisos y alcance de credenciales
  comprometidas, representados con relaciones abstractas.
- Actividad legítima: solicitudes de servicio y dependencias entre equipos.
- Observaciones: eventos que un detector puede ver, con errores y demoras.

Un mismo equipo tendrá dimensiones independientes: infección, aislamiento,
vulnerabilidad por mecanismo, disponibilidad y daño. Un equipo aislado no está
necesariamente limpio y un equipo cifrado no queda necesariamente desconectado.

### Secuencia temporal inicial

Se propone un motor por fases con tiempos explícitos, compatible con Mesa:

1. Tomar una instantánea de equipos, conectividad y defensas al inicio del tick.
2. Ejecutar eventos ya programados de parcheo, aislamiento o recuperación según
   una precedencia documentada; esos eventos fijan el estado usado en este tick.
3. Generar descubrimientos y contactos desde el conjunto de infectados que ya
   estaba activo; no elegir únicamente equipos que el atacante sabe vulnerables.
4. Evaluar camino, reglas, servicio, condición de compromiso y duración.
5. Producir observaciones y programar nuevas respuestas; evitar reacción
   retroactiva que borre un contacto ya completado.
6. Aplicar compromisos y daño; los nuevos infectados actúan desde el siguiente tick.
7. Registrar eventos, actividad legítima y métricas.

La precedencia exacta entre eventos de igual tiempo será parte de la especificación
y de las pruebas. Si interesa resolver demoras menores que un tick, se evaluará
un motor de eventos; no se añadirán fracciones de tiempo sin semántica definida.

### Contenido mínimo de cada evento

Identificador de corrida, tiempo, origen, destino, servicio, mecanismo, resultado
y motivo: sin camino, regla denegada, servicio cerrado, equipo protegido,
objetivo ya comprometido, intento fallido o infección exitosa. Registrar también
origen de la detección, momento de aislamiento y duración de indisponibilidad.

## 5. Diseño de experimentos

Los valores siguientes definen ejes a variar, no probabilidades reales conocidas.
Antes de asignar cifras se definirá su procedencia y rango de incertidumbre.

| Escenario | Intervención que se compara | Condición que se debe conservar |
|---|---|---|
| E0 | Línea de base permisiva | Misma población, servicios y amenaza |
| E1 | Mayor cobertura o rapidez de parcheo | Mismas políticas de contacto |
| E2 | Restricción lateral entre estaciones | Acceso empresarial necesario explícito |
| E3 | Restricción entre segmentos | Políticas internas de cada segmento identificadas |
| E4 | Detección y aislamiento | Cobertura, demora, errores y capacidad declarados |
| E5 | Combinación de medidas | Comparaciones individuales previas |
| E6 | Variante por credenciales | Cambio de mecanismo identificado, sin mezclar resultados con E0 |

Primero se usarán escenarios mínimos de dos o tres equipos con resultado esperado.
Luego una red con estaciones de al menos dos departamentos, servidores de archivos
y servicios de dominio/administración. Su tamaño será sintético y declarado.
La estrella actual de cinco PCs sirve para pruebas, pero no para extrapolar
la eficacia de una segmentación empresarial.

Medir por corrida:

- Equipos comprometidos únicos, activos y acumulados, y tiempo al primer servidor
  crítico afectado. No sumar dos veces reinfecciones como equipos distintos.
- Intentos y rechazos por causa, mecanismo y segmento.
- Datos afectados y equipos cifrados, por separado del estado de infección.
- Tiempo de detección, aislamiento, contención y recuperación, con definiciones
  operativas. Sin introducciones externas, extinción significa cero agentes
  capaces de seguir propagando; contención no tiene por qué implicar eso.
- Solicitudes legítimas fallidas y tiempo de servicio perdido, ponderado por
  criticidad cuando se justifique.
- Corridas sin brote, brotes extensos y corridas con infección activa al terminar.

Ejecutar múltiples semillas y variar paciente cero, distribución de vulnerabilidades
y topología. Dimensionar las réplicas por precisión y variabilidad de un piloto.
Reportar media, mediana, percentiles e intervalos apropiados; analizar diferencias
emparejadas solo cuando el diseño aleatorio lo permita. Registrar versión,
configuración, horizonte y semillas, incluyendo fuentes de aleatoriedad separadas
para topología, infección y detección cuando se justifique.

## 6. Qué datos hacen falta para hablar de fidelidad

Crear un registro de parámetros con unidad, fuente, fecha, rango, incertidumbre
y etiqueta: observado, estimado, tomado de literatura o supuesto sintético.
No interpretar una puntuación de severidad de vulnerabilidad como una probabilidad
directa de infección.

Para calibrar un caso concreto harán falta inventario de activos/servicios,
políticas efectivas de comunicación, cobertura de parches y registros de tiempos
de detección y respuesta. Un intento bloqueado no cuenta como infección confirmada.
La calibración deberá reservar observaciones o escenarios para evaluación posterior.

Sin esos datos, el producto entregará comparaciones bajo supuestos y análisis
de sensibilidad. No será justificable afirmar que una empresa real tendrá un
porcentaje preciso de infecciones o un tiempo exacto de contención.

## 7. Secuencia de implementación recomendada

1. Especificar atributos, estados, precedencia y métricas con ejemplos mínimos.
2. Implementar políticas de contacto y direcciones estables. Pruebas: bloquear
   tráfico local sin depender del router y mantener excepciones autorizadas.
3. Implementar descubrimiento, contactos limitados y vulnerabilidad por mecanismo.
   Pruebas: sin infección inicial no hay brote; sin condición requerida no hay
   compromiso; nuevos infectados no propagan en el mismo tick.
4. Separar infección, aislamiento, cifrado y recuperación; añadir eventos y
   consistencia entre historial y métricas.
5. Incorporar solicitudes legítimas y defensas observables con demoras y capacidad.
6. Preparar escenarios declarativos, ejecución por lotes y sensibilidad.
7. Contrastar con datos disponibles y revisar supuestos que dominen el resultado.
8. Extender a credenciales si las preguntas lo requieren; posponer IA adaptativa
   hasta tener una base fija verificada y una forma de evaluar mejoras.
9. Reflejar reglas, intentos y rechazos en la GUI y redactar resultados reproducibles.

Estas etapas desarrollan el [plan previo](PLAN_INVESTIGACION_Y_VALIDACION.md).
La siguiente entrega técnica sería una especificación del modelo y de sus
políticas, seguida de cambios incrementales; esta revisión no implementa esas etapas.
