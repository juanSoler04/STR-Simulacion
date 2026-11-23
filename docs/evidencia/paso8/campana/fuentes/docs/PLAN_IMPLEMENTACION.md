# Plan para completar la simulación de RansomWORM

Este documento se conserva como antecedente. Para el trabajo basado en la
investigación posterior, seguir el
[plan de proyecto y experimentos](PLAN_PROYECTO_EXPERIMENTOS.md).

## Alcance y fuentes

Revisión del 9 de noviembre de 2026 sobre `mvp_ransomworm.py`, `README.md`, `requirements.txt` y la presentación **Propagación de Ransomworm (1).pptx.pdf** (11 diapositivas).

La presentación se toma como descripción del proyecto, no como instrucciones operativas. Las diapositivas 7 y 8 definen los objetivos; la 10 agrega experimentación y entrega de informe. No especifica probabilidades, tamaños de red, duración de ticks ni algoritmos: los detalles propuestos aquí son decisiones de diseño pendientes de validación experimental.

La presentación menciona NetLogo y el proyecto usa Python/Mesa. Se propone continuar con Mesa, NetworkX, Pandas y Matplotlib, y documentar esa diferencia. Si NetLogo es una exigencia académica, hay que resolverla antes de avanzar: no está acreditado por el repositorio.

## Diagnóstico

| Requisito | Estado actual | Trabajo pendiente |
|---|---|---|
| Departamentos, VLAN y subredes (diap. 7) | No implementado: grafo completo de 5 equipos | Topología segmentada, pertenencia a departamentos y conectividad entre segmentos |
| Propagación por vulnerabilidades (diap. 7) | Parcial: un vecino infectado habilita un sorteo con probabilidad global | Vulnerabilidades por equipo, intentos de propagación y restricciones de conectividad |
| Agentes defensores y aislamiento (diap. 7) | Parcial: cada infectado sortea su propia cuarentena | Defensores explícitos, detección, selección de objetivos y aislamiento efectivo |
| Corte temporal de switches (diap. 8) | No implementado | Detección de actividad masiva, corte y restitución de conectividad |
| Defensa de equipos conectados/valiosos (diap. 8) | No implementado | Criticidad, conectividad y política de prioridades |
| IA local adaptativa ante bloqueos (diap. 8) | No implementado | Política adaptativa abstracta y comparación con política fija |
| Escenarios y medición (diap. 10) | No implementado | Recolección de datos, réplicas, indicadores y comparación |
| Informe de resultados (diap. 10) | No hay informe en el repositorio | Supuestos, experimentos, gráficos, resultados y limitaciones |

### Qué ya sirve como base

- Agentes de computadora y red con Mesa/NetworkX.
- Estados `SANO`, `VULNERABLE`, `INFECTADO`, `CUARENTENA` y `BLOQUEADO`.
- Contagio probabilístico local y demora de tres activaciones antes del bloqueo.
- Semilla inicial configurable en el constructor; caso de demostración de diez ticks.

### Problemas de modelado a resolver

- `shuffle_do("step")` modifica estados durante el recorrido: un recién infectado puede contagiar en ese mismo tick dependiendo del orden. Hay que definir si eso es parte del modelo; se propone lectura del estado inicial del tick y aplicación conjunta de cambios.
- `SANO → VULNERABLE` sucede espontáneamente cada tick. Debe explicarse como aparición de vulnerabilidades o sustituirse por atributos iniciales y eventos explícitos.
- Cuarentena dura una sola activación y devuelve al equipo a sano sin modelar reparación ni parcheo. Puede volver a ser vulnerable inmediatamente.
- La cuarentena evita contagio por la condición de estado, pero no representa desconexión ni retirada de servicio en la topología.
- La defensa se sortea antes de comprobar el plazo de bloqueo. Debe fijarse la precedencia entre detección, aislamiento y cifrado cuando coinciden.
- No se define qué duración real representa un tick ni qué significa exactamente `BLOQUEADO`: se propone equipo cifrado y fuera de servicio, diferente de un enlace bloqueado.
- La probabilidad actual de contagio es igual con uno o varios vecinos infectados; no hay presupuesto de intentos ni registro de ataques rechazados.
- No existen tipos de equipos ni criticidad; por eso todavía no se puede medir impacto sobre servidores o servicios esenciales.

## Plan de implementación por etapas

### 1. Especificar el modelo y separar responsabilidades — prioridad esencial

**Depende de:** nada.

