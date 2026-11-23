# Propagación por vulnerabilidad — paso 5

El motor v5 separa descubrimiento, selección de destinos, consulta de contacto
y resolución de compromiso. Todo opera sobre direcciones, agentes y grafos
abstractos: no ejecuta consultas de red reales, exploits o cifrado de archivos.
La implementación está en `propagacion.py`; las fases siguen en el modelo.

## Conocimiento local y política fija

Cada endpoint tiene una caché inicial de direcciones declarada por escenario.
Puede estar vacía o contener datos obsoletos, incluyendo direcciones sin equipo.
La selección recibe únicamente direcciones conocidas, subred propia, presupuesto,
preferencia local y sorteos por evento. No recibe agentes, servicios,
vulnerabilidades, infección o disponibilidad de los destinos.

Los rangos de descubrimiento son pistas de direcciones candidatas, no un
inventario de hosts vivos ni permisos de comunicación. Se consulta como máximo
el presupuesto de descubrimiento por origen activo y tick. Se excluyen IP propia,
direcciones ya conocidas y las consultadas antes en esa infección. Una consulta
usa el mismo servicio y los controles de `consultar_contacto`, sin explotación:
solo aprende la dirección si el servicio resulta accesible. Un endpoint protegido
puede descubrirse igual que uno vulnerable. El selector no conoce esa diferencia.

Una consulta sin respuesta útil no incorpora el destino a la caché. No se vuelve
a descubrir esa dirección durante la misma infección, aunque luego cambien las
reglas: es una limitación de esta política fija, pendiente de otras variantes.
Los datos iniciales no se verifican gratis; se intentan como direcciones conocidas.

La memoria es por origen, sin compartir descubrimientos globalmente. Al limpiar
o comprometer nuevamente un endpoint se reinicia a su caché declarada, no a la
del infectante. Esta caché representa datos disponibles en ese host, no malware
persistente que sobreviva a la limpieza.

Los descubrimientos del tick t se guardan al cierre y recién pueden usarse para
intentos en t+1. Las decisiones de otros agentes no ven esa memoria nueva durante
el tick. El historial guarda copias de conocidos y consultados para cada origen.

## Presupuestos y selección

Hay dos límites independientes por **origen activo y tick**:

- `presupuesto_descubrimiento`: consultas para aprender direcciones.
- `presupuesto_intentos`: contactos de explotación abstracta hacia la caché.

Una dirección inexistente, servicio cerrado, regla denegada, endpoint protegido
o ya infectado consume su consulta o intento. Los intentos no se reservan solo
para aciertos elegibles. Un presupuesto cero deshabilita esa actividad. Si hay
menos candidatos que presupuesto, se usan los disponibles, sin inventar contactos.

En cada selección se forman las clases local y remota comparando la IP candidata
con la subred del origen. Si ambas tienen candidatos, `preferencia_local` decide
la clase con esa probabilidad; se elige uniformemente dentro de ella. Si una
clase está vacía se utiliza la otra. No se repite dirección dentro de una fase
del tick, y descubrimiento excluye las direcciones que ya integran la caché.

Los intentos pueden repetir una dirección en ticks posteriores, incluso después
de un compromiso previo: el selector fijo no filtra estados ocultos ni aprende
del resultado de explotación. Los sorteos de descubrimiento y selección usan
procesos separados e identidades de tick/origen/posición. El éxito usa tick,
origen, dirección y mecanismo; consultar la GUI no altera esos sorteos.

## Resolución de un intento

Después de elegir una dirección, el evaluador la resuelve a un endpoint y aplica:

1. Existencia y resolución de dirección. Direcciones duplicadas de dominios
   diferentes se resuelven por VLAN local o camino de red; si no hay resolución
   única se registra `direccion_ambigua`, sin elegir por vulnerabilidad.
2. Disponibilidad, aislamiento, red, política, firewall y servicio mediante la
   consulta común del paso 4.
3. Estado susceptible (`LIMPIO` o `ELIMINADO`) y vulnerabilidad específica `worm`.
4. Sorteo de éxito con `prob_infeccion`, solamente si el intento es elegible.

El mecanismo implementado es `worm`; el servicio de contacto es configurable y
debe estar declarado en el catálogo. No se ha implementado la extensión por
credenciales. Una protección contra `worm` impide el nuevo compromiso por esta
vía; no limpia al paciente cero ya comprometido.

Las decisiones usan la foto efectiva del tick. Si varios orígenes tienen éxito
contra el mismo susceptible, se registran sus intentos y un solo evento de
compromiso para el endpoint. El nuevo infectado entra LATENTE al cierre de c;
pasa a PROPAGANDO al cierre de c+latencia, y su primer contacto potencial es
c+latencia+1, si dispone de conocimiento y presupuesto.

`tiempo_t` sigue siendo la demora independiente de cifrado desde c. El aislamiento
no detiene el daño local. `propaga_cifrado=False` impide emitir desde el tick
posterior al cifrado; con True puede continuar si está disponible y sin aislamiento.
Estos parámetros se configuran en el constructor Python; latencia y tiempo_t
también están en la GUI. Se mantienen los tiempos y precedencias del paso 2.

