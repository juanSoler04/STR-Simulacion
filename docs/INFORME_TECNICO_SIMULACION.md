# Informe técnico de la simulación de un ransomware worm

Este proyecto permite estudiar cómo se propaga una infección entre equipos de una empresa y cómo las medidas de prevención y respuesta modifican el contagio, el daño a los datos y el trabajo que la empresa consigue completar. Combina agentes, una red representada mediante un grafo, decisiones probabilísticas y un reloj de tiempo discreto.

El resultado es un **modelo abstracto ejecutable**, con experimentos reproducibles y una interfaz gráfica. Las PCs, los servidores y los dispositivos de red son objetos de Python. El worm se representa mediante estados y reglas: no se ejecuta malware, no se explota SMB, no se envían paquetes y no se cifran archivos reales.

Las explicaciones y los fragmentos siguientes corresponden al motor versión 9 y al código actual del repositorio. Las referencias indican el archivo y la línea de inicio de la función relevante; las líneas pueden desplazarse si se modifica el código.

## 1. Qué se desarrolló en el proyecto

La implementación actual reúne estos componentes:

| Componente | Qué permite estudiar | Código principal |
|---|---|---|
| Dispositivos y topología | PCs, servidores, switches, routers, puertos y enlaces | [modelo_agentes.py](../modelo_agentes.py), [topologia.py](../topologia.py) |
| Conectividad | VLAN, subredes IPv4, gateways, rutas, tránsito y retorno | [conectividad.py](../conectividad.py) |
| Control de acceso | Servicios ofrecidos, reglas globales y firewalls de host | [politicas_red.py](../politicas_red.py) |
| Worm | Descubrimiento, memoria local, intentos, contagio y latencia | [propagacion.py](../propagacion.py), [mvp_ransomworm.py](../mvp_ransomworm.py) |
| Actividad empresarial | Tareas, dependencias, permisos y daño a recursos | [actividad_empresarial.py](../actividad_empresarial.py) |
| Defensa | Observación, alertas, colas, aislamiento y recuperación | [defensor.py](../defensor.py) |
| Experimentos | Configuración efectiva, semillas, campañas, exportación e integridad | [experimentos.py](../experimentos.py), [diseno_experimental.py](../diseno_experimental.py) |
| Análisis | Métricas, contrastes, sensibilidad y tiempos censurados | [metricas.py](../metricas.py), [analisis_experimental.py](../analisis_experimental.py) |
| Interfaz gráfica | Ejecutar, inspeccionar, comparar resultados y exportar | [gui_ransomworm.py](../gui_ransomworm.py), [gui_paneles.py](../gui_paneles.py) |

Los pasos 9 y 10 incluyen campañas y análisis ya realizados. El paso 11, referido a adaptación o aprendizaje, se omitió por tu indicación: **el worm y el defensor utilizan políticas fijas configurables**. La GUI se integró con esos experimentos y con el mismo motor utilizado por consola.

## 2. Fundamento del modelo

### 2.1 Simulación basada en agentes y grafos

Una simulación basada en agentes describe entidades con atributos propios y reglas de interacción. En este proyecto, cada computadora es un `ComputadoraAgent`, derivado de `mesa.Agent`; el modelo general deriva de `mesa.Model`.

La red física es un grafo de NetworkX: los nodos representan dispositivos y las aristas representan enlaces. Cada enlace conserva sus puertos y su estado activo. Mesa coloca los agentes de computadora sobre los nodos mediante `NetworkGrid`.

Hay una distinción importante: **los switches y routers son objetos de infraestructura, no agentes Mesa que se infectan**. El defensor también tiene una clase propia, pero su ejecución se agenda explícitamente desde el motor. La herencia y los nombres de clase no implican que todas las entidades ejecuten un `step()` independiente.

Referencia: `topologia.py`, función `crear_red_desde_escenario`, línea 42.

### 2.2 Tiempo discreto y actualización sincrónica

Un *tick* es un paso del reloj del modelo. No equivale automáticamente a un segundo o minuto real: esa equivalencia requeriría calibración externa.

El motor toma una fotografía del estado al comienzo del tick, calcula decisiones y después aplica los resultados. Así, un equipo que acaba de infectarse no contagia inmediatamente a otro dentro del mismo paso por haber sido recorrido antes en una lista.

En `mvp_ransomworm.py`, función `step`, línea 236, aparecen estas operaciones:

