"""Trabajo y datos sinteticos: ninguna operacion toca archivos reales."""
from copy import deepcopy
import json


def validar_actividad(config):
    equipos = {p['id']: p for p in config['equipos']}
    recursos = {}
    for r in config['actividad']['recursos']:
        if r['id'] in recursos or r['equipo'] not in equipos:
            raise ValueError('Recurso duplicado o propietario inexistente.')
        if not set(r['lectores'] + r['escritores']) <= set(equipos):
            raise ValueError('Permiso de datos refiere equipo inexistente.')
        recursos[r['id']] = r
    ids = set()
    for tarea in config['actividad']['tareas']:
        if not set(tarea.get('origenes', [])) <= set(equipos) or any(
                equipos[n]['rol'] != tarea['rol'] for n in tarea.get('origenes', [])):
            raise ValueError('Origen de tarea inexistente o incompatible con rol.')
        if tarea['id'] in ids:
            raise ValueError('Tarea duplicada.')
        ids.add(tarea['id'])
        if tarea['rol'] not in {p['rol'] for p in equipos.values()}:
            raise ValueError('Rol de tarea sin equipos.')
        for paso in tarea['dependencias']:
            if paso['destino'] not in equipos or paso['servicio'] not in config['catalogo_servicios']:
                raise ValueError('Dependencia o servicio inexistente.')
            recurso = paso.get('recurso')
            if recurso is not None and (recurso not in recursos or recursos[recurso]['equipo'] != paso['destino']):
                raise ValueError('Recurso incompatible con destino.')
            if paso['operacion'] != 'servicio' and recurso is None:
                raise ValueError('Lectura/escritura requiere recurso.')


class ActividadEmpresarial:
    def __init__(self, modelo, config):
        self.modelo = modelo
        self.config = deepcopy(config)
        self.recursos = {r['id']: {**deepcopy(r), 'danado': False, 'danado_alguna_vez': False}
                         for r in config['recursos']}
        for r in self.recursos.values():
            r['danado'] = r['danado_alguna_vez'] = modelo.equipos()[r['equipo']].cifrado
        self.generadas = self.completadas = 0
        self.comprometidos = set()
        self.sanos_aislados_ticks = self.sanos_indisponibles_ticks = 0

    def restaurar(self, equipo):
        for r in self.recursos.values():
            if r['equipo'] == equipo:
                r['danado'] = False

    def decidir(self, tick, foto):
        m = self.modelo
        # Todas las solicitudes se generan aunque su origen este fuera de servicio.
        if tick <= self.config['horizonte']:
            for tarea in self.config['tareas']:
                if (tick - 1) % tarea['periodo']:
                    continue
                for origen, pc in m.equipos().items():
                    if pc.rol != tarea['rol'] or origen not in tarea.get('origenes', m.equipos()):
                        continue
                    self.generadas += 1
                    motivo = 'completada'
                    for indice, paso in enumerate(tarea['dependencias']):
                        contacto = m.consultar_contacto(origen, paso['destino'], paso['servicio'])
                        if (origen != paso['destino'] and not pc.aislado and pc.disponible and not pc.cifrado
                                and m.G.nodes[origen].get('activo', True)):
                            m.eventos.append(dict(tick=tick, tipo='contacto_legitimo', origen=origen,
                                destino=paso['destino'], direccion=m.equipos()[paso['destino']].ip,
                                servicio=paso['servicio']))
                        if not contacto.permitido:
                            motivo = contacto.motivo
                            break
                        if 'recurso' in paso:
                            r = self.recursos[paso['recurso']]
                            permiso = 'escritores' if paso['operacion'] == 'escribir' else 'lectores'
                            if origen not in r[permiso]:
                                motivo = 'permiso_datos_denegado'
                                break
                            if r['danado']:
                                motivo = 'datos_danados'
                                break
                    exito = motivo == 'completada'
                    self.completadas += exito
                    m.eventos.append({'tick': tick, 'tipo': 'solicitud',
                                      'id': json.dumps([tick,tarea['id'],origen],separators=(',',':')),
                                      'tarea': tarea['id'],
                                      'rol': pc.rol, 'dependencias': deepcopy(tarea['dependencias']),
                                      'dependencia_fallida': None if exito else indice,
                                      'origen': origen, 'exito': exito, 'motivo': motivo})
        danos = {}
        for origen, estado in sorted(foto.items()):
            if estado.infeccion not in {'LATENTE', 'PROPAGANDO'}:
                continue
            if tick - estado.comprometido_en < m.equipos()[origen].tiempo_t:
                continue
            for rid, r in self.recursos.items():
                if r['danado']:
                    continue
                local = r['equipo'] == origen
                if local or (origen in r['escritores'] and m.consultar_contacto(
                        origen, r['equipo'], 'smb', contexto='ataque').permitido):
                    danos.setdefault(rid, (origen, local))
        return danos

    def aplicar(self, tick, danos):
        for rid, (origen, local) in sorted(danos.items()):
            self.recursos[rid]['danado'] = True
            self.recursos[rid]['danado_alguna_vez'] = True
            self.modelo.eventos.append({'tick': tick, 'tipo': 'dano_datos', 'recurso': rid,
                                        'origen': origen, 'local': local})

    def observar(self):
        for nombre, pc in self.modelo.equipos().items():
            if pc.comprometido_en is not None:
                self.comprometidos.add(nombre)
            if self.modelo.tick and not pc.tiene_infeccion:
                self.sanos_aislados_ticks += pc.aislado
                self.sanos_indisponibles_ticks += not pc.disponible
        return self.instantanea()

    def instantanea(self):
        afectados = [r for r in self.recursos.values() if r['danado_alguna_vez']]
        return {'recursos': deepcopy(self.recursos), 'metricas': {
            'comprometidos_acumulados': len(self.comprometidos),
            'fraccion_comprometida': len(self.comprometidos) / self.modelo.num_nodos,
            'solicitudes_generadas': self.generadas, 'solicitudes_completadas': self.completadas,
            'fraccion_trabajo': self.completadas / self.generadas if self.generadas else None,
            'unidades_danadas_acumuladas': sum(r['unidades'] for r in afectados),
            'dano_ponderado_acumulado': sum(r['unidades'] * r['criticidad'] for r in afectados),
            'unidades_danadas_actuales': sum(r['unidades'] for r in self.recursos.values() if r['danado']),
            'sanos_aislados_ticks': self.sanos_aislados_ticks,
            'sanos_indisponibles_ticks': self.sanos_indisponibles_ticks}}
