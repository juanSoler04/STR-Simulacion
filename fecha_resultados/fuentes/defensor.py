"""Agente defensivo con memoria propia; consume solo telemetria de contactos."""
from copy import deepcopy
from math import ceil


def configuracion_defensa():
    return dict(activo=True, horizonte=20, cobertura=1.0, prob_observacion=.2,
                falsas_alertas=0.0, ventana=3, umbral=1, capacidad=1,
                prioridad='fifo', respuesta='pc', espera=3, s1=False, umbral_switch=3,
                intervenciones=[dict(tipo=t, demora=1, duracion=d)
                                for t, d in [('pc', 3), ('puerto', 2), ('segmento', 4), ('switch', 3)]],
                limpiar=False, demora_limpieza=1, restaurar=False, demora_restauracion=2,
                parchear=False, parcheo_inicial=0.0, prioridad_parcheo='aleatoria', campanas=[], criticidades=[])


def validar_defensa(config):
    d = config['defensa']
    equipos = {p['id'] for p in config['equipos']}
    if {i['tipo'] for i in d['intervenciones']} != {'pc', 'puerto', 'segmento', 'switch'} or len(d['intervenciones']) != 4:
        raise ValueError('Deben declararse cuatro intervenciones distintas.')
    ids = [c['equipo'] for c in d['criticidades']]
    if len(ids) != len(set(ids)) or not set(ids) <= equipos:
        raise ValueError('Criticidades duplicadas o equipos inexistentes.')
    ids = [c['id'] for c in d['campanas']]
    if len(ids) != len(set(ids)):
        raise ValueError('Campanas duplicadas.')


def proyectar_contactos(eventos):
    """Frontera de observacion: omite contexto, resultado e infeccion verdadera."""
    return [dict(tick=e['tick'], origen=e['origen'],
                 destino=e.get('direccion', e.get('destino')), servicio=e['servicio'])
            for e in eventos if e['tipo'] in {'intento', 'descubrimiento', 'contacto_legitimo'}]