```python
foto = self.instantanea()
pcs = self.equipos()
# 3. Politica fija sobre memoria local, sin elegir por vulnerabilidades.
compromisos, nuevos, eventos = self.propagador.decidir(t, foto)
self.eventos.extend(eventos)
danos = self.actividad.decidir(t, foto)
self.defensor.observar(t, proyectar_contactos(self.eventos[inicio_eventos:]))
self.defensor.atender(t)
```

Antes de esa fotografía se aplican los eventos programados y las intervenciones que entran en vigor. Después se resuelven latencia, cifrado, nuevos compromisos, conocimiento y daño; finalmente se registra el estado de cierre.

## 3. Cómo se simulan las PCs y los servidores

### 3.1 Atributos de cada equipo

`ComputadoraAgent` representa tanto una estación como un servidor. El rol, los servicios y los recursos distinguen su función empresarial; no se simula un sistema operativo completo.

En `modelo_agentes.py`, línea 7, la inicialización incluye:

```python
self.rol = 'estacion'
self.servicios = {'smb'}
self.firewall = {'predeterminada': 'permitir', 'reglas': []}
self.infeccion = "LIMPIO"
self.vulnerabilidades = {"worm": False}
self.aislado = False
self.disponible = True
self.cifrado = False
self.comprometido_en = None
```

El escenario sustituye los valores predeterminados por la configuración de cada equipo: dirección IPv4, máscara, gateway, VLAN, departamento, rol, servicios y firewall. Los roles admitidos son estación, servidor de archivos, dominio y administración.

### 3.2 Los estados son dimensiones independientes

| Atributo | Significado |
|---|---|
| `infeccion` | `LIMPIO`, `LATENTE`, `PROPAGANDO` o `ELIMINADO` |
| `vulnerabilidades['worm']` | Puede ser comprometido por el mecanismo abstracto del worm |
| `aislado` | Tiene restringidas las comunicaciones |
| `disponible` | Puede participar operativamente en contactos |
| `cifrado` | Presenta el efecto local de cifrado simulado |
| `comprometido_en` | Tick en el que comenzó la infección |

Un equipo vulnerable todavía puede estar limpio. Un equipo aislado puede seguir infectado. Limpiar una infección no restaura sus datos ni elimina automáticamente su vulnerabilidad. A su vez, restaurar datos no elimina el worm.

El atributo `state` de la GUI resume esas dimensiones en un único color. Su prioridad comienza por `BLOQUEADO` si hay cifrado y después `CUARENTENA` si hay aislamiento. Por eso **el color por sí solo no permite contar todas las infecciones**. Las reglas y métricas utilizan los atributos independientes, no ese resumen visual.

Referencia: `modelo_agentes.py`, propiedades `tiene_infeccion` y `state`, líneas 35 y 39.

## 4. Cómo se simula un switch

### 4.1 Puertos y enlaces

La clase `Switch`, en `modelo_agentes.py`, línea 71, mantiene una cantidad limitada de puertos, sus conexiones y su configuración de VLAN. Al conectar dispositivos se comprueba que existan puertos libres en los extremos. Una PC tiene una sola interfaz física en esta representación.

Hay una diferencia entre deshabilitar y desconectar: deshabilitar conserva el cable y el puerto ocupado; desconectar elimina el enlace y libera los puertos. Esto permite representar una interrupción sin modificar permanentemente la topología.

Referencias: `Switch.configurar_vlan`, línea 139; `Switch.conectar`, línea 162; `Switch.desconectar`, línea 199.

### 4.2 Reenvío de capa 2 y VLAN

La VLAN representa un dominio lógico de comunicación local. Un puerto de acceso admite una VLAN; uno troncal admite una lista. La función `camino_local` busca un recorrido compatible con la VLAN y con los dispositivos y enlaces activos.

En `conectividad.py`, línea 24, el recorrido comprueba:

```python
if vlan not in _vlans(grafo, actual, pa) or vlan not in _vlans(grafo, vecino, pb):
    continue
if vecino == b and pb == destino[1]:
    return camino + (vecino,)
if grafo.nodes[vecino]['tipo'] == 'switch':
    vistos.add(vecino)
    cola.append((vecino, camino + (vecino,)))
```

