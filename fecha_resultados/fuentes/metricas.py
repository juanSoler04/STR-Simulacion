"""Reconstruccion independiente desde eventos y estados de cierre, incluido t=0."""
from collections import Counter, defaultdict
from copy import deepcopy
from math import ceil

INFECTADOS = {'LATENTE', 'PROPAGANDO'}


def reconstruir(config, historia, eventos):
    if not historia or [h['tick'] for h in historia] != list(range(len(historia))):
        raise ValueError('La historia debe contener todos los ticks desde cero.')
    por_tick = defaultdict(list)
    for e in eventos:
        if type(e['tick']) is not int or not 0 <= e['tick'] < len(historia):
            raise ValueError('Evento fuera del horizonte.')
        por_tick[e['tick']].append(e)
    inicial = historia[0]['equipos']
    comprometidos = {n for n, p in inicial.items() if p['comprometido_en'] is not None}
    c0 = len(comprometidos)
    recursos = deepcopy(historia[0]['actividad']['recursos'])
    detectados, solicitudes, serie, danos_locales, danos_remotos = set(), set(), [], set(), set()
    danos_locales.update(n for n,r in recursos.items() if r['danado'])
    cont = Counter()
    intentos, trabajo_rol, trabajo_servicio = Counter(), defaultdict(Counter), defaultdict(Counter)
    motivos = Counter()
    detecciones, respuestas = [], []
    alertas = {}
    pcs = {p['id']: p for p in config['equipos']}
    switches = {s['id'] for s in config['switches']}
    acceso = {}
    for e in config['enlaces']:
        a, b = e['a']['dispositivo'], e['b']['dispositivo']
        if a in pcs and b in switches: acceso[a] = b
        if b in pcs and a in switches: acceso[b] = a
    for h in historia:
        t, estados = h['tick'], h['equipos']
        foto = deepcopy(historia[max(0, t-1)]['equipos'])
        for e in por_tick[t]:
            if e['tipo'] == 'programado' and e['accion'] == 'limpiar':
                foto[e['equipo']]['infeccion'] = 'ELIMINADO'
        for e in por_tick[t]:
            tipo = e['tipo']
            if tipo == 'compromiso': comprometidos.add(e['equipo'])
            elif tipo == 'solicitud':
                if e['id'] in solicitudes: raise ValueError('Solicitud terminal duplicada.')
                solicitudes.add(e['id'])
                cont['solicitudes_generadas'] += 1
                cont['solicitudes_completadas'] += e['exito']
                motivos[e['motivo']] += 1
                rol = pcs[e['origen']]['rol']
                tarea = next(x for x in config['actividad']['tareas'] if x['id'] == e['tarea'])
                for grupo in [trabajo_rol[rol], *[trabajo_servicio[s] for s in
                        sorted({d['servicio'] for d in tarea['dependencias']})]]:
                    grupo['generadas'] += 1; grupo['completadas'] += e['exito']
            elif tipo == 'dano_datos':
                r = recursos[e['recurso']]
                r['danado'] = r['danado_alguna_vez'] = True
                if e['recurso'] not in danos_locales | danos_remotos:
                    (danos_locales if e['local'] else danos_remotos).add(e['recurso'])
            elif tipo == 'programado' and e['accion'] == 'restaurar':
                for r in recursos.values():
                    if r['equipo'] == e['equipo']: r['danado'] = False
            elif tipo == 'alerta':
                alertas[e['id']] = e
                verdadero = foto[e['origen']]['infeccion'] in INFECTADOS
                cont['alertas_verdaderas' if verdadero else 'alertas_falsas'] += 1
                if verdadero and e['origen'] not in detectados:
                    detectados.add(e['origen'])
                    detecciones.append(dict(equipo=e['origen'], tick=t,
                        demora=t-foto[e['origen']]['comprometido_en']))
            elif tipo == 'atencion':
                cont['atenciones'] += 1
                cont['atenciones_' + e['tipo_respuesta']] += 1
                respuestas.append(dict(alerta=e['id'], demora=e['inicio']-alertas[e['id']]['tick'],
                    espera_cola=e['espera_cola'], inicio=e['inicio']))
            elif tipo == 'intento':
                intentos[e['origen'], e['servicio'], e['motivo']] += 1
                cont['intentos'] += 1
                cont['contactos_denegados'] += not e['contacto_permitido']
                cont['intentos_elegibles'] += e['elegible']
        if t:
            for p in estados.values():
                sano = p['infeccion'] not in INFECTADOS
                cont['sanos_aislados_ticks'] += sano and p['aislado']
                cont['sanos_indisponibles_ticks'] += sano and not p['disponible']
                cont['cifrados_ticks'] += p['cifrado']
                cont['aislados_ticks'] += p['aislado']
                cont['indisponibles_ticks'] += not p['disponible']
                cont['comprometidos_indisponibles_ticks'] += not sano and not p['disponible']
                cont['comprometidos_aislados_ticks'] += not sano and p['aislado']
                cont['sanos_cifrados_ticks'] += sano and p['cifrado']
                cont['comprometidos_cifrados_ticks'] += not sano and p['cifrado']
            afectados = set()
            for b in h['defensa']['bloqueos']:
                if not b['inicio'] <= t < b['fin']: continue
                cont['intervencion_' + b['tipo'] + '_ticks'] += 1
                objetivo = b['objetivo']
                afectados.update([objetivo] if b['tipo'] in {'pc', 'puerto'} else
                    [n for n, p in pcs.items() if (p['interfaces'][0]['vlan'] == objetivo
                     if b['tipo'] == 'segmento' else acceso.get(n) == objetivo)])
            cont['sanos_afectados_ticks'] += sum(foto[n]['infeccion'] not in INFECTADOS for n in afectados)
        danados = [r for r in recursos.values() if r['danado_alguna_vez']]
        fila = dict(tick=t, comprometidos_acumulados=len(comprometidos),
            fraccion_comprometida=len(comprometidos)/len(estados),
            compromisos_secundarios=len(comprometidos)-c0,
            nuevos_compromisos=len(comprometidos)-(serie[-1]['comprometidos_acumulados'] if serie else len(comprometidos)),
            solicitudes_generadas=cont['solicitudes_generadas'],
            solicitudes_completadas=cont['solicitudes_completadas'],
            fraccion_trabajo=cont['solicitudes_completadas']/cont['solicitudes_generadas']
                if cont['solicitudes_generadas'] else None,
            unidades_danadas_acumuladas=sum(r['unidades'] for r in danados),
            unidades_danadas_actuales=sum(r['unidades'] for r in recursos.values() if r['danado']),
            dano_ponderado_acumulado=sum(r['unidades']*r['criticidad'] for r in danados),
            infectados=sum(p['infeccion'] in INFECTADOS for p in estados.values()),
            propagadores=sum(p['infeccion'] == 'PROPAGANDO' for p in estados.values()),
            cifrados=sum(p['cifrado'] for p in estados.values()),
            cola=len(h['defensa']['cola']), comprometidos_sin_alerta=len(comprometidos-detectados))
        for clave in ['sanos_aislados_ticks','sanos_indisponibles_ticks','sanos_afectados_ticks',
                      'alertas_verdaderas','alertas_falsas','atenciones','intentos','intentos_elegibles',
                      'contactos_denegados','cifrados_ticks','aislados_ticks',
                      'indisponibles_ticks','comprometidos_indisponibles_ticks',
                      'comprometidos_aislados_ticks','sanos_cifrados_ticks','comprometidos_cifrados_ticks',
                      *['intervencion_'+x+'_ticks' for x in ['pc','puerto','segmento','switch']]]:
            fila[clave] = cont[clave]
        # Verificar el contrato del motor, en vez de copiar sus contadores.
        for k, v in h['actividad']['metricas'].items():
            if fila[k] != v: raise ValueError(f'Metrica inconsistente en t={t}: {k}')
        audit = h['auditoria_defensa']
        for k in ['alertas_verdaderas','alertas_falsas','sanos_afectados_ticks','comprometidos_sin_alerta']:
            if audit[k] != fila[k]: raise ValueError(f'Auditoria inconsistente: {k}, t={t}')
        if audit['detecciones'] != detecciones or recursos != h['actividad']['recursos']:
            raise ValueError(f'Eventos y estados inconsistentes en t={t}.')
        for tipo, n in audit['intervencion_ticks'].items():
            if n != fila['intervencion_'+tipo+'_ticks']: raise ValueError('Costo defensivo inconsistente.')
        serie.append(fila)
    pico = max(f['infectados'] for f in serie)
    pico_prop = max(f['propagadores'] for f in serie)
    umbral = ceil(len(inicial)/4)
    # IDs del estado inicial y eventos permiten reconstruir alcance por departamento.
    resumen = dict(serie[-1], version_metricas=1, n=len(inicial), comprometidos_iniciales=c0,
        pico_infeccion=pico, tick_pico=next(f['tick'] for f in serie if f['infectados']==pico),
        pico_propagadores=pico_prop, tick_pico_propagadores=next(f['tick'] for f in serie if f['propagadores']==pico_prop),
        primer_tick_sin_infeccion=next((f['tick'] for f in serie if not f['infectados']), None),
        brote_extenso=any(f['comprometidos_acumulados'] >= umbral for f in serie),
        tick_brote_extenso=next((f['tick'] for f in serie if f['comprometidos_acumulados']>=umbral),None),
        comprometidos_por_departamento=dict(Counter(pcs[n]['departamento'] for n in comprometidos)),
        solicitudes_por_rol=dict(trabajo_rol), solicitudes_por_servicio=dict(trabajo_servicio),
        solicitudes_por_motivo=dict(motivos), detecciones=detecciones, respuestas=respuestas,
        intentos_por_origen_servicio_motivo=[dict(origen=a,servicio=b,motivo=c,cantidad=n)
            for (a,b,c),n in sorted(intentos.items())],
        unidades_iniciales=sum(r['unidades'] for r in recursos.values()),
        atenciones_por_tipo={tipo:cont['atenciones_'+tipo] for tipo in ['pc','puerto','segmento','switch']},
        unidades_danadas_por_contacto_local=sum(recursos[n]['unidades'] for n in danos_locales),
        unidades_danadas_por_contacto_remoto=sum(recursos[n]['unidades'] for n in danos_remotos),
        fraccion_datos_danados=serie[-1]['unidades_danadas_acumuladas']/sum(r['unidades'] for r in recursos.values())
            if recursos else None,
        activos_criticos_danados=len({r['equipo'] for r in recursos.values()
            if r['danado_alguna_vez'] and r['criticidad'] >= 4}),
        recursos_danados_por_contacto_local=sorted(danos_locales),
        recursos_danados_por_contacto_remoto=sorted(danos_remotos))
    resumen.update(metricas_velocidad(config, historia, serie))
    resumen.update(actualizadas_iniciales=sum(not p['vulnerable'] for p in inicial.values()),
                   desactualizadas_iniciales=sum(p['vulnerable'] for p in inicial.values()))
    return serie, resumen


