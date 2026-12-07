# Comparar cobertura de actualizacion automatica

En la GUI, abrir la pestana **Actualizacion automatica**. Definir porcentajes separados por punto y coma (por defecto `0;25;50;75;100`) y replicas por combinacion. El boton Ejecutar comparacion prueba cada porcentaje en 1, 2 y 4 redes, con 100 PCs. El horizonte y la primera semilla se toman de la barra izquierda.

La variable experimental es la proporcion de PCs con actualizacion automatica, no la cantidad de PCs inicialmente seguras. Se elige una cantidad exacta (redondeo al entero mas cercano, mitades hacia arriba). Para una misma semilla se usa el mismo orden de PCs en todas las topologias y las coberturas son anidadas. Entre replicas cambia el orden para no depender de una sola ubicacion de las PCs automaticas.

Mantener constantes los controles de la izquierda:

- Proporcion inicialmente desactualizada, que determina versiones iniciales v1/v2.
- Probabilidad de actualizar por tick para cada PC habilitada.
- Probabilidad de vulnerarse la ultima version por tick.
- Infeccion, consultas e intentos, preferencia local, latencia y cifrado.

Al cambiar de topologia con Cargar experimento se conservan los controles de actualizacion. El porcentaje de la barra izquierda controla una simulacion individual; la lista de la pestana controla la campana.

Empezar con 1 o 2 replicas y un horizonte corto para probar el flujo. Usar 10 a 30 replicas y un horizonte suficiente para explorar conclusiones. El control de 0% permite calcular diferencias pareadas de compromiso por semilla dentro de cada topologia. Los rangos del grafico son desvios entre replicas, no intervalos de confianza.

La tabla muestra compromiso acumulado, cifrado, PCs con version segura al cierre y cantidad de replicas que alcanzan 50% comprometido. Tener automatizacion habilitada no garantiza estar seguro: hay demora probabilistica y las versiones nuevas pueden volverse vulnerables. Actualizar no cura una infeccion existente.

La carpeta `resultados/automaticas` contiene configuracion, resultados por corrida, resumen, series, grafico y una lectura de los resultados. El experimento ejecuta todo el horizonte: no considera que el estado del SO sea permanente tras cifrarse los infectados. Las subredes tienen router permisivo; no son aislamiento de seguridad.

CLI: crear un JSON con `niveles`, `replicas`, `horizonte`, `semilla` y `parametros`; ejecutar `.venv/Scripts/python.exe comparacion_automatica.py --config archivo.json --salida resultados/nueva-campana`.