class DefensorAgent:
    """Agente agendado explicitamente por las fases, separado de los endpoints Mesa."""
    def __init__(self, modelo, config):
        self.modelo, self.config = modelo, deepcopy(config)
        self.memoria, self.alertas, self.cola, self.bloqueos = [], [], [], []
        self.atenciones_por_tick = {}
        self.proxima_alerta = {}
        self.manuales = {n: p.aislado for n, p in modelo.equipos().items()}
        self.intervenciones = {i['tipo']: i for i in config['intervenciones']}
        self.cubiertos = sorted(modelo.equipos(), key=lambda n: (modelo.sorteo('cobertura_detector', n), n))
        self.cubiertos = set(self.cubiertos[:ceil(config['cobertura'] * modelo.num_nodos)])
        self.criticidad = {n: 1 for n in modelo.equipos()}
        self.criticidad.update({r['equipo']: r['criticidad'] for r in config['criticidades']})
        # Grado dirigido de contactos de servicio permitidos, congelado antes de intervenir.
        self.conectividad = {n: 0 for n in modelo.equipos()}
        for a in modelo.equipos():
            for b, pc in modelo.equipos().items():
                if a != b and any(modelo.consultar_contacto(a, b, s).permitido for s in sorted(pc.servicios)):
                    self.conectividad[a] += 1
                    self.conectividad[b] += 1
        self.orden_parcheo = sorted(modelo.equipos(), key=lambda n: (modelo.sorteo('orden_parcheo', n), n))
        # Se excluyen solo los pacientes iniciales declarados, no infecciones futuras ocultas.
        self.orden_parcheo = [n for n in self.orden_parcheo
                              if modelo.equipos()[n].comprometido_en is None]
        if config['prioridad_parcheo'] != 'aleatoria':
            self.orden_parcheo.sort(key=lambda n: -{'criticidad': self.criticidad[n],
                'conectividad': self.conectividad[n],
                'combinada': self.criticidad[n]*(1+self.conectividad[n])}[config['prioridad_parcheo']])
        if config['activo'] or config['parcheo_inicial'] > 0:
            self._parchear(0, config['parcheo_inicial'], 'inicial')

    def _parchear(self, tick, cobertura, campana):
        elegidos = self.orden_parcheo[:ceil(cobertura * len(self.orden_parcheo))]
        for n in elegidos:
            self.modelo.actualizar_so(n, tick)
        self.modelo.eventos.append(dict(tick=tick, tipo='campana_parcheo', campana=campana,
            cobertura=cobertura, elegibles=len(self.orden_parcheo), equipos=list(elegidos),
            cobertura_realizada=len(elegidos)/len(self.orden_parcheo) if self.orden_parcheo else None))

    def switch_de(self, equipo):
        return next((n for n in sorted(self.modelo.G.neighbors(equipo))
                     if self.modelo.G.nodes[n]['tipo'] == 'switch'), None)

    def antes_tick(self, tick):
        for b in self.bloqueos:
            if b['fin'] == tick:
                self.modelo.eventos.append({**b, 'tick': tick, 'tipo': 'fin_intervencion',
                                            'intervencion': b['tipo']})
            if b['inicio'] == tick:
                self.modelo.eventos.append({**b, 'tick': tick, 'tipo': 'inicio_intervencion',
                                            'intervencion': b['tipo']})
        self.bloqueos = [b for b in self.bloqueos if b['fin'] > tick]
        for n, pc in self.modelo.equipos().items():
            pc.aislado = self.manuales[n] or any(b['tipo'] == 'pc' and b['objetivo'] == n
                and b['inicio'] <= tick for b in self.bloqueos)
        for c in self.config['campanas']:
            if c['tick'] == tick:
                self._parchear(tick, c['cobertura'], c['id'])

    def red_efectiva(self):
        g = self.modelo.G.copy()
        for b in self.bloqueos:
            if not b['inicio'] <= self.modelo.tick_efectivo < b['fin']:
                continue
            objetivo = b['objetivo']
            if b['tipo'] == 'switch':
                g.nodes[objetivo]['activo'] = False
            elif b['tipo'] == 'puerto':
                sw = self.switch_de(objetivo)
                if sw is not None: g.edges[objetivo, sw]['activo'] = False
            elif b['tipo'] == 'segmento':
                for n, pc in self.modelo.equipos().items():
                    if pc.vlan == objetivo: g.nodes[n]['activo'] = False
        return g

    def afectados(self, bloqueo):
        tipo, objetivo = bloqueo['tipo'], bloqueo['objetivo']
        if tipo in {'pc', 'puerto'}:
            return [objetivo]
        return [n for n, p in self.modelo.equipos().items()
                if (p.vlan == objetivo if tipo == 'segmento' else self.switch_de(n) == objetivo)]

    def _alertar(self, tick, tipo, objetivo, origen, causa):
        clave = (tipo, objetivo)
        if tick < self.proxima_alerta.get(clave, 0) or any(
                a['tipo_respuesta'] == tipo and a['objetivo'] == objetivo for a in self.cola):
            return
        if tipo == 'puerto' and self.switch_de(origen) is None:
            return
        a = dict(id=len(self.alertas) + 1, tick=tick, origen=origen, objetivo=objetivo,
                 tipo_respuesta=tipo, causa=causa,
                 elegible=tick + self.intervenciones[tipo]['demora'] - 1)
        self.alertas.append(deepcopy(a)); self.cola.append(a)
        self.modelo.eventos.append(dict(tipo='alerta', **a))

    def observar(self, tick, contactos):
        c, m = self.config, self.modelo
        self.memoria = [e for e in self.memoria if e['tick'] > tick - c['ventana']]
        if not c['activo'] or tick > c['horizonte']:
            return
        for e in contactos:
            if e['origen'] in self.cubiertos and m.sorteo('observacion_detector', tick,
                    e['origen'], e['destino'], e['servicio']) < c['prob_observacion']:
                self.memoria.append({k: e[k] for k in ('tick', 'origen', 'destino', 'servicio')})
        for n in sorted(self.cubiertos):
            destinos = {e['destino'] for e in self.memoria if e['origen'] == n}
            ruido = m.sorteo('ruido_detector', tick, n) < c['falsas_alertas']
            if len(destinos) >= c['umbral'] or ruido:
                tipo = c['respuesta']
                objetivo = m.equipos()[n].vlan if tipo == 'segmento' else self.switch_de(n) if tipo == 'switch' else n
                if objetivo is not None:
                    self._alertar(tick, tipo, objetivo, n, 'umbral' if len(destinos) >= c['umbral'] else 'ruido')
        if c['s1']:
            for sw in sorted(m.switches):
                eventos = [e for e in self.memoria if self.switch_de(e['origen']) == sw]
                if len({e['destino'] for e in eventos}) >= c['umbral_switch']:
                    self._alertar(tick, 'switch', sw, min(e['origen'] for e in eventos), 'umbral_switch')

    def _orden(self, a):
        n = a['origen']; p = self.config['prioridad']
        score = {'fifo': 0, 'criticidad': self.criticidad[n], 'conectividad': self.conectividad[n],
                 'combinada': self.criticidad[n] * (1 + self.conectividad[n])}[p]
        return (-score, a['tick'], a['id'])

    def atender(self, tick):
        elegibles = sorted((a for a in self.cola if a['elegible'] <= tick), key=self._orden)
        restante = max(0, self.config['capacidad'] - self.atenciones_por_tick.get(tick, 0))
        for a in elegibles[:restante]:
            self.atenciones_por_tick[tick] = self.atenciones_por_tick.get(tick, 0) + 1
            self.cola.remove(a)
            tipo, objetivo = a['tipo_respuesta'], a['objetivo']
            inicio = tick + 1  # decisiones al cierre; efecto en la siguiente foto
            fin = inicio + self.intervenciones[tipo]['duracion']
            b = dict(tipo=tipo, objetivo=objetivo, inicio=inicio, fin=fin, alerta=a['id'])
            self.bloqueos.append(b)
            self.proxima_alerta[tipo, objetivo] = fin + self.config['espera']
            self.modelo.eventos.append(dict(tick=tick, tipo='atencion', **a_as_evento(a),
                inicio=inicio, fin=fin, espera_cola=tick-a['elegible']))
            for accion, demora in [('limpiar', self.config['demora_limpieza']),
                                   ('restaurar', self.config['demora_restauracion']), ('parchear', 0)]:
                if self.config[accion]:
                    self.modelo.programar(inicio + demora, accion, a['origen'])

    @property
    def pendiente(self):
        return bool(self.cola or self.bloqueos or
            any(c['tick'] > self.modelo.tick for c in self.config['campanas']) or
            (self.config['activo'] and self.config['falsas_alertas'] > 0 and
             self.modelo.tick < self.config['horizonte']))

    def instantanea(self):
        return deepcopy(dict(config=self.config, cubiertos=sorted(self.cubiertos),
            criticidad=self.criticidad, conectividad=self.conectividad,
            orden_parcheo=self.orden_parcheo, memoria=self.memoria, alertas=self.alertas,
            cola=self.cola, bloqueos=self.bloqueos,
            atenciones_por_tick=[dict(tick=t, cantidad=n)
                                 for t, n in sorted(self.atenciones_por_tick.items())]))


