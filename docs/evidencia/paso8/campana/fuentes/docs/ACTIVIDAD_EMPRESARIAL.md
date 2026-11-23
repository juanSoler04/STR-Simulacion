# Actividad empresarial y daño — paso 6

Motor v6, esquema v4. Los escenarios v1–v3 se migran a actividad vacía,
horizonte cero y ningún recurso; sus archivos y evidencias se conservan.
Para usar el ejemplo empresarial:

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_actividad.json --ticks 12
.\.venv\Scripts\python.exe gui_ransomworm.py
```

En la interfaz, cargar `empresa_actividad.json`. El contador muestra trabajo
completado/generado y el CSV incluye configuración, recursos y métricas por tick.

## Trabajo y permisos

Cada tarea declara un rol, período y dependencias ordenadas. Se genera una
solicitud por equipo de ese rol en t=1 y cada período posterior hasta el horizonte,
incluyendo orígenes infectados, aislados o indisponibles. La primera dependencia
fallida determina el motivo; cada solicitud termina una sola vez, sin reintentos.
Todas las dependencias deben cumplirse para completar el trabajo.

El ejemplo declara estaciones que requieren dominio y lectura de documentos;
servidores de archivos que requieren dominio; dominio que requiere administración;
y administración que accede al servidor por su servicio administrativo. Son
dependencias sintéticas configurables, no un protocolo real de autenticación.
No se infieren credenciales ni dependencias por el nombre del equipo.

Cada dependencia usa la consulta común de red, servicio, política y firewall.
Leer requiere figurar en `lectores`; escribir requiere figurar en `escritores`.
Los permisos son listas explícitas de equipos, independientes del rol. Un recurso
dañado impide completar lecturas y escrituras aunque el servicio sea accesible.
Los servicios sin recursos no necesitan permisos de archivos.

## Datos y fases

Cada recurso tiene identidad única, propietario, unidades enteras positivas y
criticidad de 1 a 5. Son unidades abstractas sin calibración; nunca se cifran
archivos reales. Un equipo infectado alcanza el umbral de daño en c+T, también
durante latencia. Daña sus recursos locales incluso aislado. Para dañar recursos
remotos necesita escritura y contacto SMB autorizado en contexto de ataque.
Esto no cambia la infección ni el atributo `cifrado` del servidor propietario.

Solicitudes y daño usan la foto posterior a las acciones programadas y anterior
a los nuevos compromisos. El daño se aplica al cierre: una solicitud exitosa en
el tick del primer daño conserva su éxito; las siguientes fallan. Varios atacantes
solo contabilizan una vez cada recurso. La atribución usa el primer origen en
orden de identificador. Recursos de equipos inicialmente cifrados empiezan dañados.

`limpiar` elimina la infección sin restaurar datos ni parchear. `restaurar` recupera
todos los recursos del propietario y su disponibilidad, sin limpiar ni reconectar.
Si persiste la infección puede volver a dañarlos. Se conserva el daño acumulado.
La reconexión permite recuperar trabajo cuando las demás dependencias funcionan.
La simulación sigue hasta el horizonte laboral aunque se extinga la infección;
si después quedan acciones o progresión del ataque, pueden continuar.

## Métricas y evidencia

La historia incluye comprometidos únicos desde t=0 divididos por N; solicitudes
completadas/generadas (sin solicitudes: `null`); unidades dañadas actuales y únicas
acumuladas; y daño acumulado ponderado por criticidad. Los contadores de sanos
aislados e indisponibles son equipo-ticks de atributos explícitos, no una estimación
de toda indisponibilidad de la red. Las fallas por cortes físicos y restricciones
se registran por solicitud con el motivo de la consulta común. Estas métricas
permiten observar costo defensivo y recuperación sin confundirlos con infección.

La captura `evidencia/paso6/actividad.json` compara 12 ticks con semilla 42,
probabilidades de nueva infección y defensa cero y T=3. Hay 336 solicitudes en
ambas políticas: red abierta completa 120; red físicamente cortada completa cero.
El paciente inicial daña 10 unidades locales en ambos casos; solo la red abierta
permite además dañar las 100 compartidas. No son resultados de calibración.

`herramientas/verificar_actividad.py` captura configuración, historia, eventos y
hashes sin sobrescribir una evidencia existente. Los tests cubren daño remoto
sin infección del servidor, permisos, aislamiento, corte físico, recuperación,
restauración, deduplicación, validación y reproducibilidad. El defensor observable
y su capacidad de respuesta corresponden al paso 7; sigue vigente el detector
provisional del motor anterior.
