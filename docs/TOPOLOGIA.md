# Topologias declarativas, VLAN y rutas

El motor v5 carga escenarios JSON v1, v2 y v3. El esquema v2 agrega servicios y
politicas dirigidas; ver [POLITICAS_RED.md](POLITICAS_RED.md). El v3 agrega
conocimiento y presupuestos: [PROPAGACION.md](PROPAGACION.md). La configuracion
se valida antes de crear agentes; no requiere instalar paquetes adicionales.
La GUI permite **Abrir escenario JSON** y volver a **Usar red didactica**.

## Uso

Desde la raiz del proyecto:

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/minimos/dos_segmentos_router.json --seed 42 --ticks 10
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_base.json --ticks 10
.\.venv\Scripts\python.exe gui_ransomworm.py
```

En el entorno restringido las pruebas de Tk requieren ejecucion fuera del
sandbox, como se documento en el paso 0. El motor por consola es independiente.

Consulta de una conexion completa, con explicacion y caminos:

```python
from mvp_ransomworm import RedSimpleMVP

m = RedSimpleMVP(escenario='escenarios/minimos/dos_segmentos_router.json')
r = m.consultar_red('pc-a', 'pc-b')
print(r.permitido, r.motivo, r.ida, r.vuelta)
# True permitido ('pc-a', 'sw1', 'r1', 'sw2', 'pc-b') (... retorno ...)
```

`escenario` admite una ruta o un diccionario. Su inventario determina num_nodos,
departamentos, interfaces y estados iniciales; no se combina con estado_inicial
ni con el sorteo inicial de vulnerabilidades de la red didactica. Los parametros
latencia, tiempo_t, prob_infeccion y detector provisional siguen en el constructor.
La GUI conserva la corrida anterior si el archivo nuevo es invalido.

## Contrato de archivo

El [esquema JSON Schema v1](../escenarios/esquema-v1.json) define los campos,
tipos, enumeraciones y limites. `escenarios_red.py` valida ese subconjunto del
esquema y agrega las restricciones de red. No se anuncia como un validador
general de todos los esquemas JSON. Campos desconocidos se rechazan.

| Campo raiz | Contenido |
|---|---|
| version | Entero 1; otras versiones se rechazan |
| id | Identificador del escenario |
| departamentos | Nombres unicos referenciados por los endpoints |
| vlans | ID 1..4094, nombre y subred IPv4 estricta, hasta /30 |
| equipos | Entre 2 y 100; id, departamento, una interfaz y estado inicial explicito |
| switches | id, capacidad, puertos numerados configurados y activo opcional |
| routers | id, capacidad 1..8, interfaces por puerto, rutas, permisos y enrutamiento |
| enlaces | Dos extremos dispositivo/puerto y activo opcional; no libera puertos al caer |

Cada endpoint tiene exactamente una interfaz, puerto fisico 0, IP/prefijo,
VLAN y gateway opcional. `estado` admite los atributos del paso 2; los omitidos
usan LIMPIO, no vulnerable, disponible, sin aislamiento ni cifrado.
Cada puerto de switch declara `modo: acceso` con una sola VLAN, o `troncal`
con una lista no vacia de VLAN permitidas. Ejemplo:

```json
{"numero": 7, "modo": "troncal", "vlans": [10, 20]}
```

Los puertos de router son interfaces L3, con numero, IP/prefijo y una VLAN.
No son puertos transparentes ni subinterfaces de un troncal. Ejemplo de router
con un par de segmentos (su otro puerto debe tener la interfaz VLAN 20):

```json
{
  "rutas": [
    {"destino": "10.0.10.0/24", "puerto": 0},
    {"destino": "10.0.20.0/24", "puerto": 1}
  ],
  "permisos": [
    {"entrada": 10, "salida": 20},
    {"entrada": 20, "salida": 10}
  ]
}
```

Las rutas son explicitas incluso para redes directamente conectadas. Sin
siguiente_salto (o con null), el destino debe pertenecer a la red de salida.
Con siguiente_salto se exige otro router alcanzable en ese dominio. Se elige
el prefijo mas especifico; no hay ECMP ni rutas duplicadas al mismo prefijo.
Los permisos autorizan transito dirigido entre VLAN de entrada y salida,
con denegacion predeterminada. Son permisos de red; filtros por servicio y
excepciones empresariales corresponden al paso 4.

## Entrega y retorno

Una entrega local exige IP de destino dentro de la subred del origen, misma
VLAN y camino L2 activo. Solo los switches reenvian dentro de una VLAN. Una
IP/prefijo igual en otra VLAN no establece conectividad ni obliga al modelo
a atravesar el router para resolverla.

Para destinos externos se necesita gateway local y cada salto debe disponer de
ruta, interfaz, enlace y permiso de transito. Deshabilitar enrutamiento impide
el transito. Se detectan bucles. Se evalua despues un camino completo de retorno;
una ida correcta con retorno ausente se rechaza como `retorno_sin_ruta` u otro
motivo prefijado `retorno_`. Se permite retorno asimetrico si existe. Esto modela
una conexion abstracta bidireccional, sin paquetes, ARP, NAT o protocolos reales.

`consultar_red` comprueba la red, no decide vulnerabilidad, infeccion o exito
probabilistico. El motor del paso 2 aplica disponibilidad y aislamiento al
resolver contagios. El paso 4 ya implementa la consulta `consultar_contacto`, que agrega servicios,
firewall y reglas dirigidas; debe usarse para decidir acceso de solicitudes.

## Validacion y direcciones estables

Se rechazan IDs y puertos repetidos, capacidad insuficiente, referencias
inexistentes, mas de una interfaz o conexion de PC, autoenlaces, puertos ocupados,
VLAN no transportada, IP de red/broadcast, IP o mascara incompatible, gateways
fuera del dominio y siguientes saltos inexistentes. Dos interfaces de un mismo
router no pueden tener redes superpuestas. Un puerto libre puede estar configurado.

Las IP duplicadas se comprueban dentro de cada dominio L2, incluyendo interfaces
de router. Para validar se ignoran las fallas temporales: apagar un enlace no
hace aceptable un conflicto que reapareceria al reabrirlo. Dominios separados
pueden reutilizar direcciones; no se implementan VRF para enrutarlos.

Los escenarios asignan IP explicitamente una sola vez. Apagar switches, routers,
enlaces o equipos no cambia IP, mascara ni gateway. Desconectar o conectar otro
endpoint tampoco renumera los existentes. El grafo es simple: se rechazan enlaces
paralelos entre la misma pareja de dispositivos; usar switches intermedios para
rutas fisicas distintas. No se modelan agregacion de enlaces, STP o DHCP real.

`Switch.conectar` y `desconectar` conservan los puertos numerados. La configuracion
por API de un puerto se hace con `configurar_vlan(puerto, modo, vlan=...,
vlans=...)`. Para crear escenarios nuevos, preferir editar JSON y recargarlo:
modificar directamente NetworkX evita la validacion declarativa y no actualiza
el inventario guardado en el escenario. No se declara validada una topologia
editada de esa manera.

El asignador automatico de la API anterior se conserva por compatibilidad.
Reserva direcciones por red e identificador, sin renumerar al llegar un nombre
anterior alfabeticamente ni al cortar conectividad. Conserva reservas de equipos
desconectados y no las recicla; puede agotarse un /30 aunque un equipo este fuera
de linea. Cambiar explicitamente la red puede requerir nuevas direcciones; no
se considera un corte de disponibilidad. No reemplaza la validacion del JSON.

## Escenarios disponibles

| Archivo en escenarios/minimos | Comprobacion principal |
|---|---|
| dos_pcs.json | Entrega directa, sin switch |
| dos_pcs_switch.json | Entrega local por puertos de acceso |
| dos_vlan_sin_router.json | Camino fisico con aislamiento entre VLAN |
| dos_segmentos_router.json | Dos segmentos con rutas y retorno |
| sin_ruta.json | Ruta de ida ausente |
| sin_retorno.json | Ida valida y retorno ausente |
| enlace_cortado.json | Falla temporal sin renumeracion |
| dos_vlan_router_mismo_switch.json | Endpoints del mismo switch cruzan solo por router; segundo switch como enlace auxiliar |
| troncal_vlan.json | Dos VLAN transportadas entre switches, sin mezcla |
| dos_routers.json | Rutas con siguiente salto y segmento de transito |
| cinco_pcs.json | Ejemplo didactico explicito, estados materializados para semilla 42 |

[empresa_base.json](../escenarios/empresa_base.json) contiene 12 estaciones de
Administracion, 12 de Operaciones, dos servidores de archivos, un dominio
abstracto y una estacion tecnica. Usa VLAN 10/20/30/40, cinco switches de ocho
puertos y cuatro interfaces de router. Las reglas de transito son permisivas
entre segmentos para la futura linea de base; conserva subredes y cables.
Sus 28 endpoints son vulnerables y ad01 empieza propagando. No se han agregado
todavia servicios, dependencias empresariales ni defensores reales.

Sin escenario, RedSimpleMVP sigue generando el ejemplo didactico de cinco PCs
o la cantidad elegida, con switches de ocho puertos y hasta seis PCs por switch.
Las IP se fijan por numero de computadora, no por orden alfabetico. El motor
v5 conserva el protocolo de sorteos 2, pero cambia las trayectorias al limitar
conocimiento e intentos. El ejemplo conserva inventario, direcciones y estado
inicial y se verifica su repetibilidad; las referencias anteriores se preservan.


## Incremento 6 ? actividad empresarial y da?o

Motor v6 y escenarios v4: tareas por rol, dependencias, permisos de datos, da?o local y compartido, restauraci?n y m?tricas separadas de infecci?n y trabajo. Contrato, par?metros sint?ticos y controles en [ACTIVIDAD_EMPRESARIAL.md](ACTIVIDAD_EMPRESARIAL.md). Evidencia en `evidencia/paso6/actividad.json`; suite completa: 110 pruebas. Pr?ximo paso: defensor expl?cito (7).


## Incremento 7: defensor observable y respuesta

Motor v7, esquema v5. H2 y P3 verificados mediante los controles de [DEFENSA.md](DEFENSA.md): memoria de contactos sin etiquetas de infección, cobertura y omisiones, alertas y falsos positivos, cola con capacidad y demoras, aislamiento de PC/puerto/VLAN/switch, reapertura, limpieza, restauración y parcheo separados. Prevención inicial y campañas con cobertura anidada explícita. S1 y cuatro prioridades S2 implementados y verificados en controles; su evaluación estadística E7/E8 sigue pendiente del paso 9.

Evidencia: `evidencia/paso7/defensa.json` y `evidencia/paso7/pruebas-completas.txt` (126 pruebas, incluidas 9 de GUI). El argumento heredado `prob_defensa_it` ahora controla observación de contactos; las descripciones de detección por infectado de los incrementos anteriores son históricas. El próximo paso es el ejecutor reproducible (8). T1 y el cierre académico completo mantienen sus requisitos pendientes.