La condición final evita usar una PC o un router como puente intermedio de capa 2. El router puede ser el extremo de ese tramo, pero para continuar hacia otra red debe intervenir la lógica de enrutamiento.

Esta abstracción responde «¿existe un camino local válido?». No reproduce tramas Ethernet, aprendizaje de direcciones MAC, ARP, colas de paquetes ni protocolos de control de bucles. La búsqueda usa un conjunto de visitados para terminar; eso no constituye una simulación de STP.

## 5. Cómo se simula un router

### 5.1 Interfaces y rutas

La clase `Router`, en `modelo_agentes.py`, línea 217, agrega interfaces IPv4, rutas, permisos de tránsito y una opción para habilitar el enrutamiento. Hereda de `Switch` para reutilizar la administración de puertos; la conectividad sigue distinguiendo ambos tipos de dispositivo.

Cuando el destino pertenece a otra subred, `_ida` exige un gateway alcanzable. Luego `_ruta_router` selecciona la ruta más específica, comprueba las interfaces y los permisos de tránsito entre VLAN y continúa hacia el destino o hacia otro router.

En `conectividad.py`, función `_ruta_router`, línea 65:

```python
candidatas = [r for r in router.rutas if IPv4Address(pc.ip) in IPv4Network(r['destino'])]
if not candidatas:
    return (), 'sin_ruta'
ruta = max(candidatas, key=lambda r: IPv4Network(r['destino']).prefixlen)
```

Por ejemplo, una ruta `/24` prevalece sobre una `/16` si ambas contienen la dirección buscada. Es una selección por prefijo más largo. Los permisos de tránsito son dirigidos: permitir el paso de una VLAN a otra no garantiza que exista el retorno.

### 5.2 Se exige ida y vuelta

Una conexión abstracta necesita que ambos extremos puedan responderse. En `conectividad.py`, función `consultar_red`, línea 119:

```python
ida, motivo = _ida(grafo, origen, destino)
if not ida:
    return ResultadoRed(False, motivo)
vuelta, motivo = _ida(grafo, destino, origen)
if not vuelta:
    return ResultadoRed(False, 'retorno_' + motivo, ida)
return ResultadoRed(True, 'permitido', ida, vuelta)
```

Esto permite detectar rutas asimétricas incompletas. Una ruta de ida por sí sola no basta para considerar viable el contacto.

Los escenarios JSON emplean direccionamiento declarado. Existe además un mecanismo auxiliar de asignación de direcciones en la construcción programática, con reservas estables y validación de capacidad; no intercambia mensajes DHCP. Tampoco se implementan protocolos dinámicos de enrutamiento, NAT o temporización de paquetes.

## 6. Tener un cable no significa poder contagiar

La conectividad física es una condición necesaria, pero hay más filtros. `consultar_contacto`, en `politicas_red.py`, línea 122, evalúa una solicitud dirigida a un servicio:

1. Comprueba los endpoints, el servicio y que no se trate del mismo equipo.
2. Verifica que los extremos estén activos, disponibles y sin aislamiento; controla el efecto del cifrado.
3. Comprueba VLAN, gateways, rutas, permisos de tránsito y retorno.
4. Evalúa la política global, en orden, utilizando la primera regla coincidente.
5. Evalúa el firewall de salida del origen y el de entrada del destino.
6. Exige que el destino ofrezca el servicio solicitado.

Las reglas pueden seleccionar equipos, roles, departamentos, VLAN y servicios. Cuando ninguna coincide se aplica la decisión predeterminada. El perfil `empresa`, por ejemplo, deniega por defecto y habilita accesos concretos a archivos, dominio y administración.

La respuesta de una solicitud autorizada necesita retorno de red, pero no se trata como una nueva solicitud inversa sometida otra vez a las reglas de inicio. Es una operación atómica; no se mantienen sesiones TCP.

El propósito `ataque` no saltea los controles. Tanto el trabajo legítimo como el worm atraviesan este evaluador. La excepción explícita es la opción `propaga_cifrado`: permite que un origen cifrado siga emitiendo ataques si se activa; no abre servicios ni vuelve accesible un destino cifrado.

## 7. Cómo se representa el worm

### 7.1 Un comportamiento distribuido entre equipos infectados

No hay un agente worm que viaje físicamente por las aristas. El motor conserva la infección en cada PC y el componente `PropagacionVulnerabilidad` decide qué hacen los orígenes capaces de propagar.

