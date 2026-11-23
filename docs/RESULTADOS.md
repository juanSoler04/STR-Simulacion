# Resultados disponibles

La campaña del [paso 9](CAMPANA_PASO9.md) conserva 990 corridas piloto y 1700
finales verificadas. El [paso 10](ANALISIS_PASO10.md) analiza las 1700 finales
más 440 corridas exploratorias de sensibilidad, con semillas separadas.

En el contraste principal E4-d3-c1 frente a E0-ad (385 pares, 400 ticks), la
respuesta cambió la fracción comprometida en −20,96 puntos porcentuales y la
fracción de trabajo en +48,52 puntos. Los intervalos, los efectos conjuntos y la
sensibilidad se generan desde los archivos en el
[informe estadístico](evidencia/paso10/INFORME.md).

El beneficio depende de parámetros, latencia, presión de contactos, inventario y
ubicación de vulnerabilidades. No se afirma eficacia real ni ausencia de efectos
de congestión. Se conservan brotes y cierres pendientes, con tiempos censurados.

La [GUI](GUI.md) carga los tratamientos y compara sus resúmenes. La exportación
de una corrida completa comparte el formato científico con la CLI. El paso 11/E9
se omite por decisión del usuario; no se presenta aprendizaje local implementado.

Para regenerar tablas y figuras desde las campañas guardadas:

```powershell
.\.venv\Scripts\python.exe herramientas/analizar_paso10.py
```

Las campañas existentes tienen fuentes congeladas. No se reanudan con fuentes
modificadas: usar las copias indicadas en los protocolos o una salida nueva.
La GUI funcional no implica resolver el requisito académico NetLogo/Mesa T1.
