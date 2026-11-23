# Paso 10: análisis de campañas sintéticas

Se analizaron 1.700 corridas finales del paso 9 y 440 de sensibilidad adicional.
Los 990 pilotos se excluyeron de la estimación final. Métodos y decisiones en
[PROTOCOLO_PASO10.md](../../PROTOCOLO_PASO10.md). La unidad es la corrida;
las réplicas emparejan mundo inicial declarado y sorteos de eventos comunes.
Los intervalos individuales no controlan la multiplicidad de comparaciones.
Brote extenso significa al menos siete de los 28 hosts comprometidos acumulados,
incluido el paciente inicial; no se determina contando alertas.

## Comparación principal previamente declarada

E4-d3-c1 menos E0-ad, 385 pares. Una diferencia negativa en compromiso o daño
favorece respuesta; una positiva en trabajo favorece respuesta. La probabilidad
de brote usa una cota conservadora de Hoeffding; las otras diferencias usan
Student pareada. Los intervalos son condicionales al modelo y sus parámetros.

| Métrica | Diferencia media | IC individual 95 % |
|---|---:|---:|
| fraccion_comprometida | -0.2096 | [-0.2436, -0.1757] |
| fraccion_trabajo | 0.4852 | [0.4665, 0.5039] |
| brote_extenso | -0.2104 | [-0.3488, -0.0720] |
| dano_ponderado_acumulado | -606.6753 | [-650.2510, -563.0996] |

En esta configuración sintética, activar la respuesta cambió la fracción comprometida en -20.96 puntos porcentuales y la fracción de trabajo en 48.52 puntos. Estos efectos corresponden a 400 ticks, paciente ad01 y los parámetros registrados; no estiman eficacia en una empresa real.

## Demora, capacidad y paciente inicial

Medias descriptivas; la dispersión y los tamaños están en `descriptivos.csv`.

| Caso | n | Fracción comprometida | Fracción de trabajo |
|---|---:|---:|---:|
| E0-ad | 385 | 0.9286 | 0.0886 |
| E4-d3-c1 | 385 | 0.7189 | 0.5738 |
| E0-op01 | 30 | 0.9286 | 0.0901 |
| E0-archivos01 | 30 | 0.9000 | 0.0859 |
| E0-admin01 | 30 | 0.9643 | 0.0505 |
| E4-d1-c1 | 30 | 0.1762 | 0.7423 |
| E4-d1-c3 | 30 | 0.1702 | 0.7449 |
| E4-d3-c3 | 30 | 0.5881 | 0.6151 |
| E4-d5-c1 | 30 | 0.9012 | 0.3975 |
| E4-d5-c3 | 30 | 0.9012 | 0.4334 |

## Incertidumbre y censura

Las distribuciones completas se exportan con media, mediana y percentiles.
Wilson conserva incertidumbre en proporciones observadas de cero o uno.
Las métricas constantes en una muestra no demuestran una constante universal.
Los tiempos faltantes se censuran a 400 ticks; la mediana KM queda vacía si
no puede estimarse. No se iguala primer tick sin infección con recuperación.

## Sensibilidad y efectos conjuntos

El factorial E5 aporta efectos marginales e interacciones de parcheo, E2 y
respuesta con 30 semillas comunes; las celdas reutilizadas no son muestras nuevas.
La sensibilidad adicional cruza propagación, vulnerabilidad, latencia y respuesta;
el paciente ad01 se conserva. E0 compara pacientes iniciales y E4 demoras/capacidades.
El cambio de estructura agrupa 12 estaciones en un switch por departamento y
puede modificar el costo de S1: el contraste no es una intervención de política.

| Contexto | Cambio de compromiso con respuesta | IC 95 % aproximado |
|---|---:|---:|
| F-p0.3-v0.5-l1-r0 | -0.2196 | [-0.2763, -0.1630] |
| F-p0.3-v0.5-l3-r0 | -0.2125 | [-0.2644, -0.1606] |
| F-p0.3-v1.0-l1-r0 | -0.6696 | [-0.7863, -0.5530] |
| F-p0.3-v1.0-l3-r0 | -0.6946 | [-0.7866, -0.6027] |
| F-p0.9-v0.5-l1-r0 | -0.2250 | [-0.2857, -0.1643] |
| F-p0.9-v0.5-l3-r0 | -0.2571 | [-0.3104, -0.2038] |
| F-p0.9-v1.0-l1-r0 | 0.0000 | [0.0000, 0.0000] |
| F-p0.9-v1.0-l3-r0 | -0.0571 | [-0.1423, 0.0280] |

Los signos observados del efecto de respuesta en estos ocho contextos son [-1, 0]. Esto describe esta rejilla; no garantiza estabilidad fuera de ella.