La lógica combina cuatro elementos: una máquina de estados de infección, memoria local de direcciones, presupuestos de actividad y una probabilidad de éxito por intento elegible.

```mermaid
flowchart LR
    A[Limpio y vulnerable] -->|Intento elegible exitoso| B[Latente]
    B -->|Cumple latencia| C[Propagando]
    B -->|Limpieza| D[Eliminado]
    C -->|Limpieza| D
    D -->|Continúa vulnerable y recibe otro contagio| B
```

El cifrado y el aislamiento no aparecen como estados exclusivos en ese diagrama porque son atributos paralelos. Un equipo puede permanecer `PROPAGANDO` en su estado de infección y estar impedido de emitir por aislamiento o cifrado.

### 7.2 Qué sabe el worm

Cada origen conserva dos conjuntos: `conocidos`, con direcciones aprendidas o declaradas inicialmente, y `consultados`, con direcciones que ya investigó. Los candidatos se construyen a partir de rangos de descubrimiento configurados, con un máximo validado de 4096 direcciones.

La selección de objetivos no recibe la vulnerabilidad ni el estado de infección de las otras PCs. El evaluador necesita conocer el inventario para resolver una IP y verificar el contacto, pero esa información no se entrega al selector como conocimiento omnisciente.

En `propagacion.py`, función `decidir`, línea 112:

```python
consultas = elegir(candidatos, config['presupuesto_descubrimiento'], 'descubrimiento')
intentos = elegir(conocidos - {pc.ip}, config['presupuesto_intentos'], 'seleccion')
nuevos[origen] = dict(conocidos=set(), consultados=set(consultas))
```

Las consultas exploran direcciones; los intentos usan direcciones conocidas al comenzar el paso. **Una dirección descubierta en este tick recién puede usarse para intentar infectar en un tick posterior.** Una consulta se incorpora a conocidos si el contacto al servicio está permitido: no demuestra que el equipo sea vulnerable.

Los rangos pueden incluir direcciones sin dispositivos. Esas consultas fallan con un motivo explícito. Al infectarse un nuevo equipo se reinicia su memoria a la configuración inicial declarada; no hereda automáticamente la lista del infectante.

### 7.3 Presupuesto y preferencia local

Cada emisor dispone de límites por tick para descubrimientos e intentos. La política separa direcciones de su propia subred y direcciones remotas. Si ambas clases tienen candidatos, `preferencia_local` determina la probabilidad de elegir la clase local; si una está vacía utiliza la otra.

La selección no repite una dirección dentro de la misma selección del tick. Una dirección conocida sí puede volver a recibir intentos en ticks posteriores. Las consultas ya realizadas se excluyen del descubrimiento futuro, aunque hayan fallado.

Referencia: `propagacion.py`, función `seleccionar_destinos`, línea 46.

### 7.4 Condiciones exactas para contagiar

El origen debe estar `PROPAGANDO`, sin aislamiento, disponible y activo; si está cifrado necesita que se permita propagar en esa condición. Después se debe autorizar el contacto al servicio. Finalmente, el destino debe estar limpio o eliminado y conservar la vulnerabilidad.

En `propagacion.py`, dentro de `decidir`:

```python
if objetivo.infeccion not in {'LIMPIO', 'ELIMINADO'}:
    motivo = 'ya_comprometido'
elif not objetivo.vulnerable:
    motivo = 'no_vulnerable'
else:
    elegible = True
    exito = modelo.sorteo('contacto', tick, origen, direccion, config['mecanismo']) < modelo.prob_infeccion
    motivo = 'exito' if exito else 'fallo_probabilistico'
```

En términos del modelo:

`contagio = emisor habilitado ∧ contacto permitido ∧ destino susceptible ∧ U < p`

Aquí `U` es el número pseudoaleatorio del evento y `p` es `prob_infeccion`. Con `p = 0,6`, un intento elegible tiene probabilidad 0,6 de éxito; no significa que el 60 % de toda la red se infecte por tick. Con `p = 1` todavía pueden impedir el contagio el aislamiento, la política, un servicio cerrado o un parche.

Como referencia teórica, para `k` intentos independientes sobre un mismo destino que permanece elegible, la probabilidad de al menos un éxito es `1 − (1 − p)^k`. No se puede aplicar directamente esa fórmula al total de la empresa: cambian los contactos, las defensas, el conocimiento y la elegibilidad.

