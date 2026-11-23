# Ejecutor reproducible — paso 8

Motor v8; contrato de salida y métricas v1. Conserva escenarios v1–v5 y el protocolo
aleatorio v2. No importa Tkinter. Este incremento prepara corridas y lotes;
el piloto y las comparaciones estadísticas corresponden al paso 9.

## Ejecutar y retomar

Desde la raíz del proyecto:

```powershell
.\.venv\Scripts\python.exe herramientas/ejecutar_experimentos.py --escenario escenarios/empresa_defensa.json --seed 42 --ticks 12 --salida resultados/individual
.\.venv\Scripts\python.exe herramientas/ejecutar_experimentos.py --campana campanas/demostracion.json --salida resultados/demostracion
```

Repetir el mismo comando retoma la carpeta: verifica y reutiliza corridas completas,
reintenta errores y corridas interrumpidas en nuevos intentos y agrega un reporte.
No sobrescribe resultados previos. Una corrida alterada queda como error de
integridad y se conserva para revisión. Si cambian entradas, fuentes o entorno,
se exige otra carpeta, evitando mezclar versiones. No se agregan nuevas semillas
a una campaña existente: crear otra campaña y conservar ambas.

El proceso usa `.lock` para impedir escritores concurrentes. Si el proceso muere
sin ejecutar su cierre, el candado queda: verificar que no siga ejecutándose y
retirar únicamente ese archivo para retomar. No se decide por tiempo transcurrido
que otro proceso haya terminado. Las capturas de fuentes interrumpidas se conservan
y una nueva captura usa otro nombre. La publicación de JSON es atómica y exclusiva
mediante enlace físico en el mismo volumen; usar un sistema de archivos que lo
admita, como NTFS en este entorno. Un intento incompleto nunca tiene marcador
válido de corrida completa.

La CLI sale con código 0 si todas las corridas están completas, 1 si alguna quedó
con error y 2 si no pudo abrir o validar la campaña global. Cada error de corrida
incluye tipo, mensaje y traceback. No genera resumen de infección cero ni entra
en el denominador de éxitos de una campaña. La reanudación repite desde t=0
un intento fallido; no implementa un checkpoint del estado interno de Mesa.

## Especificación de campaña

`campanas/demostracion.json` tiene dos variantes y semillas 42/43. El formato es:

```json
{
  "version": 1,
  "id": "ejemplo",
  "horizonte": 12,
  "semillas": [42, 43],
  "casos": [
    {
      "id": "sin-defensa",
      "escenario": "../escenarios/empresa_defensa.json",
      "paciente_cero": "declarado",
      "parametros": {"prob_infeccion": 0.6, "defensa": {"activo": false}}
    }
  ]
}
```

Las rutas son relativas al archivo de campaña, no al directorio de trabajo.
También se admite un escenario como objeto JSON. Se ejecuta el producto de casos
y semillas durante exactamente `horizonte` ticks, con observación inicial t=0.
Nunca se acorta por extinción, aislamiento ni pausa automática de la GUI. El
horizonte de generación laboral sigue siendo el del escenario y se materializa;
debe fijarse igual entre variantes cuando se diseñe una comparación.

`parametros` admite probabilidades del modelo, latencia, tiempo_t, propaga_cifrado,
perfil, propagación y defensa. Los campos desconocidos, IDs de caso o semillas
duplicados y el horizonte inválido se rechazan. Escenarios ilegibles o parámetros
inválidos de un caso producen errores por corrida y no impiden ejecutar los demás.

`paciente_cero: "sorteado"` elige un equipo entre todos mediante SHA-256 y la
clave `paciente_cero`. Reemplaza solamente las infecciones iniciales por un único
propagador; conserva vulnerabilidad, cifrado y disponibilidad declarados. Para
comenzar sin daño previo, declararlo en los estados del escenario. Por defecto
usa la semilla de réplica; `semilla_paciente` permite fijarla aparte. No se incluye
el ID de variante en el sorteo, para conservar el paciente entre políticas con
igual inventario y semilla. El modo declarado conserva también casos sin paciente.

Los procesos del motor no reciben semillas numéricas independientes inventadas:
usan la semilla raíz y su clave de proceso en el protocolo por evento existente.
`configuracion.json` materializa esos espacios de nombres, versión aleatoria,
semilla de paciente si se sorteó y los IDs realmente infectados al inicio.

## Archivos y conservación del código

La campaña guarda un manifiesto con plan materializado, hash de identidad,
Python, plataforma, dependencias instaladas, HEAD, estado y diff de Git cuando
está disponible. Conserva copia y SHA-256 de fuentes Python, tests, herramientas,
esquemas, escenarios, campañas, requirements, `.gitignore` y documentos Markdown
de primer nivel en docs. Incluye fuentes no seguidas por Git; el diff conserva
modificaciones y eliminaciones de archivos seguidos. No copia el entorno virtual
ni resultados históricos dentro de la captura, evitando recursión.