def metricas_velocidad(config, historia, serie):
    """Primeros cruces en ticks; None significa no observado hasta el cierre."""
    n = len(historia[0]['equipos'])
    resultado = dict(version_velocidad=1, horizonte_observado=serie[-1]['tick'])
    for porcentaje in (25, 50):
        tick = next((f['tick'] for f in serie
                     if f['comprometidos_acumulados'] >= ceil(n*porcentaje/100)), None)
        resultado[f'tick_{porcentaje}_por_ciento'] = tick
        resultado[f'censurado_{porcentaje}_por_ciento'] = tick is None
    # La criticidad pertenece a recursos del escenario, no al nombre del equipo.
    criticos = {r['equipo'] for r in historia[0]['actividad']['recursos'].values()
                if r['criticidad'] >= 4}
    servidores = {p['id'] for p in config['equipos']
                  if p['rol'].startswith('servidor') or p['rol'] == 'dominio'}
    objetivos = criticos & servidores
    tick = next((h['tick'] for h in historia if any(
        h['equipos'][n]['comprometido_en'] is not None for n in objetivos)), None)
    resultado.update(tick_primer_servidor_critico=tick,
                     servidores_criticos_evaluados=len(objetivos),
                     censurado_primer_servidor_critico=tick is None if objetivos else None)
    nuevos = [f['comprometidos_acumulados']-anterior['comprometidos_acumulados']
              for anterior, f in zip(serie, serie[1:])]
    resultado['pico_nuevos_compromisos'] = max(nuevos, default=0)
    return resultado