def a_as_evento(a):
    return {k: v for k, v in a.items() if k != 'tick'}


def defensa_desactivada(config):
    c=deepcopy(config)
    c.update(activo=False,s1=False,cobertura=0,capacidad=0,prob_observacion=0,
             falsas_alertas=0,limpiar=False,restaurar=False,parchear=False,
             parcheo_inicial=0,campanas=[])
    return c


class DefensaDeshabilitada:
    """Adaptador pasivo para conservar artefactos; nunca ejecuta defensa."""
    def __init__(self,modelo,config):
        self.modelo=modelo
        self.config=defensa_desactivada(config)
        self.memoria,self.alertas,self.cola,self.bloqueos=[],[],[],[]
        self.atenciones_por_tick={}
        self.manuales={n:p.aislado for n,p in modelo.equipos().items()}
        self.cubiertos=set()
        self.criticidad={n:1 for n in modelo.equipos()}
        self.conectividad={n:0 for n in modelo.equipos()}
        self.orden_parcheo=[]

    def antes_tick(self,tick):pass
    def observar(self,tick,contactos):pass
    def atender(self,tick):pass
    def red_efectiva(self):return self.modelo.G.copy()
    def switch_de(self,equipo):
        return next((n for n in sorted(self.modelo.G.neighbors(equipo))
                     if self.modelo.G.nodes[n]['tipo']=='switch'),None)
    def instantanea(self):
        return deepcopy(dict(config=self.config,cubiertos=[],criticidad=self.criticidad,
            conectividad=self.conectividad,orden_parcheo=[],memoria=[],alertas=[],
            cola=[],bloqueos=[],atenciones_por_tick=[]))
    @property
    def pendiente(self):return False
