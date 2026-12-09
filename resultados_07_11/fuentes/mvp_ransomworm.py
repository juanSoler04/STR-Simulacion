"""Motor sincronico v11: descubrimiento, aplicación desactualizada y sin antivirus."""
from copy import deepcopy
from dataclasses import asdict, dataclass
import hashlib
import json
import math
import secrets
import mesa
from topologia import escenario_sencillo, crear_red_desde_escenario
from escenarios_red import leer_escenario
from conectividad import consultar_red
from politicas_red import consultar_contacto, politica_perfil, PERFILES
from propagacion import PropagacionVulnerabilidad, configuracion_predeterminada
from actividad_empresarial import ActividadEmpresarial
from defensor import DefensaDeshabilitada, defensa_desactivada
from actualizaciones import configurar_actualizaciones


@dataclass(frozen=True)
class EstadoPC:
    infeccion: str
    vulnerable: bool
    aislado: bool
    disponible: bool
    cifrado: bool
    comprometido_en: int | None
    version_so: int
    actualizacion_automatica: bool


class RedSimpleMVP(mesa.Model):
    VERSION = 12
    VERSION_ALEATORIA = 2
    ACCIONES = {"vulnerabilidad", "parchear", "aislar", "reconectar",
                "limpiar", "restaurar", "disponibilidad", "actualizar", "actualizacion_automatica"}

    def __init__(self, seed=42, num_nodos=5, prob_vulnerabilidad=0.40,
                 prob_infeccion=0.60, prob_defensa_it=None, tiempo_t=3,
                 latencia=1, propaga_cifrado=False, estado_inicial=None, escenario=None, perfil=None,
                 propagacion=None, defensa=None, optimizar_red=False, proporcion_desactualizadas=None,
                 prob_vulnerabilidad_so=0.02, prob_actualizacion=0.5,
                 proporcion_actualizacion_automatica=0.5):
        self.proporcion_desactualizadas=proporcion_desactualizadas
        self.optimizar_red = optimizar_red
        self._redes_cache = {}
        sobrescribir_detector = prob_defensa_it is not None
        if prob_defensa_it is None:
            prob_defensa_it = .20
        config_escenario = leer_escenario(escenario) if escenario is not None else None
        if config_escenario is not None:
            if estado_inicial is not None:
                raise ValueError("El escenario ya define sus estados iniciales.")
            num_nodos = len(config_escenario['equipos'])
        if isinstance(num_nodos, bool) or not isinstance(num_nodos, int) or not 2 <= num_nodos <= 100:
            raise ValueError("La cantidad de equipos debe estar entre 2 y 100.")
        config_red = config_escenario if config_escenario is not None else leer_escenario(escenario_sencillo(num_nodos))
        if perfil is not None:
            config_red['politica'] = politica_perfil(perfil)
            config_red = leer_escenario(config_red)
        if propagacion is not None:
            if not isinstance(propagacion, dict):
                raise ValueError('propagacion debe ser un diccionario de configuracion.')
            config_red['propagacion'].update(deepcopy(propagacion))
            config_red = leer_escenario(config_red)
        if defensa is not None:
            if not isinstance(defensa, dict):
                raise ValueError('defensa debe ser un diccionario.')
            config_red['defensa'].update(deepcopy(defensa))
            config_red = leer_escenario(config_red)
        elif sobrescribir_detector:
            config_red['defensa']['prob_observacion'] = prob_defensa_it
            config_red['defensa']['activo'] = bool(prob_defensa_it)
            config_red = leer_escenario(config_red)
        # Migrar escenarios antiguos: nunca precargar PCs ni omitir descubrimiento.
        config_red['propagacion']['conocimiento_inicial'] = []
        if config_red['propagacion']['presupuesto_descubrimiento'] == 0:
            config_red['propagacion']['presupuesto_descubrimiento'] = 3
        if not config_red['propagacion']['redes_descubrimiento']:
            config_red['propagacion']['redes_descubrimiento'] = configuracion_predeterminada(config_red)['redes_descubrimiento']
        config_red = leer_escenario(config_red)
        config_red['defensa']=defensa_desactivada(config_red['defensa'])
        if proporcion_desactualizadas is not None:
            config_red=configurar_actualizaciones(config_red,proporcion_desactualizadas)
        for p in (prob_vulnerabilidad, prob_infeccion, prob_defensa_it,
                  prob_vulnerabilidad_so, prob_actualizacion, proporcion_actualizacion_automatica):
            if isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1:
                raise ValueError("Las probabilidades deben estar entre 0 y 1.")
        for valor in (tiempo_t, latencia):
            if isinstance(valor, bool) or not isinstance(valor, int) or valor < 1:
                raise ValueError("Latencia y demora de cifrado deben ser enteros positivos.")
        if seed is None:
            seed = secrets.randbits(64)
        if isinstance(seed, bool) or not isinstance(seed, int):
            raise ValueError("La semilla debe ser un entero o None.")
        if not isinstance(propaga_cifrado, bool):
            raise ValueError("propaga_cifrado debe ser booleano.")
        super().__init__(rng=seed)
        self.semilla = seed
        self.versiones_so = {1: {"worm": True}, 2: {"worm": False}}
        self.ultima_version_so = 2
        self.lanzamiento_so_en = None
        self.prob_vulnerabilidad_so = prob_vulnerabilidad_so
        self.prob_actualizacion = prob_actualizacion
        self.proporcion_actualizacion_automatica = proporcion_actualizacion_automatica
        self.tick = 0
        self.tick_efectivo = 0
        self.num_nodos = num_nodos
        self.prob_vulnerabilidad = prob_vulnerabilidad
        self.prob_infeccion = prob_infeccion
        self.prob_defensa_it = 0
        self.latencia = latencia
        self.propaga_cifrado = propaga_cifrado
        self.eventos = []
        self.programados = []
        self.historia = []
        self.auditoria_defensa = dict(alertas_verdaderas=0, alertas_falsas=0,
            sanos_afectados_ticks=0, intervencion_ticks={t: 0 for t in ('pc', 'puerto', 'segmento', 'switch')},
            detecciones=[])
        self.detectados = set()
        self.G, self.grid, self.switches, self.routers = crear_red_desde_escenario(
            self, config_red, tiempo_t=tiempo_t)
        self.catalogo_servicios = frozenset(config_red['catalogo_servicios'])
        self.politica = deepcopy(config_red['politica'])
        pcs = self.equipos()
        if config_escenario is not None or proporcion_desactualizadas is not None:
            estado_inicial = {p['id']: p['estado'] for p in config_red['equipos']}
        else:
            for nombre, pc in pcs.items():
                pc.version_so = 1 if self.sorteo("inicializacion", nombre) < prob_vulnerabilidad else 2
            pcs["computadora1"].infeccion = "PROPAGANDO"
            pcs["computadora1"].comprometido_en = 0
            for nombre in ("computadora2", "computadora3"):
                if nombre in pcs:
                    pcs[nombre].version_so = 1
        if estado_inicial is not None:
            self._configurar_inicial(estado_inicial)
        # Cantidad exacta; orden reproducible, anidado entre tasas y comun a topologias.
        cantidad_auto = math.floor(len(pcs) * proporcion_actualizacion_automatica + .5)
        orden_auto = sorted(pcs, key=lambda n: (self.sorteo("actualizacion_automatica", n), n))
        automaticas = set(orden_auto[:cantidad_auto])
        for nombre, pc in pcs.items():
            pc.actualizacion_automatica = nombre in automaticas
        self.propagador = PropagacionVulnerabilidad(self, config_red['propagacion'])
        self.actividad = ActividadEmpresarial(self, config_red['actividad'])
        if self.optimizar_red:
            self._equipos_fijos = self.equipos()
        self.defensor = DefensaDeshabilitada(self, config_red['defensa'])
        self._registrar()

    def equipos(self):
        if hasattr(self, '_equipos_fijos'):
            return self._equipos_fijos.copy()
        return {a.pos: a for a in sorted(self.agents, key=lambda a: str(a.pos))}

    def sorteo(self, proceso, *clave):
        """Fuentes por proceso y evento, independientes del orden de consumo."""
        clave_json = json.dumps([self.VERSION_ALEATORIA, self.semilla, proceso, *clave],
                                ensure_ascii=True, separators=(",", ":"))
        valor = int.from_bytes(hashlib.sha256(clave_json.encode()).digest()[:8], "big")
        return (valor >> 11) / (1 << 53)

    def _configurar_inicial(self, configuracion):
        pcs = self.equipos()
        if not isinstance(configuracion, dict) or set(configuracion) != set(pcs):
            raise ValueError("estado_inicial debe configurar exactamente todos los endpoints.")
        for nombre, datos in configuracion.items():
            permitidos = {"infeccion", "vulnerable", "aislado", "disponible", "cifrado"}
            if not isinstance(datos, dict) or set(datos) - permitidos:
                raise ValueError("Atributos iniciales desconocidos.")
            infeccion = datos.get("infeccion", "LIMPIO")
            if infeccion not in {"LIMPIO", "LATENTE", "PROPAGANDO", "ELIMINADO"}:
                raise ValueError("Estado de infeccion invalido.")
            for clave in permitidos - {"infeccion"}:
                if clave in datos and not isinstance(datos[clave], bool):
                    raise ValueError("Los atributos iniciales deben ser booleanos.")
            pc = pcs[nombre]
            pc.infeccion = infeccion
            pc.version_so = 1 if datos.get("vulnerable", False) else 2
            pc.aislado = datos.get("aislado", False)
            pc.disponible = datos.get("disponible", True)
            pc.cifrado = datos.get("cifrado", False)
            pc.comprometido_en = 0 if pc.tiene_infeccion else None
            pc.eliminado_en = 0 if infeccion == "ELIMINADO" else None

    def programar(self, tick, accion, equipo, valor=None):
        if isinstance(tick, bool) or not isinstance(tick, int) or tick <= self.tick:
            raise ValueError("El evento debe programarse para un tick futuro entero.")
        if accion not in self.ACCIONES or equipo not in self.equipos():
            raise ValueError("Accion o equipo invalido.")
        if accion in {"vulnerabilidad", "disponibilidad", "actualizacion_automatica"}:
            if not isinstance(valor, bool):
                raise ValueError("La accion requiere un valor booleano.")
        elif valor is not None:
            raise ValueError("La accion no admite valor.")
        self.programados.append({"tick": tick, "accion": accion,
                                 "equipo": equipo, "valor": valor})

    def _aplicar_eventos(self, tick):
        pendientes = self.programados
        self.programados = []
        pcs = self.equipos()
        # Empates: orden explicito de insercion; ultima escritura prevalece.
        for evento in pendientes:
            if evento["tick"] != tick:
                self.programados.append(evento)
                continue
            pc = pcs[evento["equipo"]]
            accion = evento["accion"]
            if accion == "vulnerabilidad":
                pc.vulnerabilidades["worm"] = evento["valor"]
            elif accion in {"parchear", "actualizar"}:
                self.actualizar_so(evento["equipo"], tick)
            elif accion == "actualizacion_automatica":
                pc.actualizacion_automatica = evento["valor"]
            elif accion in {"aislar", "reconectar"}:
                self.defensor.manuales[evento["equipo"]] = accion == "aislar"
                pc.aislado = accion == "aislar"
            elif accion == "limpiar":
                pc.infeccion = "ELIMINADO"
                pc.eliminado_en = tick
                self.propagador.reiniciar(evento['equipo'])
            elif accion == "restaurar":
                pc.cifrado = False
                pc.disponible = True
                self.actividad.restaurar(evento["equipo"])
            elif accion == "disponibilidad":
                pc.disponible = evento["valor"]
            self.eventos.append({**evento, "tipo": "programado"})

    def computadoras_alcanzables(self, origen):
        """Conexion de red completa, con VLAN, rutas, permisos y retorno."""
        return [pc for nombre, pc in self.equipos().items()
                if self.consultar_red(origen, nombre).permitido]

    def consultar_red(self, origen, destino):
        if self.optimizar_red and hasattr(self, 'defensor'):
            bloqueos = tuple(sorted((b['tipo'], str(b['objetivo'])) for b in self.defensor.bloqueos
                if b['inicio'] <= self.tick_efectivo < b['fin']))
            if bloqueos not in self._redes_cache:
                self._redes_cache[bloqueos] = (self.defensor.red_efectiva(), {})
            grafo, cache = self._redes_cache[bloqueos]
            clave = (origen, destino)
            if clave not in cache: cache[clave] = consultar_red(grafo, origen, destino)
            return cache[clave]
        grafo = self.defensor.red_efectiva() if hasattr(self, 'defensor') else self.G
        return consultar_red(grafo, origen, destino)

    def consultar_contacto(self, origen, destino, servicio, contexto='legitimo'):
        return consultar_contacto(self, origen, destino, servicio, contexto)

    def evaluar_solicitud(self, origen, destino, servicio):
        """Entrada legitima explicita; registra acceso, no exito de un trabajo empresarial."""
        resultado = self.consultar_contacto(origen, destino, servicio, contexto='legitimo')
        self.eventos.append({'tick': self.tick, 'tipo': 'evaluacion_solicitud', **asdict(resultado)})
        return resultado

    def instantanea(self):
        return {nombre: EstadoPC(pc.infeccion, pc.vulnerabilidades.get("worm", False),
                                pc.aislado, pc.disponible, pc.cifrado, pc.comprometido_en,
                                pc.version_so, pc.actualizacion_automatica)
                for nombre, pc in self.equipos().items()}

    def _puede_emitir(self, estado):
        return (estado.infeccion == "PROPAGANDO" and not estado.aislado
                and estado.disponible
                and (not estado.cifrado or self.propaga_cifrado))

    def actualizar_so(self, equipo, tick=None):
        pc = self.equipos()[equipo]
        anterior = pc.version_so
        pc.version_so = self.ultima_version_so
        if anterior != pc.version_so:
            self.eventos.append(dict(tick=self.tick if tick is None else tick,
                tipo='actualizacion_so', equipo=equipo, anterior=anterior, version_so=pc.version_so))

    def _avanzar_sistemas_operativos(self, tick):
        if self.lanzamiento_so_en == tick:
            self.ultima_version_so += 1
            self.versiones_so[self.ultima_version_so] = {"worm": False}
            self.lanzamiento_so_en = None
            self.eventos.append(dict(tick=tick, tipo='nueva_version_so', version_so=self.ultima_version_so))
        elif not self.versiones_so[self.ultima_version_so]['worm']:
            if self.sorteo('vulnerabilidad_so', tick, self.ultima_version_so) < self.prob_vulnerabilidad_so:
                self.versiones_so[self.ultima_version_so]['worm'] = True
                self.eventos.append(dict(tick=tick, tipo='vulnerabilidad_so', version_so=self.ultima_version_so))
        if self.versiones_so[self.ultima_version_so]['worm'] and self.lanzamiento_so_en is None:
            demora = 1 + int(self.sorteo('lanzamiento_so', tick, self.ultima_version_so) * 5)
            self.lanzamiento_so_en = tick + demora
        for nombre, pc in self.equipos().items():
            if (pc.actualizacion_automatica and pc.disponible and not pc.cifrado
                    and not pc.aislado and pc.version_so < self.ultima_version_so
                    and self.sorteo('actualizar_so', tick, nombre) < self.prob_actualizacion):
                self.actualizar_so(nombre, tick)

    def step(self):
        t = self.tick + 1
        # 1. Acciones conocidas antes del tick. 2. Foto efectiva inmutable.
        self.tick_efectivo = t
        self._aplicar_eventos(t)
        self._avanzar_sistemas_operativos(t)
        inicio_eventos = len(self.eventos)
        foto = self.instantanea()
        pcs = self.equipos()
        # 3. Politica fija sobre memoria local, sin elegir por vulnerabilidades.
        compromisos, nuevos, eventos = self.propagador.decidir(t, foto)
        self.eventos.extend(eventos)
        danos = self.actividad.decidir(t, foto)
        # Evaluador separado: la verdad de infeccion nunca vuelve al detector.
        for evento in self.eventos[inicio_eventos:]:
            if evento['tipo'] == 'alerta':
                estado = foto[evento['origen']]
                verdadera = estado.infeccion in {'LATENTE', 'PROPAGANDO'}
                clave = 'alertas_verdaderas' if verdadera else 'alertas_falsas'
                self.auditoria_defensa[clave] += 1
                if verdadera and evento['origen'] not in self.detectados:
                    self.detectados.add(evento['origen'])
                    self.auditoria_defensa['detecciones'].append(dict(equipo=evento['origen'],
                        tick=t, demora=t-estado.comprometido_en))
        afectados = set()
        for bloqueo in self.defensor.bloqueos:
            if bloqueo['inicio'] <= t < bloqueo['fin']:
                self.auditoria_defensa['intervencion_ticks'][bloqueo['tipo']] += 1
                afectados.update(self.defensor.afectados(bloqueo))
        self.auditoria_defensa['sanos_afectados_ticks'] += sum(
            foto[n].infeccion not in {'LATENTE', 'PROPAGANDO'} for n in afectados)
        # 4. Resolucion: progresion local, nuevos compromisos, respuestas futuras.
        for nombre, estado in sorted(foto.items()):
            pc = pcs[nombre]
            if estado.infeccion in {"LATENTE", "PROPAGANDO"}:
                edad = t - estado.comprometido_en
                if estado.infeccion == "LATENTE" and edad >= self.latencia:
                    pc.infeccion = "PROPAGANDO"
                    self.eventos.append({"tick": t, "tipo": "fin_latencia", "equipo": nombre})
                if not estado.cifrado and edad >= pc.tiempo_t:
                    pc.cifrado = True
                    self.eventos.append({"tick": t, "tipo": "cifrado", "equipo": nombre})
            if nombre in compromisos:
                pc.infeccion = "LATENTE"
                pc.comprometido_en = t
                pc.eliminado_en = None
                self.propagador.reiniciar(nombre)
                self.eventos.append({"tick": t, "tipo": "compromiso", "equipo": nombre})
        self.propagador.aplicar_conocimientos(nuevos)
        self.actividad.aplicar(t, danos)
        self.tick = t
        # 5. Observacion al cierre; no consume sorteos.
        self._registrar()

    def _registrar(self):
        self.historia.append({"tick": self.tick, "sistemas_operativos": {
            "versiones": deepcopy(self.versiones_so), "ultima_version": self.ultima_version_so,
            "lanzamiento_en": self.lanzamiento_so_en}, "equipos": {
            nombre: asdict(estado) for nombre, estado in self.instantanea().items()},
            'conocimiento': self.propagador.instantanea(),
            'actividad': self.actividad.observar(),
            'defensa': self.defensor.instantanea(),
            'auditoria_defensa': {**deepcopy(self.auditoria_defensa),
                'comprometidos_sin_alerta': len(self.actividad.comprometidos - self.detectados)}})

    @property
    def hay_actividad_pendiente(self):
        if self.lanzamiento_so_en is not None or self.prob_vulnerabilidad_so > 0:
            return True
        if self.prob_actualizacion > 0 and any(
                p.actualizacion_automatica and p.disponible and not p.cifrado and not p.aislado
                and p.version_so < self.ultima_version_so for p in self.equipos().values()):
            return True
        if self.defensor.pendiente or self.programados or self.tick < self.actividad.config["horizonte"]:
            return True
        for nombre, estado in self.instantanea().items():
            if estado.infeccion in {"LATENTE", "PROPAGANDO"}:
                if estado.infeccion == 'LATENTE' or not estado.cifrado:
                    return True
                if (self._puede_emitir(estado) and self.G.nodes[nombre].get('activo', True)
                        and self.propagador.hay_acciones(nombre)):
                    return True
        return False


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--escenario', help='Archivo JSON de escenario v1 a v6')
    parser.add_argument('--perfil', choices=PERFILES, help='Reemplaza la tabla global de reglas')
    parser.add_argument('--consultar', nargs=3, metavar=('ORIGEN', 'DESTINO', 'SERVICIO'),
                        help='Consulta una solicitud legitima en t=0, sin avanzar el modelo')
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--ticks', type=int, default=10)
    parser.add_argument('--descubrimientos', type=int, help='Presupuesto de consultas por origen/tick')
    parser.add_argument('--intentos', type=int, help='Presupuesto de intentos por origen/tick')
    parser.add_argument('--preferencia-local', type=float, help='Probabilidad de elegir la clase local')
    parser.add_argument('--prob-vulnerabilidad-so', type=float, default=.02)
    parser.add_argument('--prob-actualizacion', type=float, default=.5)
    parser.add_argument('--proporcion-actualizacion-automatica', type=float, default=.5)
    parser.add_argument('--sin-defensa', action='store_true')
    parser.add_argument('--prioridad-defensa', choices=('fifo', 'criticidad', 'conectividad', 'combinada'))
    parser.add_argument('--capacidad-defensa', type=int)
    args = parser.parse_args()
    if args.ticks < 0:
        parser.error('--ticks debe ser no negativo')
    cambios = {k: v for k, v in [('presupuesto_descubrimiento', args.descubrimientos),
                                ('presupuesto_intentos', args.intentos),
                                ('preferencia_local', args.preferencia_local)] if v is not None}
    modelo = RedSimpleMVP(seed=args.seed, escenario=args.escenario, perfil=args.perfil,
                         prob_vulnerabilidad_so=args.prob_vulnerabilidad_so,
                         prob_actualizacion=args.prob_actualizacion,
                         proporcion_actualizacion_automatica=args.proporcion_actualizacion_automatica,
                         propagacion=cambios or None, defensa={k: v for k, v in [
                             ('activo', False if args.sin_defensa else None),
                             ('prioridad', args.prioridad_defensa),
                             ('capacidad', args.capacidad_defensa)] if v is not None} or None)
    if args.consultar:
        print(json.dumps(asdict(modelo.consultar_contacto(*args.consultar)), ensure_ascii=False, indent=2))
    else:
        for tick in range(args.ticks + 1):
            print(f"Tick {tick:2d} -> " + " | ".join(
                f"{a.pos}: {a.infeccion}, vulnerable={a.vulnerabilidades['worm']}, "
                f"aislado={a.aislado}, disponible={a.disponible}, cifrado={a.cifrado}"
                for a in modelo.agents))
            if tick < args.ticks:
                modelo.step()