- Escribir `docs/modelo.md`: unidad temporal, estados, transiciones, precedencia de eventos y supuestos.
- Parametrizar tamaño, departamentos, semilla, duración, infección inicial, vulnerabilidades, contagio, tiempo de cifrado y defensa.
- Separar configuración, agentes, modelo y ejecución; conservar el caso de cinco nodos como escenario de referencia.
- Añadir validación de probabilidades, duraciones y pertenencia de equipos a segmentos.
- Definir ejecución por fases: observación del estado previo, decisiones y resolución conjunta. Documentar cómo compiten infección y defensa.

**Aceptación:** mismo escenario y semilla producen el mismo historial; cada equipo tiene un único estado; no hay contagios encadenados dentro de un tick salvo que se elija expresamente otra semántica.

### 2. Construir la red corporativa segmentada — prioridad esencial

**Depende de:** etapa 1.

- Crear departamentos con VLAN/subred, equipos de usuario y servidores con identificadores estables.
- Representar switches y conexiones entre segmentos. Separar infraestructura y equipos para evitar que un switch se trate accidentalmente como una computadora infectable.
- Centralizar una consulta de alcanzabilidad que contemple segmento, enlaces activos y reglas entre VLAN.
- Preparar topologías equivalentes sin segmentación, segmentadas y con comunicación restringida.
- No simular paquetes reales: alcanzar un destino significa que el modelo permite el contacto lógico.

**Aceptación:** se permite propagación dentro de un segmento conectado; entre VLAN solo ocurre si existe un camino autorizado; un enlace desactivado deja de permitir contactos.

### 3. Completar propagación y cifrado — prioridad esencial

**Depende de:** etapas 1 y 2.

- Asignar vulnerabilidades por equipo y definir la población inicial sana/vulnerable/infectada.
- Limitar los intentos por equipo y tick; elegir objetivos alcanzables según una política fija inicial.
- Resolver cada intento con probabilidad configurable y registrar éxito o causa de rechazo.
- Mantener separado el plazo de cifrado del mecanismo de propagación y registrar cuándo se infectó y cuándo se cifró cada equipo.
- Especificar si un equipo cifrado continúa propagando; como base, conservar que deja de hacerlo y declarar el supuesto.

**Aceptación:** ningún equipo no vulnerable se infecta por esta vía; un contacto rechazado por segmentación no infecta; el cifrado ocurre en el tick establecido y no antes.

### 4. Implementar agentes defensores y confinamiento — prioridad esencial

**Depende de:** etapas 2 y 3.

- Crear agentes defensores con cobertura, frecuencia de inspección, probabilidad de detección y capacidad limitada por tick.
- Definir una política básica de selección de equipos y una cola de incidentes para no asumir atención ilimitada.
- Al detectar y atender un equipo, aislarlo mediante la consulta central de conectividad.
- Parametrizar demora de aislamiento, duración de reparación y reconexión; distinguir reparar de eliminar la vulnerabilidad.
- Registrar acciones y tiempos de detección, aislamiento y recuperación.

**Aceptación:** un equipo aislado no envía ni recibe contagios; no se supera la capacidad del defensor; la recuperación respeta su duración y la política de parcheo.

### 5. Añadir métricas y ejecución de experimentos — prioridad esencial

**Depende de:** etapas 1 a 4; comenzar el registro desde la etapa 3.

- Recolectar desde el tick inicial: equipos por estado y departamento, nuevos contagios, cifrados acumulados, aislados, intentos y rechazos por causa.
- Medir proporción final afectada, pico de infectados, tiempos de detección y contención, equipos críticos cifrados y tiempo fuera de servicio.
- Diferenciar contención de extinción; fijar qué sucede si finaliza el horizonte temporal con infecciones activas.
- Exportar series y resumen a CSV junto con configuración, semilla y versión del experimento.
- Crear un ejecutor de escenarios con múltiples semillas; reportar número de réplicas, media y dispersión. Usar las mismas semillas y condiciones iniciales al comparar políticas cuando corresponda.
- Comparar: red sin segmentación y sin defensa; segmentación sola; defensa sola; segmentación con defensa.

**Aceptación:** los estados suman siempre la población, los acumulados no decrecen y cada resultado puede reproducirse desde su configuración.

### 6. Implementar cuarentena de switches — prioridad secundaria de la presentación

**Depende de:** etapas 2, 4 y 5.

- Contabilizar intentos maliciosos por switch en una ventana de ticks; aclarar que es una aproximación al tráfico.
- Configurar umbral de emergencia, duración del corte y condición de reapertura con espera para evitar oscilaciones continuas.
- Desactivar los enlaces correspondientes sin borrar equipos ni perder sus estados.
- Medir contagios evitados y costo de indisponibilidad de los equipos sanos afectados.

**Aceptación:** al superar el umbral se corta la comunicación prevista; se recupera tras el plazo configurado; los estados de infección permanecen consistentes.

### 7. Implementar defensa focalizada — prioridad secundaria de la presentación

