# Servicios y politicas de contacto - paso 4

El paso 4 introdujo (motor v4) `consultar_contacto(origen, destino, servicio, contexto)` para
evaluar acceso. La semantica se conserva en el motor v5; ver
[PROPAGACION.md](PROPAGACION.md) para conocimiento, presupuestos y escenario v3.
Ataques y solicitudes legitimas comparten esa consulta y los
mismos controles. No se ejecuta trafico real.

```python
from mvp_ransomworm import RedSimpleMVP
m = RedSimpleMVP(escenario='escenarios/empresa_servicios.json', perfil='empresa')
print(m.consultar_contacto('ad01', 'ad02', 'smb'))          # regla_denegada
print(m.consultar_contacto('ad01', 'archivos01', 'smb'))  # permitido
print(m.consultar_contacto('admin01', 'op01', 'administracion'))  # permitido
```

`consultar_red` queda como diagnostico de VLAN/rutas y capa interna de la
consulta completa. Una red alcanzable puede tener el servicio bloqueado.
La propagacion consulta SMB antes de sortear exito: acceso permitido no
garantiza compromiso. `evaluar_solicitud` usa la misma consulta en contexto
legitimo y registra `evaluacion_solicitud` en el tick actual. Ese registro
describe acceso permitido/rechazado, **no trabajo empresarial completado**.
Generacion de demanda, permisos sobre datos y metricas de servicio son paso 6.

## Inicio dirigido y respuesta

Cada consulta representa una solicitud y respuesta como transaccion atomica.
La politica global, el firewall de salida del origen y el de entrada del destino
autorizan **el inicio A->B**. Su respuesta B->A pertenece a esa misma solicitud
y no necesita otra autorizacion de inicio, pero si camino de retorno y permisos
de transito de red del paso 3. Se admite retorno asimetrico si existe.

Permitir A->B no autoriza iniciar B->A. El inicio inverso requiere otra consulta
y todos los controles se evaluan de nuevo. No hay sesiones persistentes, cache
de autorizacion ni contexto `respuesta` que permita saltar reglas. Un aislamiento
se respeta en la siguiente consulta; no queda una sesion previa abierta.

El contexto admite `ataque` o `legitimo` y no es selector de reglas. Etiquetar
un contacto como legitimo no elude un bloqueo. La unica diferencia corresponde
al supuesto del paso 2: un origen cifrado puede seguir atacando si
`propaga_cifrado=True`; no puede realizar trabajo legitimo. Disponibilidad y
aislamiento se respetan en ambos contextos.

## Precedencia y motivos

La consulta es pura: no modifica estado, no registra eventos ni consume sorteos.
El primer control fallido determina el motivo. Una capa no sobrepasa la
denegacion de otra.

| Orden | Control | Motivos representativos |
|---|---|---|
| 1 | Endpoints distintos y servicio declarado | endpoint_inexistente, mismo_equipo, servicio_desconocido |
| 2 | Estado del origen, luego destino: activo, disponible, aislamiento y cifrado | origen_indisponible, destino_aislado, destino_cifrado |
| 3 | VLAN, gateway, rutas, transito y retorno | sin_ruta, transito_denegado, retorno_sin_ruta, sin_camino_local |
| 4 | Tabla global dirigida | regla_denegada, con ID de regla o predeterminada |
| 5 | Firewall de salida y luego entrada | firewall_salida, firewall_entrada, con ID de regla |
| 6 | Servicio ofrecido por destino | servicio_cerrado |

Contexto o tipo de servicio invalido produce ValueError; un nombre bien formado
no declarado produce servicio_desconocido. El resultado inmutable contiene
permiso, motivo, origen, destino, servicio, contexto, regla global autorizante
o regla que denego y caminos de ida/retorno cuando pudieron calcularse.
No asegura permisos para escribir datos ni exito de explotacion.

## Formato v2 y compatibilidad

[esquema-v2.json](../escenarios/esquema-v2.json) conserva topologia v1 y agrega:

- Raiz: `catalogo_servicios`, nombres unicos, y `politica`.
- Endpoint: `rol`, lista `servicios` ofrecidos y `firewall`.

Roles: estacion, servidor_archivos, dominio y administracion. Son etiquetas
para seleccionar reglas; dependencias, carga y criticidad se agregan despues.
Los servicios son identificadores abstractos, sin implementar SMB, dominio o
administracion real. El catalogo puede declarar otros nombres.