Varios orígenes pueden tener éxito sobre un mismo destino en el mismo paso. El conjunto `compromisos` evita duplicar la transición de ese equipo; el registro conserva los intentos individuales.

## 8. Latencia, cifrado y orden de los acontecimientos

La latencia separa «ya está infectado» de «ya puede propagar». El tiempo hasta cifrado se calcula desde el compromiso, no desde el final de la latencia.

En `mvp_ransomworm.py`, resolución dentro de `step`:

```python
edad = t - estado.comprometido_en
if estado.infeccion == "LATENTE" and edad >= self.latencia:
    pc.infeccion = "PROPAGANDO"
    self.eventos.append({"tick": t, "tipo": "fin_latencia", "equipo": nombre})
if not estado.cifrado and edad >= pc.tiempo_t:
    pc.cifrado = True
    self.eventos.append({"tick": t, "tipo": "cifrado", "equipo": nombre})
```

Ejemplo de tiempos: B se compromete al cierre del tick 1, con latencia 1 y demora de cifrado 20, sin intervenciones:

| Tick | Qué sucede con B |
|---|---|
| 1 | Se registra el compromiso y queda `LATENTE` |
| 2 | Las decisiones todavía lo ven latente; al cierre pasa a `PROPAGANDO` |
| 3 | Puede comenzar a descubrir e intentar contagiar, según su memoria y presupuestos |
| 21 | Alcanza edad 20 y se marca cifrado al cierre |
| 22 | El cifrado impide nuevas emisiones si `propaga_cifrado` está desactivado |

En el tick 21 todavía puede emitir antes del cierre porque la fotografía inicial aún lo muestra sin cifrar. Si la demora de cifrado fuese menor o igual a la latencia, podría cifrarse antes de llegar a emitir. Estas consecuencias pertenecen al orden explícito del motor.

## 9. Cómo se simulan el ransomware y el daño empresarial

### 9.1 Cifrado local y recursos de datos

El efecto ransomware tiene dos representaciones relacionadas: el indicador `cifrado` del equipo y el estado `danado` de cada recurso de datos. Los recursos son registros con propietario, unidades, criticidad, lectores y escritores. No contienen archivos de usuario.

Una vez alcanzada la demora de daño, un origen infectado puede dañar recursos locales. También puede dañar un recurso remoto si figura como escritor y logra un contacto SMB permitido con su propietario.

En `actividad_empresarial.py`, función `decidir`, línea 52:

```python
local = r['equipo'] == origen
if local or (origen in r['escritores'] and m.consultar_contacto(
        origen, r['equipo'], 'smb', contexto='ataque').permitido):
    danos.setdefault(rid, (origen, local))
```

Esto explica por qué **un servidor puede conservar su infección en `LIMPIO` y tener un recurso compartido dañado**: una estación comprometida tenía permiso para escribir allí. El daño remoto no equivale a infectar el sistema del servidor ni activa por sí mismo su indicador local `cifrado`.

El aislamiento limita contactos remotos, pero no elimina la infección ni impide por sí solo el daño a recursos locales. La restauración recupera el estado actual del recurso; `danado_alguna_vez` conserva el antecedente para medir daño acumulado.

### 9.2 Trabajo legítimo y costo de defender

Las tareas empresariales se generan según el rol, su período y sus orígenes. Cada tarea puede depender de varios servicios o recursos: por ejemplo, consultar el dominio y leer el servidor de archivos. Solo se completa si todas las dependencias necesarias funcionan y los permisos y datos lo permiten.

Las solicitudes se generan incluso cuando el origen está fuera de servicio. De esa forma, aislar muchas PCs no hace desaparecer artificialmente la demanda de trabajo: las solicitudes pendientes de ese servicio cuentan como fallidas.

Las principales medidas separan:

- **Fracción comprometida:** equipos comprometidos alguna vez divididos por el total.
- **Fracción de trabajo:** solicitudes completadas divididas por las generadas; sin solicitudes es indefinida, no éxito automático.
- **Daño ponderado acumulado:** suma de `unidades × criticidad` de los recursos dañados alguna vez.
- **Costos de intervención:** ticks con equipos sanos aislados, indisponibles o afectados por bloqueos.

Referencias: `ActividadEmpresarial.instantanea`, línea 122; reconstrucción independiente en `metricas.py`, línea 9.

