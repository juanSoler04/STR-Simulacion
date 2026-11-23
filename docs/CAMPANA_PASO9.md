# Cierre del paso 9: campañas E0–E5, E7 y E8

Se completaron y verificaron 2.690 corridas sintéticas: 990 del piloto y 1.700
de evaluación final, sin errores en los intentos aceptados. Son 33 configuraciones
únicas y 44 filas de trazabilidad; las referencias de E5/E7 reutilizan tratamientos,
sin contar sus resultados como réplicas independientes adicionales.

El [protocolo previo](PROTOCOLO_PASO9.md), el
[catálogo](../campanas/paso9_catalogo.json) y la
[decisión previa a la evaluación](evidencia/paso9/decision_final.json) fijan el diseño.
El piloto empleó las semillas 1000–1029, 30 por configuración, con 200 ticks.
Hubo variabilidad entre réplicas en 20 configuraciones y un máximo de 40 % de
corridas con propagación tardía o latencia pendiente. La regla preestablecida
amplió a 400 ticks **todas** las configuraciones finales. No se escogieron
parámetros según el beneficio observado en la evaluación final.

La evaluación usa semillas disjuntas: 10000–10384 para E0-ad y E4-d3-c1 (385
réplicas cada una), y 10000–10029 para las otras 31 configuraciones (30 cada una).
Estas últimas son exploratorias. Las 385 réplicas proceden de una cota normal
conservadora para una proporción; no garantizan ±5 puntos para diferencias.

## Descripción de la comparación principal

Estos promedios describen los datos; los intervalos, las diferencias emparejadas,
la sensibilidad y las conclusiones se reservan al paso 10.

| Caso | Réplicas | Fracción comprometida media | Fracción de trabajo media |
|---|---:|---:|---:|
| E0-ad | 385 | 0.9286 | 0.0886 |
| E4-d3-c1 | 385 | 0.7189 | 0.5738 |

## Verificación y límites del cierre

Se verificaron hashes de todos los artefactos exigidos por corrida, identidad de
campaña, número de réplicas, ausencia de duplicados, semillas disjuntas y demanda
constante de 28 solicitudes por tick. Se comprobaron los controles sin infección
(cero compromisos y trabajo completo) y probabilidad cero (solo paciente inicial).
El control de probabilidad uno se conserva en el lote; las reglas deterministas
del contacto se verifican también en las pruebas del motor.

En la evaluación final hay 18 corridas con nuevos
compromisos en los últimos 20 ticks o latencia pendiente, y
715 con recuperación/respuesta pendiente.
No se excluyen: el horizonte no acredita extinción ni recuperación completa.
La infección persistente se registra por separado del truncamiento de propagación.
Los tiempos no observados deben tratarse como censurados en el paso 10.

La interrupción anterior dejó un candado sin proceso activo y resultados parciales.
Se conservó el candado como `candado-interrumpido-20261123.txt`; el ejecutor verificó
y reutilizó las corridas completas, conservando los intentos interrumpidos.
La reanudación mantuvo el manifiesto y las fuentes originales. Las 144 pruebas
pasaron, incluidas las nueve de GUI, con acceso a Tcl/Tk instalado.
El [registro de reanudación](evidencia/paso9/reanudacion.json) detalla las 572
corridas principales reutilizadas, las 198 nuevas y los intentos interrumpidos.

## Artefactos y reproducción

- [Validación de campaña](evidencia/paso9/validacion_campana.json).
- [Resumen por configuración y fase](evidencia/paso9/resumen.csv).
- [Métricas de las 2.690 corridas](evidencia/paso9/corridas.csv).
- [Índice de rutas, identidades y hashes](evidencia/paso9/indice_datos.json).
- [Registro de pruebas de la reanudación](evidencia/paso9/pruebas-reanudacion.txt).

Los datos completos, eventos y copias congeladas permanecen en `resultados/paso9/`.
Los CSV e índices pequeños se conservan en `docs/evidencia/paso9/`. El índice
no sustituye los archivos voluminosos: deben conservarse para reproducirlos.

Desde la raíz, para volver a verificar los archivos y exportar a una carpeta nueva:

```powershell
.\.venv\Scripts\python.exe herramientas/exportar_paso9.py --raiz resultados/paso9 --salida resultados/paso9/verificacion_nueva
```

Para reanudar/revisar la campaña existente después de actualizar la documentación,
usar las fuentes congeladas, porque el contrato incluye hashes de los documentos:

```powershell
.\.venv\Scripts\python.exe resultados/paso9/final/principal/fuentes/herramientas/campana_paso9.py --fase final --revision-piloto resultados/paso9/piloto/revision.json --salida resultados/paso9/final --trabajadores 3
```

Para una campaña nueva con el código actual usar los comandos del protocolo y
otra carpeta de salida. No sobrescribir campañas ni cambiar sus semillas.

El paso 9 queda cerrado. H3/D1 requieren todavía el análisis y la validación del
paso 10. E9, IA local adaptativa, corresponde al paso 11; E6 al paso 13.