Los JSON v1 se conservan y validan con su esquema. Se normalizan en memoria a
v2: todos los endpoints son estacion, ofrecen smb y tienen firewall permisivo;
la politica global es permisiva. El catalogo de compatibilidad declara smb,
dominio y administracion; solo SMB queda ofrecido. **No se infieren roles por
nombre.** Usar [empresa_servicios.json](../escenarios/empresa_servicios.json)
para servidores y excepciones explicitas. empresa_base.json sigue como referencia
historica del paso 3.

Un perfil del constructor/GUI reemplaza toda la tabla global y la materializa
en `model.G.graph['escenario']['politica']`. Conserva servicios, firewall, cables,
rutas, estados y direcciones. Sin perfil, o con opcion GUI `escenario`, se usa
la tabla del archivo. El nombre de tabla es solo una etiqueta; las reglas
materializadas determinan comportamiento.

## Reglas y firewall

Cada tabla tiene `predeterminada: permitir|denegar` y reglas ordenadas. Gana
**la primera coincidencia**; no hay prioridad implicita por especificidad ni
preferencia general por denegacion. Si ninguna coincide, se usa la predeterminada.
IDs unicos por tabla; listas selectoras vacias y referencias inexistentes se
rechazan antes de crear agentes.

Ejemplo de politica global:

```json
{
  "predeterminada": "denegar",
  "reglas": [
    {"id": "estaciones-a-archivos", "accion": "permitir",
     "origen": {"roles": ["estacion"]},
     "destino": {"roles": ["servidor_archivos"]}, "servicios": ["smb"]}
  ]
}
```

Selectores origen/destino: equipos, roles, departamentos y vlans. Dentro de
cada lista se usa OR; los campos presentes se combinan con AND. `{}` selecciona
cualquiera. Omitir servicios significa todos los declarados. El booleano opcional
`departamentos_distintos` compara los departamentos del par. No se permite
seleccionar por infeccion, vulnerabilidad o proposito.

Cada firewall tiene predeterminada y reglas con id, accion, direccion
(entrada/salida), selector remoto y servicios opcional. Ejemplo:

```json
{
  "predeterminada": "permitir",
  "reglas": [
    {"id": "rechazar-smb-entrante", "accion": "denegar", "direccion": "entrada",
     "remoto": {"roles": ["estacion"]}, "servicios": ["smb"]}
  ]
}
```

La predeterminada del firewall aplica a ambas direcciones de inicio. Una
excepcion de entrada no habilita nuevos inicios de salida. Las respuestas de
la misma transaccion siguen la semantica descrita arriba.

## Perfiles

| Perfil | Reglas de inicio |
|---|---|
| permisivo | Permite por defecto; conserva requisitos de red, firewall y servicio |
| restringir_estaciones | Deniega SMB estacion->estacion, dentro/entre VLAN; permite el resto por defecto |
| separar_departamentos | Deniega todos los servicios entre departamentos diferentes; permite dentro del mismo |
| empresa | Deniega por defecto; permite SMB de estaciones/administracion a archivos, dominio desde estaciones/administracion/servidores de archivos y administracion desde el rol administrativo |

empresa bloquea SMB lateral entre estaciones y preserva sus excepciones si
el destino ofrece el servicio y su firewall permite. separar_departamentos
tambien bloquea archivos y dominio de otro departamento: permite contrastar
el costo de omitir excepciones.

Desde la raiz, diagnostico en t=0 sin avanzar simulacion:

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/servicios_smb.json --consultar computadora1 computadora2 smb
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/servicios_smb.json --consultar computadora1 computadora3 smb
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_servicios.json --perfil empresa --consultar admin01 op01 administracion
```

En GUI: abrir JSON, elegir politica y pulsar Aplicar y reiniciar. El panel
lateral tiene desplazamiento vertical. El CSV incluye version_modelo=4, perfil
y politica_json. No sustituye el manifiesto completo de campanas del paso 8.

Los eventos contacto registran acceso, motivo, regla, servicio, contexto, caminos
y exito probabilistico. El motor aun selecciona segun susceptibilidad real,
sin presupuestos ni descubrimiento: esos limites del atacante son el paso 5.
Para repetir evidencia sin sobrescribir la original:

```powershell
.\.venv\Scripts\python.exe herramientas/verificar_politicas.py --salida resultados/contactos-nuevos.json
```

Ver [VALIDACION.md](VALIDACION.md) para pruebas, evidencia y cierre de H1.

## Incremento del paso 5

El motor actual es v5 y normaliza v1/v2 a v3. Los eventos de ataque son
`descubrimiento` e `intento`; se selecciona por memoria local y presupuesto,
sin filtrar vulnerabilidad. El CSV incluye configuracion de propagacion y
memoria por tick. Ver [PROPAGACION.md](PROPAGACION.md) y
[VALIDACION.md](VALIDACION.md); H1 conserva su verificacion.