## 10. Cómo actúa la defensa

### 10.1 Observa actividad y puede equivocarse

El defensor no recibe la lista verdadera de equipos infectados. La función `proyectar_contactos`, en `defensor.py`, línea 29, reduce la información disponible:

```python
return [dict(tick=e['tick'], origen=e['origen'],
             destino=e.get('direccion', e.get('destino')), servicio=e['servicio'])
        for e in eventos if e['tipo'] in {'intento', 'descubrimiento', 'contacto_legitimo'}]
```

La observación mezcla actividad legítima y del worm, sin entregar el resultado de explotación ni la etiqueta de infección. La cobertura decide qué orígenes se monitorizan y `prob_observacion` qué contactos llegan a la memoria. Dentro de una ventana temporal se cuentan destinos distintos por origen y se compara con un umbral. También existe ruido configurable de falsas alertas.

Por eso puede haber alertas sobre equipos sanos y equipos comprometidos sin alertar. El motor utiliza después la verdad interna para evaluar aciertos y errores, pero no se la devuelve al detector. `prob_defensa_it`, conservado por compatibilidad, controla observación; no debe interpretarse como probabilidad de curar automáticamente cada infección.

### 10.2 Cola, capacidad y demoras

Una alerta entra en una cola. Su atención depende de cuándo resulta elegible, de la capacidad por tick y de la prioridad: FIFO, criticidad, conectividad o combinada. La conectividad de prioridad es un conteo de contactos de servicio permitidos calculado inicialmente; no es una medición de tráfico ni una consulta secreta sobre infecciones futuras.

En `DefensorAgent.atender`, línea 160, la intervención atendida comienza así:

```python
inicio = tick + 1  # decisiones al cierre; efecto en la siguiente foto
fin = inicio + self.intervenciones[tipo]['duracion']
b = dict(tipo=tipo, objetivo=objetivo, inicio=inicio, fin=fin, alerta=a['id'])
self.bloqueos.append(b)
```

Una alerta de este paso no cancela retroactivamente un contagio que ya se decidió. El bloqueo tiene un intervalo de vigencia; su vencimiento permite reabrir comunicaciones si no hay otra restricción.

### 10.3 Medidas disponibles

| Medida | Efecto implementado |
|---|---|
| PC | Activa el aislamiento del equipo |
| Puerto | Deshabilita temporalmente el enlace de la PC a su switch |
| Segmento | Desactiva los endpoints de la VLAN en el grafo efectivo |
| Switch | Desactiva el switch en el grafo efectivo y corta recorridos que lo necesitan |
| Limpieza | Cambia la infección a `ELIMINADO` y reinicia la memoria local del worm |
| Restauración | Quita el cifrado, recupera disponibilidad y recursos del equipo |
| Parcheo | Elimina la vulnerabilidad abstracta del worm |

Los bloqueos de red se representan en una copia efectiva del grafo; no requieren borrar permanentemente los cables. La estrategia S1 agrega alertas por actividad agregada de los orígenes conectados a un switch. Apagar ese dispositivo puede contener actividad y afectar al mismo tiempo el trabajo legítimo de otros equipos.

Parchear previene nuevos compromisos por este mecanismo, pero no limpia una infección existente. Limpiar sin parchear deja abierta la reinfección. Restaurar sin limpiar puede permitir que el daño reaparezca. Estas acciones separadas permiten comparar estrategias y costos.

Referencias: `defensor.py`, `red_efectiva`, línea 95; `observar`, línea 131; `mvp_ransomworm.py`, `_aplicar_eventos`, línea 169.

## 11. Parámetros de la demostración y de los experimentos

No todos los valores predeterminados corresponden a la campaña científica. La demostración facilita observar una red pequeña; el catálogo materializa escenarios empresariales y tratamientos concretos.

| Parámetro | Construcción básica del motor | Referencia del catálogo del paso 9 |
|---|---|---|
| Equipos | 5 por defecto | Inventario del escenario empresarial |
| Paciente inicial | `computadora1` | `ad01` en E0-ad; otros casos lo cambian |
| Vulnerabilidad | Sorteo inicial, con PCs 2 y 3 forzadas vulnerables si existen | Todos vulnerables antes de aplicar el tratamiento de parcheo |
| Probabilidad de infección | 0,60 | 0,60 |
| Latencia | 1 tick | 1 tick |
| Demora de cifrado | 3 ticks | 20 ticks |
| Descubrimientos e intentos | 3 y 1 por origen y tick en la configuración predeterminada | 3 y 1 |
| Preferencia local | 0,8 | 0,8 |
| Defensa | La demo utiliza su configuración compatible | Desactivada en E0; los tratamientos la modifican |

