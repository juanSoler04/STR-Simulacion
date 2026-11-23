# Plan de investigación y validación de la simulación de ransomware con propagación autónoma

Fecha: 22 de noviembre de 2026.

Plan de ejecución posterior a la investigación:
[PLAN_PROYECTO_EXPERIMENTOS.md](PLAN_PROYECTO_EXPERIMENTOS.md), con tareas,
dependencias, criterios de aceptación y campañas reproducibles.

## Objetivo y alcance

Construir una simulación reproducible de una red empresarial Windows para
comparar cómo distintas medidas preventivas y de respuesta cambian el alcance,
la velocidad y el impacto de una infección. La fidelidad se evaluará respecto
de mecanismos y datos documentados, no por la complejidad del dibujo de la red.

Este documento se crea antes de iniciar la investigación solicitada. La entrega
inicial comprende este plan y una revisión de fuentes. Las etapas de cambios
funcionales describen trabajo posterior: no deben confundirse con funciones
ya implementadas o validadas.

Se usarán agentes, grafos y eventos abstractos. No se ejecutarán muestras de
malware ni se implementarán exploits, robo de credenciales, conexiones ofensivas
a redes reales o cifrado real de archivos. La simulación no acreditará por sí
sola que una infraestructura real sea segura.

## 1. Definir las preguntas y los criterios de éxito

1. Identificar qué se quiere comparar: parcheo, firewall de host, aislamiento
   entre estaciones, segmentación, privilegios, detección y aislamiento reactivo.
2. Elegir familias de comportamiento por separado: propagación por servicio
   vulnerable y, como extensión, propagación con credenciales comprometidas.
3. Definir población, departamentos, servicios críticos, horizonte y unidad de
   tiempo. No equiparar un tick a segundos sin justificar la calibración.
4. Definir resultados: equipos infectados acumulados, pico de infectados,
   equipos y datos afectados, tiempo de contención y pérdida de servicio.
5. Registrar las preguntas que el modelo no puede responder y el nivel de
   evidencia requerido para cada conclusión.

Entregable: especificación de alcance con escenarios y métricas observables.

## 2. Auditar el código y registrar la línea de base

1. Revisar `modelo_agentes.py`, `topologia.py`, `mvp_ransomworm.py`, la GUI y las
   pruebas existentes, preservando los cambios locales del usuario.
2. Documentar las reglas actuales, incluyendo cambios de estado durante el
   recorrido aleatorio, vulnerabilidad espontánea y cuarentena de un tick.
3. Revisar conectividad física frente a permisos lógicos, semántica de IP y
   máscara, límites de puertos y asignación automática de direcciones.
4. Ejecutar pruebas disponibles; separar fallas del entorno gráfico de fallas
   del modelo y conservar un escenario de referencia reproducible.

Entregable: lista priorizada de diferencias entre la implementación y el modelo
que se decida investigar. La presencia de routers no implica enrutamiento real.

## 3. Investigar trabajos y herramientas comparables

1. Buscar artículos originales, publicaciones de sus autores, repositorios
   oficiales y documentación de organismos o fabricantes.
2. Cubrir modelos epidemiológicos, simulación basada en agentes, simulación de
   eventos o redes, y entornos de emulación de ataques y defensas.
3. Para cada fuente, extraer: objetivo, unidad simulada, topología, mecanismos
   de propagación, defensas, datos, validación, código y limitaciones.
4. Distinguir propuestas teóricas, resultados sintéticos y estudios contrastados
   con observaciones de incidentes. Registrar fecha de consulta y versión si
   corresponde.
5. Contrastar los comportamientos con análisis técnicos de incidentes en Windows.
6. Mantener una matriz que vincule cada decisión propuesta con su evidencia o
   que la marque expresamente como supuesto experimental.

Entregable: `docs/INVESTIGACION_SIMULACIONES.md`, con enlaces verificables y
recomendaciones justificadas para este repositorio.

## 4. Especificar el modelo conceptual

1. Separar estado de infección, vulnerabilidades, configuración del servicio,
   aislamiento, disponibilidad, cifrado y recuperación.
2. Representar estaciones, servidores, infraestructura e identidades como
   conceptos diferentes. Los switches no se infectarán como PCs por defecto.
3. Definir descubrimiento limitado de destinos, intentos por intervalo,
   condiciones de éxito y tiempos de propagación, detección y reparación.
4. Separar ejecución de malware de daño a datos compartidos: cifrar un recurso
   remoto no demuestra que el servidor haya quedado infectado.
5. Definir si un equipo cifrado continúa propagando y cómo cambia al reiniciar,
   apagarse, ser aislado o ser reparado.
6. Especificar observaciones del defensor: no debe conocer el estado real de
   infección si no existe un mecanismo que lo detecte.

Entregable: estados, atributos, diagrama de transiciones y precedencia de eventos.

## 5. Diseñar las capas de conectividad y control