Cada corrida usa el hash de su solicitud, con carpetas `intento-0001`, etc. Guarda:

| Archivo | Contenido |
|---|---|
| configuracion.json | Escenario efectivo normalizado, roles, políticas, estados declarados, defensa, propagación, parámetros, semillas y horizonte |
| estados.json | Foto completa de t=0 y de cada cierre, datos, conocimiento y memoria defensiva |
| eventos.jsonl | Eventos ordenados, con índice estable de registro |
| serie.json / serie.csv | Métricas acumuladas y estados operativos por tick |
| resumen.json | Resultado final, picos, alcance, trabajo, daño, intentos y respuesta |
| pendientes.json | Acciones y actividad que quedan fuera del horizonte |
| manifiesto.json | Estado completa/error, hashes de artefactos, configuración y campaña |

Los estados de t=0 incluyen el parcheo inicial ya aplicado; el escenario conserva
los estados declarados anteriores al parcheo y el evento de campaña inicial
permite distinguirlos. Los informes por invocación se guardan como archivos
numerados nuevos en `reportes`; las versiones previas permanecen disponibles.
La integridad se comprueba por hashes antes de reutilizar una corrida.

## Métricas verificadas

`metricas.reconstruir(config, historia, eventos)` reconstruye sin consultar el
modelo vivo: parte del estado t=0, procesa compromisos, solicitudes terminales,
daño, restauración, alertas y atención y usa estados para infección y disponibilidad.
Contrasta los contadores empresariales y la auditoría del defensor en cada tick.
Una omisión o duplicación de solicitudes, o una discrepancia de daño/compromisos,
impide publicar la corrida como completa.

Se conservan C(T)/N, compromisos secundarios únicos, trabajo completado/generado
(`null` si no hay solicitudes), daño actual y acumulado, ponderación por criticidad,
picos y primer tick sin infección. Se informa cruce del brote extenso `ceil(N/4)`,
departamentos, trabajo por rol y servicio previsto, motivos de falla e intentos
por origen/servicio/motivo. Una solicitud con varias dependencias pertenece al
grupo de cada servicio previsto: esos grupos se superponen y no deben sumarse.
Las solicitudes v8 incluyen rol, dependencias y el índice de la dependencia
fallida; el ID codifica tick, tarea y origen sin colisiones por separadores.

El daño local/remoto se atribuye al primer daño de cada recurso; los dos grupos
son disjuntos. El daño inicial se atribuye a causa local. Una restauración no
borra el acumulado ni cambia esa atribución. Activo crítico dañado significa
propietario con al menos un recurso de criticidad ≥4 dañado alguna vez; es una
convención sintética explícita. No se deriva una puntuación única de beneficio.

La disponibilidad separa atributos explícitos, aislamiento y cifrado, con
equipo-ticks sanos/comprometidos; las causas pueden superponerse y no se suman
como total único. El alcance directo de bloqueos y sus costos mantienen el
contrato del paso 7. Las fallas por dependencias y cortes de tránsito se observan
además en solicitudes. El primer tick sin infección no certifica restauración.
Las demoras de detección y respuesta usan ticks de compromiso, alerta e inicio
efectivo; la espera de cola queda separada. Lo pendiente al terminar se conserva,
sin suponer que fue atendido ni recuperado.

## Evidencia y próximos experimentos

```powershell
.\.venv\Scripts\python.exe herramientas/verificar_experimentos.py
.\.venv\Scripts\python.exe -m unittest discover -v
```

La captura del paso 8 contiene cuatro corridas completas (dos políticas, dos
semillas), una réplica temporal idéntica byte por byte en artefactos científicos
y una reanudación que reutiliza las cuatro. Dos errores de probabilidad inválida
son deliberados; conservan sus intentos y no generan resúmenes. Se reconstruyen
las métricas también desde los archivos exportados. La réplica temporal se usa
solo como comprobación, sin duplicar los resultados versionados.

`resultados/` se ignora para campañas grandes. Se retira la exclusión global de
CSV: escenarios, planes, semillas y referencias pequeñas en `docs/evidencia`
pueden versionarse. El siguiente paso es diseñar y ejecutar el piloto de la
matriz de experimentos, con horizontes y supuestos congelados antes del análisis.


## Incremento 10: análisis y sensibilidad

Pasos 9–10 verificados para el motor abstracto: 1.700 corridas finales, 440 de sensibilidad y 990 pilotos separados. Intervalos, percentiles, emparejamiento por evento, factoriales, censura y control SI en [ANALISIS_PASO10.md](ANALISIS_PASO10.md). Suite completa: 150 pruebas aprobadas. Las conclusiones son sintéticas y no validan congestión ni tasas reales. El paso 11/E9, T1 y D1 completo siguen pendientes.
