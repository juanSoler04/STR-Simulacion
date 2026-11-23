# Cierre del paso 10

Se analizaron 1.700 corridas finales E0–E5/E7/E8 y 440 de sensibilidad,
manteniendo fuera de la evaluación las 990 corridas piloto. Las entradas y sus
artefactos se verificaron por identidad y hashes; no se excluyeron brotes ni
cierres con infección o recuperación pendiente. La suite completa pasó 150
pruebas, incluidas nueve de GUI y seis de análisis.

El [informe generado](evidencia/paso10/INFORME.md) incluye diferencias, intervalos,
censura, efectos conjuntos, demora/capacidad, paciente inicial y límites. El
[protocolo](PROTOCOLO_PASO10.md) declara métodos y sensibilidad antes de su
ejecución. Las tablas y figuras se regeneran con:

```powershell
.\.venv\Scripts\python.exe herramientas/analizar_paso10.py
```

Las figuras usan Matplotlib instalado en `resultados/paso10/dependencias`;
el entorno congelado del motor conserva sus dependencias originales. Para
instalar estas dependencias en otra máquina, ver el protocolo.

La sensibilidad cruza probabilidad, vulnerabilidad, latencia y respuesta en
16 celdas, más referencias, presupuesto y estructura física. Se guardan sus
440 corridas completas en `resultados/paso10/sensibilidad/campana/`; el índice
de manifiestos y el plan permanecen allí. Son 20 réplicas exploratorias por
configuración: no se afirma una precisión de ±5 puntos para ellas.

Las 1.000 simulaciones del control SI de dos hosts fueron compatibles con la
probabilidad exacta de compromiso acumulado en los cinco ticks observados.
Se verificaron también los extremos p=0/1. Esto no convierte el caso empresarial
en una epidemia homogénea SI ni valida tasas de una empresa real.

Las conclusiones se acotan al modelo abstracto, su inventario, parámetros y
subconjunto de vulnerabilidad fijo. Variar latencia y presupuesto explora
sensibilidad a supuestos; no permite descartar efectos de congestión o tiempos
de protocolo reales. Una afirmación sobre desempeño de red exige otro estudio.

## Evidencia

- [Distribuciones y percentiles](evidencia/paso10/descriptivos.csv).
- [Proporciones e intervalos Wilson](evidencia/paso10/proporciones.csv).
- [Diferencias por semilla](evidencia/paso10/contrastes.csv).
- [Factorial E5](evidencia/paso10/factorial_e5.csv) y
  [factorial de sensibilidad](evidencia/paso10/factorial_sensibilidad.csv).
- [Tiempos observados y censurados](evidencia/paso10/tiempos_censura.csv).
- [Control analítico](evidencia/paso10/control_si.csv).
- [Proveniencia y versiones](evidencia/paso10/proveniencia.json).
- [150 pruebas aprobadas](evidencia/paso10/pruebas-completas.txt).

Para reanudar la sensibilidad existente tras cambiar fuentes/documentos, usar
su copia congelada; una nueva campaña requiere otra salida:

```powershell
.\.venv\Scripts\python.exe resultados/paso10/sensibilidad/campana/fuentes/herramientas/sensibilidad_paso10.py --salida resultados/paso10/sensibilidad --trabajadores 3
```

Los pasos 9–10 quedan verificados en Python/Mesa para E0–E5/E7/E8. D1 completo
sigue sujeto a E9 y a la resolución tecnológica T1; no se cierra la aceptación
académica por completar el análisis. El próximo paso es el 11: IA local adaptativa.