Los estados explícitos de un escenario prevalecen sobre el sorteo de vulnerabilidad de la demo. La probabilidad inicial de vulnerabilidad no significa que un host cambie espontáneamente de vulnerable a seguro en cada tick.

Referencias: `RedSimpleMVP.__init__`, línea 34; `diseno_experimental.py`, funciones `referencia` y `catalogo`; `propagacion.py`, línea 9.

## 12. Cómo se garantiza la reproducibilidad

### 12.1 Aleatoriedad identificada por evento

La semilla identifica una realización. Los sorteos se calculan mediante una clave que incluye proceso y evento, en lugar de depender únicamente del orden de consumo de un generador global.

En `mvp_ransomworm.py`, función `sorteo`, línea 126:

```python
clave_json = json.dumps([self.VERSION_ALEATORIA, self.semilla, proceso, *clave],
                        ensure_ascii=True, separators=(",", ":"))
valor = int.from_bytes(hashlib.sha256(clave_json.encode()).digest()[:8], "big")
return (valor >> 11) / (1 << 53)
```

Para la misma versión, configuración, semilla y clave se obtiene el mismo valor entre 0 y 1. Esto facilita comparar tratamientos con semillas compartidas sin que agregar una observación cambie todos los sorteos posteriores. Si una intervención cambia la trayectoria, también pueden cambiar los eventos que efectivamente llegan a existir: compartir semilla no obliga a tener contactos idénticos.

### 12.2 Campañas, exportación e integridad

El ejecutor guarda configuración efectiva, eventos, historia, métricas y manifiestos con hashes. Reconstruye métricas desde los registros para comprobar coherencia con el motor. Las corridas completas pueden reutilizarse después de verificar su integridad; los errores e interrupciones quedan separados de los resultados válidos.

Las campañas científicas usan horizonte fijo e incluyen el estado inicial `t = 0`. No se interrumpen simplemente porque desaparezca el último emisor: pueden quedar restauraciones, bloqueos, tareas o acciones programadas pendientes. Una ejecución cortada antes del horizonte se identifica como parcial.

La GUI y la consola comparten materialización y exportación científica. La caché opcional del ejecutor acelera consultas de red; no almacena el resultado probabilístico de infectar. La GUI utiliza el camino sin esa optimización para admitir inspección y operación interactiva.

Referencias: `experimentos.py`, `materializar`, línea 104; `configuracion_efectiva`, línea 125; `exportar_modelo`, línea 170.

## 13. Qué experimentos se hicieron y qué indican

El catálogo del paso 9 contiene 33 configuraciones distintas, utilizadas en comparaciones de paciente inicial, parcheo, políticas, respuesta, medidas combinadas, aislamiento de switch y prioridades. Algunas configuraciones se reutilizan como control de varias comparaciones.

Se verificaron 990 corridas piloto y 1700 finales. El paso 10 agregó 440 corridas de sensibilidad; el análisis distingue esas 2140 corridas finales y de sensibilidad de los pilotos. También se incluyó un control SI de dos hosts con solución probabilística conocida.

En el contraste principal de 385 pares y 400 ticks, E4-d3-c1 frente a E0-ad, la respuesta produjo una reducción media de 20,96 puntos porcentuales en la fracción comprometida y un aumento de 48,52 puntos en la fracción de trabajo. Los intervalos y condiciones están en el [informe estadístico](evidencia/paso10/INFORME.md).

Estos resultados describen el comportamiento de los escenarios y supuestos elegidos. La sensibilidad muestra por qué importan probabilidad de infección, vulnerabilidad, latencia, presupuesto de contactos y respuesta. No equivalen a una estimación calibrada de eficacia sobre una empresa real.

La variación entre réplicas se resume con intervalos y contrastes emparejados. Los tiempos no observados antes del horizonte se tratan como censurados: terminar una corrida sin ver un evento no demuestra que ese evento nunca ocurriría.

Fuentes: [campaña del paso 9](CAMPANA_PASO9.md), [análisis del paso 10](ANALISIS_PASO10.md) y [resumen de resultados](RESULTADOS.md).