| Cambio de presupuesto o estructura (B−A) | Métrica | Diferencia | IC 95 % aproximado |
|---|---|---:|---:|
| central-E0-ad → intentos3-E0-ad | fraccion_comprometida | 0.0000 | [0.0000, 0.0000] |
| central-E0-ad → intentos3-E0-ad | fraccion_trabajo | -0.0026 | [-0.0041, -0.0010] |
| central-E0-ad → intentos3-E0-ad | sanos_afectados_ticks | 0.0000 | [0.0000, 0.0000] |
| central-E4-d3-c1 → intentos3-E4-d3-c1 | fraccion_comprometida | 0.2696 | [0.0913, 0.4480] |
| central-E4-d3-c1 → intentos3-E4-d3-c1 | fraccion_trabajo | -0.3045 | [-0.3938, -0.2151] |
| central-E4-d3-c1 → intentos3-E4-d3-c1 | sanos_afectados_ticks | 1714.4000 | [1561.7376, 1867.0624] |
| S1-cadena → S1-agregada | fraccion_comprometida | -0.0429 | [-0.1301, 0.0444] |
| S1-cadena → S1-agregada | fraccion_trabajo | 0.0110 | [-0.0176, 0.0396] |
| S1-cadena → S1-agregada | sanos_afectados_ticks | 31.4000 | [-31.1850, 93.9850] |

## Corte de switches y prioridades

Cada fila expresa B−A en 30 pares. El corte S1 añade señal agrupada y una intervención de grupo; no es un efecto puro del interruptor. E8 compara prioridades bajo la misma política por roles.

| A → B | Métrica | Diferencia | IC 95 % aproximado |
|---|---|---:|---:|
| E4-d3-c1 → E7-PC-S1 | fraccion_comprometida | -0.2833 | [-0.4233, -0.1434] |
| E4-d3-c1 → E7-PC-S1 | fraccion_trabajo | 0.0519 | [0.0024, 0.1013] |
| E4-d3-c1 → E7-PC-S1 | activos_criticos_danados | -0.4000 | [-0.7038, -0.0962] |
| E4-d3-c1 → E7-PC-S1 | sanos_afectados_ticks | -86.1000 | [-209.0709, 36.8709] |
| E8-fifo → E8-criticidad | fraccion_comprometida | 0.0095 | [-0.0026, 0.0216] |
| E8-fifo → E8-criticidad | fraccion_trabajo | -0.0061 | [-0.0107, -0.0014] |
| E8-fifo → E8-criticidad | activos_criticos_danados | 0.0000 | [0.0000, 0.0000] |
| E8-fifo → E8-criticidad | sanos_afectados_ticks | 12.7667 | [4.0852, 21.4481] |
| E8-fifo → E8-conectividad | fraccion_comprometida | 0.0095 | [-0.0026, 0.0216] |
| E8-fifo → E8-conectividad | fraccion_trabajo | -0.0061 | [-0.0108, -0.0014] |
| E8-fifo → E8-conectividad | activos_criticos_danados | 0.0000 | [0.0000, 0.0000] |
| E8-fifo → E8-conectividad | sanos_afectados_ticks | 12.7667 | [4.0852, 21.4481] |
| E8-fifo → E8-combinada | fraccion_comprometida | 0.0095 | [-0.0026, 0.0216] |
| E8-fifo → E8-combinada | fraccion_trabajo | -0.0061 | [-0.0108, -0.0014] |
| E8-fifo → E8-combinada | activos_criticos_danados | 0.0000 | [0.0000, 0.0000] |
| E8-fifo → E8-combinada | sanos_afectados_ticks | 12.7667 | [4.0852, 21.4481] |

El umbral de vulnerabilidad 0,5 usa una única realización fija por host, anidada
en el caso de vulnerabilidad total; no es un muestreo de todas sus ubicaciones.
Las muestras de sensibilidad tienen 20 réplicas por celda y son exploratorias.

## Control analítico y detalle de red

En dos hosts con conocimiento explícito, sin defensa ni daño y con un intento
por tick, el compromiso acumulado coincide con la referencia SI geométrica
`1-(1-p)^t`: los cinco tiempos quedaron dentro de la tolerancia conjunta del
99 % prefijada para 1.000 simulaciones. Se valida ese caso compatible, sin
afirmar que la empresa completa siga una ecuación SI homogénea.

La variación de latencia y presupuesto evalúa supuestos temporales y de presión
de contacto. No introduce colas ni congestión: no permite descartar que esas
omisiones cambien resultados reales. Las conclusiones se limitan al contacto
lógico y capacidad defensiva modelados. Una afirmación sobre desempeño de red
requiere otro estudio con tiempos de protocolo y capacidad explícitos.

No existen observaciones reales comparables en este proyecto: no se calibraron
tasas ni se afirma eficacia empresarial. Las alertas son observaciones del
detector, y los compromisos provienen de los eventos/estados reales del modelo.
La evidencia evalúa E7/S1 y E8/S2 bajo estos supuestos; E9 sigue en el paso 11.

## Archivos regenerables

- `descriptivos.csv`: métricas escalares, percentiles y faltantes.
- `proporciones.csv`: intervalos Wilson y prevalencia de cierres pendientes.
- `contrastes.csv`: diferencias por semilla, tamaños y métodos.
- `factorial_e5.csv`: efectos e interacciones, sin duplicar controles.
- `factorial_sensibilidad.csv`: efectos e interacciones de los cuatro factores adicionales.
- `diseno_sensibilidad.csv`: niveles y número efectivo de hosts vulnerables declarados.
- `tiempos_censura.csv` y `kaplan_meier.csv`: eventos y censuras.
- `control_si.csv`: referencia analítica y contraste Monte Carlo.
- `auditoria_pares.json`: condiciones declaradas comparables.
- `distribuciones.png` y `sensibilidad.png`: figuras generadas desde los datos.
- `parcheo.png`: medias descriptivas por cobertura y orden de parcheo, sin banda inferencial.
- `proveniencia.json`: entradas y huellas del analizador.