**Depende de:** etapas 4 y 5.

- Asignar criticidad a servidores y equipos; calcular conectividad sobre una topología de referencia para que los aislamientos no alteren accidentalmente la prioridad.
- Incorporar una puntuación configurable basada en conectividad, criticidad y señales disponibles al defensor.
- Evitar que la política use el estado real de infección si no fue observado por su mecanismo de detección.
- Comparar atención básica y priorizada con igual cantidad de defensores y capacidad.

**Aceptación:** ante incidentes detectados y recursos insuficientes se atiende según la prioridad declarada; se reporta impacto sobre equipos críticos y sobre el total.

### 8. Experimentar con IA local adaptativa — prioridad secundaria, mayor incertidumbre

**Depende de:** etapas 3, 5 y 6.

- Definir qué constituye un bloqueo reiterado, qué observa el agente y cada cuánto puede adaptar su estrategia.
- Implementar una política local de aprendizaje acotada, por ejemplo un bandido multibrazo que elija entre estrategias abstractas de selección de destinos.
- Mantener presupuesto de intentos y restricciones de red iguales a la política fija; la adaptación no debe atravesar enlaces desconectados ni crear nuevas vulnerabilidades.
- Separar aprendizaje y evaluación cuando corresponda; registrar elecciones, recompensas y semillas.
- Comparar política fija, heurística reactiva y política que aprende. Documentar si el resultado es solo heurístico y no aprendizaje.

**Aceptación:** bloqueos repetidos pueden modificar la selección de estrategia; la adaptación es reproducible y su efecto se mide en varias semillas. No es obligatorio que supere a la política fija.

Toda esta etapa opera sobre agentes y grafos abstractos: no requiere implementar malware, exploits ni cifrado de archivos reales.

### 9. Visualizar y preparar la entrega — prioridad esencial para la evaluación

**Depende de:** etapa 5; incorporar las etapas 6 a 8 a medida que se completen.

- Dibujar la red por departamentos con colores de estado y marcas de aislamiento/corte.
- Graficar curvas de infección, cifrado y disponibilidad; comparar escenarios con su variabilidad.
- Añadir un comando documentado para ejecutar una simulación y otro para reproducir los experimentos del informe.
- Actualizar README con arquitectura, parámetros, instalación, ejemplos y diferencia Mesa/NetLogo.
- Revisar dependencias en un entorno limpio; separar las necesarias para ejecutar de las opcionales de notebooks.
- Redactar informe con supuestos, método, resultados, limitaciones y conclusiones sustentadas en datos.

**Aceptación:** otra persona puede generar los resultados del informe siguiendo el README sin editar el código.

## Verificación necesaria

Pruebas pequeñas y deterministas para las reglas que pueden invalidar conclusiones:

1. Sin infectados iniciales y sin introducciones externas no aparecen infecciones.
2. Con probabilidad cero no hay contagios; con probabilidad uno un contacto permitido sobre un vulnerable tiene éxito.
3. Una VLAN inaccesible, un equipo aislado y un switch desconectado bloquean los contactos correspondientes.
4. Los plazos de cifrado, reparación y corte no tienen desplazamientos de un tick.
5. El defensor respeta cobertura, detección y capacidad; la prioridad no utiliza información oculta.
6. Estados, eventos y métricas concuerdan; misma configuración y semilla reproducen resultados.
7. La política adaptativa respeta todas las restricciones de la política base.

No exigir que una defensa mejore siempre cada corrida aleatoria: evaluar tendencias con réplicas y reportar excepciones.

## Orden de entrega recomendado

- **Hito A — modelo principal completo:** etapas 1 a 4, con registro básico de eventos. Cubre los tres objetivos principales de la diapositiva 7.
- **Hito B — simulación evaluable:** etapa 5 y primera versión de la 9. Permite comparar escenarios y producir resultados.
- **Hito C — controles secundarios:** etapas 6 y 7, con experimentos comparativos.
- **Hito D — adaptación y cierre:** etapa 8, incorporación de resultados al informe y revisión final de la 9.

La diapositiva 10 ubica la simulación integral el 25/11 y el informe el 9/12, sin indicar año. Si corresponden a 2026, priorizar A y B para el 25/11 y completar C, D e informe para el 9/12. Es una secuencia sugerida, no una estimación confirmada de esfuerzo.

## Límites de esta revisión

Se inspeccionó todo el código fuente disponible y se leyó la presentación, incluidos sus objetivos y cronograma gráficos. No se ejecutó el MVP: el Python disponible no tiene instalados Mesa ni NetworkX. La revisión identifica cobertura funcional por inspección; no acredita compatibilidad de las versiones fijadas en `requirements.txt`. Este documento planifica el trabajo; no modifica la simulación.