## 14. Cómo se conecta todo con la GUI

La interfaz no reproduce una segunda versión del contagio: crea y avanza `RedSimpleMVP`. Permite cargar los casos del catálogo, cambiar parámetros, reiniciar, pausar, avanzar de a un tick o completar un horizonte.

Las pestañas permiten ver la red, los atributos independientes del equipo, la defensa, las reglas, los eventos y los resultados guardados. El gráfico separa infección, cifrado, trabajo y disponibilidad para evitar interpretar un único color como diagnóstico completo. Los puertos y cortes de comunicación hacen visible el efecto de las intervenciones.

La exportación científica conserva el formato compartido con consola. Si se exporta antes de completar el horizonte solicitado, la configuración registra esa condición parcial.

Referencias: `gui_ransomworm.py`, `cargar_experimento`, línea 253; `step`, línea 338; `gui_paneles.py`, `exportar_cientifico`, línea 152. La [guía de la interfaz](GUI.md) describe su uso.

La evidencia de integración registra 156 pruebas aprobadas, arranque desde una carpeta externa y paridad de siete artefactos científicos entre GUI y CLI para el caso probado E7. Esa validación automatizada no incluye una revisión visual completa de escritorio. Registro: [validacion.json](evidencia/gui/validacion.json).

## 15. Cómo recorrer el proyecto para entenderlo

Este orden sigue una ejecución desde su configuración hasta sus resultados:

1. Leer `diseno_experimental.referencia` para reconocer el inventario, el paciente, los recursos, las tareas y los parámetros de base.
2. Seguir `topologia.crear_red_desde_escenario` para ver cómo el JSON se transforma en dispositivos y enlaces.
3. Revisar `modelo_agentes.ComputadoraAgent` para identificar qué conserva cada equipo.
4. Seguir `mvp_ransomworm.RedSimpleMVP.step` para entender el orden temporal.
5. Entrar a `propagacion.PropagacionVulnerabilidad.decidir` para estudiar descubrimientos e intentos.
6. Seguir `politicas_red.consultar_contacto` y `conectividad.consultar_red` para explicar por qué se permite o deniega cada contacto.
7. Revisar `ActividadEmpresarial.decidir` y `DefensorAgent.observar/atender` para vincular infección, daño y respuesta.
8. Terminar en `metricas.reconstruir`, `experimentos.exportar_modelo` y los informes de resultados.

Desde la raíz del repositorio se puede abrir la interfaz:

```powershell
.\.venv\Scripts\python.exe gui_ransomworm.py
```

También se puede observar la demostración por consola, sin defensa, durante seis ticks:

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --seed 42 --ticks 6 --sin-defensa
```

Para estudiar una empresa con el escenario de propagación:

```powershell
.\.venv\Scripts\python.exe mvp_ransomworm.py --escenario escenarios/empresa_propagacion.json --descubrimientos 3 --intentos 1 --preferencia-local 0.8 --ticks 10
```

Estos comandos sirven para explorar el motor; los resultados publicados proceden de las configuraciones efectivas de las campañas, no de asumir que cualquier demostración tiene los mismos parámetros.

## 16. Alcance y límites de lo construido

El modelo representa exposición de servicios, vulnerabilidad, contagio probabilístico, latencia, efectos de ransomware, permisos de datos, demanda de trabajo y una defensa con información incompleta y capacidad limitada. Permite explicar mecanismos y comparar tratamientos bajo condiciones controladas.

No modela sistemas operativos, exploits concretos, credenciales robadas, archivos cifrados reales, paquetes, ancho de banda, congestión, CPU ni colas de tráfico. La cola implementada es de **atención de alertas**, no de paquetes. Los servicios como `smb` son identificadores de acceso; no implementaciones de protocolos.

Tampoco se implementó aprendizaje adaptativo del paso 11. La comparación académica pendiente NetLogo/Mesa y la validación con datos reales no quedan resueltas por las campañas sintéticas o por la GUI.

La relación central que permite estudiar el proyecto es: **la topología y las políticas determinan los contactos posibles; el conocimiento y el presupuesto determinan cuáles se intentan; la vulnerabilidad y el sorteo determinan el compromiso; el tiempo, los permisos y la defensa determinan cuánto daño y cuánto trabajo perdido se acumulan.**