1. Conservar la topología física con dispositivos, puertos y enlaces activos.
2. Añadir subredes, VLAN cuando corresponda, interfaces y reglas de enrutamiento.
3. Centralizar una consulta de contacto dirigida por origen, destino y servicio.
   Evaluar firewall de host, controles entre segmentos y aislamiento de puertos.
4. Recordar que el tráfico de una misma subred puede no pasar por el router;
   las reglas exclusivas del router no bastan para aislar PCs del mismo segmento.
5. Permitir servicios empresariales necesarios; modelar administración y acceso
   a servidores con permisos explícitos y excepciones documentadas.
6. Revisar la asignación de IP como simplificación del simulador: no confundirla
   con DHCP, cambios de concesión ni observación real del tráfico.

Entregable: políticas de conectividad independientes de la existencia de caminos.

## 6. Diseñar la arquitectura y planificar la implementación

1. Separar configuración, dispositivos, topología, políticas, propagación,
   defensas, métricas y presentación, según la complejidad que se justifique.
2. Elegir actualización sincrónica por fases o eventos con tiempos explícitos.
   Evitar contagios encadenados accidentales por el orden de agentes.
3. Especificar interfaces estables y escenarios declarativos, con validación de
   rangos, direcciones, reglas y capacidad antes de iniciar una corrida.
4. Registrar configuración, semilla, versión y eventos para reproducir resultados.
5. Implementar por incrementos pequeños, verificando un escenario mínimo antes
   de agregar credenciales, detección avanzada o políticas adaptativas.

Entregable: diseño técnico y secuencia de cambios con criterios de aceptación.

## 7. Verificar la implementación y validar el modelo

1. Verificación: sin origen infectado no hay contagio; sin servicio, permiso o
   vulnerabilidad requerida no hay infección por ese mecanismo.
2. Verificación: aislamiento, puertos ocupados, cortes y reglas dirigidas se
   respetan; los tiempos no tienen errores de un tick; una PC no reenvía tráfico.
3. Verificación: estados, eventos, conteos acumulados y exportaciones concuerdan.
4. Validación conceptual: cotejar supuestos y transiciones con fuentes técnicas.
5. Validación empírica: si hay datos comparables, calibrar con una parte y evaluar
   con otra; si no los hay, declarar que los resultados son exploratorios.
6. Analizar sensibilidad e incertidumbre. No presentar probabilidades inventadas
   como medidas del mundo real ni una curva visualmente plausible como validación.

Entregable: pruebas deterministas, registro de evidencia y límites de validez.

## 8. Diseñar y ejecutar experimentos comparativos

1. Mantener una línea de base y cambiar una defensa a la vez; después estudiar
   combinaciones e interacciones entre medidas.
2. Usar escenarios equivalentes y condiciones iniciales comparables. Emparejar
   semillas cuando el diseño lo permita, sin asumir que eso empareja automáticamente
   todos los eventos aleatorios después de cambiar una política.
3. Seleccionar cantidad de réplicas según variabilidad y precisión requerida.
4. Reportar distribuciones, dispersión e intervalos adecuados, además de medias.
5. Comparar cobertura y demora de parcheo, restricciones de tráfico, capacidades
   y demoras de detección, aislamiento y recuperación.
6. Medir costo operativo: usuarios sanos aislados, servicios interrumpidos y
   acciones defensivas, además de infecciones evitadas.
7. Distinguir contención de extinción y registrar corridas que terminan con
   infección activa. Examinar sensibilidad a topología y paciente cero.

Entregable: configuraciones, datos y análisis reproducibles; no garantizar que
una defensa mejore todas las corridas individuales.

## 9. Integrar visualización y documentar resultados

1. Mostrar topología real, estados y servicios; diferenciar cable activo,
   comunicación autorizada y contacto malicioso intentado.
2. Permitir inspeccionar puertos, IP, máscara, gateway, reglas y eventos de rechazo.
3. Mostrar comparaciones de escenarios y métricas con su incertidumbre.
4. Documentar instalación, ejecución, reproducción, supuestos y limitaciones.
5. Revisar que cada afirmación del informe esté respaldada por resultados o una
   fuente, y distinguir hallazgos del simulador de recomendaciones operativas.

Entregable: GUI coherente con el modelo e informe con trazabilidad de evidencia.

## Orden de trabajo y condición de avance

Primero: plan → revisión de literatura y herramientas → propuesta de modelo.
Luego: especificación → implementación incremental → verificación → validación
→ experimentación → informe. Las decisiones sin evidencia quedarán visibles
como supuestos y serán objeto del análisis de sensibilidad.

## Estado de esta entrega

- Plan previo: creado.
- Revisión de fuentes: realizada después de crear este archivo; ver
  [INVESTIGACION_SIMULACIONES.md](INVESTIGACION_SIMULACIONES.md), con alcance de
  lectura, fuentes y diferencias respecto de la implementación actual.
- Cambios al comportamiento del simulador: fuera de esta entrega de investigación.