## Escenario v3 y valores sintéticos iniciales

[esquema-v3.json](../escenarios/esquema-v3.json) conserva los campos v2 y exige
un objeto `propagacion` completo. Ejemplo de un control con dirección conocida:

```json
{
  "mecanismo": "worm",
  "servicio": "smb",
  "presupuesto_descubrimiento": 0,
  "presupuesto_intentos": 1,
  "preferencia_local": 0.8,
  "redes_descubrimiento": [],
  "conocimiento_inicial": [
    {"origen": "pc-a", "direcciones": ["10.0.10.20"]}
  ]
}
```

Los archivos v1/v2 se conservan y normalizan a v3 en memoria. Los valores por
defecto son **supuestos sintéticos de diseño**, no calibración ni garantía de brote:

| Parámetro | Valor inicial |
|---|---|
| Descubrimientos | 3 consultas/origen/tick |
| Intentos | 1 intento/origen/tick |
| Preferencia local | 0,8 |
| Conocimiento inicial | Vacío |
| Ventanas de descubrimiento | Primer bloque /28 de cada subred de endpoints; si la subred es menor se conserva; se combinan ventanas solapadas/adyacentes |
| Mecanismo y servicio | worm por smb |

Las ventanas se derivan de subredes configuradas, sin buscar equipos vulnerables
ni usar sus direcciones individuales para acertar. Esto concede pistas de redes,
no conocimiento de su ocupación. No promete explorar toda una /24; para hacerlo
debe declararse esa red. Una IP fuera de la ventana puede aparecer en la caché
inicial. En v2 sin SMB declarado se necesita un escenario v3 con servicio de
propagación declarado explícitamente; no se adivina otro mecanismo.

El conjunto de rangos explícitos no puede superponerse y admite hasta 4096
direcciones candidatas. Los presupuestos son enteros 0…4096; preferencia finita
0…1. Se rechazan campos desconocidos, orígenes inexistentes/repetidos, IP inválida,
IP propia o duplicados en la caché. Una IP válida sin endpoint es admisible y
permite controlar intentos fallidos. Los rangos /32 sirven para esos controles;
no cambian las subredes físicas del escenario.

El constructor admite `propagacion={...}` como reemplazo parcial de esos campos;
el resultado completo se materializa y valida antes de crear agentes. El perfil
de políticas del paso 4 no modifica conocimiento, rangos ni presupuestos.

## Eventos, GUI y reproducción

| Evento | Contenido |
|---|---|
| descubrimiento | Origen, dirección, endpoint si se resuelve, servicio, acceso/motivo y observación servicio_accesible o sin_respuesta_util |
| intento | Dirección elegida, mecanismo, servicio, contacto_permitido, motivo_contacto, elegibilidad, éxito y motivo final |
| presupuesto_propagacion | Consultas/intentos realizados y límites del origen en ese tick |
| compromiso | Una transición a latencia por endpoint y tick |

Motivos de resolución incluyen `destino_inexistente`, `direccion_ambigua`,
`ya_comprometido`, `no_vulnerable`, `fallo_probabilistico` y `exito`, además de
los rechazos de red/servicio/política. El registro detallado es evidencia del
evaluador; el selector no consulta motivos que revelen estado oculto. El antiguo
evento `contacto` del motor v4 se sustituye por descubrimiento/intento explícitos.

La GUI carga los presupuestos del JSON, permite editarlos al reiniciar y exporta
`propagacion_json` y `conocimiento_json` por tick. La pausa automática considera
progresión local pendiente y acciones posibles con presupuesto. Una PC cifrada
en latencia sigue progresando; una pausa sin acciones no certifica extinción.

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/descubrimiento_limitado.json --ticks 4
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_propagacion.json --descubrimientos 3 --intentos 1 --preferencia-local 0.8 --ticks 10
.\.venv\Scripts\python.exe herramientas/verificar_propagacion.py --salida resultados/propagacion-nueva.json
```

Para controlar el mecanismo sin detección provisional:

```python
from mvp_ransomworm import RedSimpleMVP
m = RedSimpleMVP(escenario='escenarios/minimos/descubrimiento_limitado.json',
                prob_infeccion=1, prob_defensa_it=0, tiempo_t=10)
m.step()  # Descubre pc-b; no intenta todavía.
m.step()  # Primer intento elegible; pc-b entra LATENTE.
```

Los nuevos escenarios son descubrimiento_limitado, destino_inexistente y
propagacion_conocida (esta última declara cachés completas solo para aislar
pruebas de fases). empresa_propagacion conserva inventario y servicios del
paso 4 y declara una caché de ad01 con dos endpoints y una dirección inexistente.
Los casos anteriores siguen disponibles, pero sus trayectorias cambian al usar
conocimiento limitado y presupuestos. Las referencias previas no se sobrescriben.

El paso 5 no incluye aprendizaje adaptativo, defensor observable, carga empresarial
ni campañas estadísticas. Ver [VALIDACION.md](VALIDACION.md) para aceptación y
evidencia; el próximo paso es actividad empresarial y daño, antes de defensas.
