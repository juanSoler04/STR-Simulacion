"""Experimento pareado de cobertura de actualizacion automatica entre topologias."""
import argparse
from copy import deepcopy
import csv
import json
import math
import os
from pathlib import Path
import statistics

from escenarios_comparacion import casos_empresariales
from experimentos import materializar


def validar_niveles(niveles):
    if (not isinstance(niveles, (list, tuple)) or not niveles
            or any(isinstance(x, bool) or not isinstance(x, (int, float))
                   or not math.isfinite(x) or not 0 <= x <= 100 for x in niveles)
            or len(set(niveles)) != len(niveles)):
        raise ValueError('Indica porcentajes distintos entre 0 y 100.')
    return sorted(niveles)


def preparar_casos(niveles, horizonte, parametros=None, cantidad_pcs=100):
    niveles = validar_niveles(niveles)
    parametros = deepcopy(parametros or {})
    casos = []
    for porcentaje in niveles:
        for redes, original in zip((1, 2, 4), casos_empresariales(horizonte, cantidad_pcs)):
            caso = deepcopy(original)
            caso['parametros'].update(parametros)
            caso['parametros']['proporcion_actualizacion_automatica'] = porcentaje / 100
            caso['id'] += f'-auto-{porcentaje:g}'
            casos.append(dict(caso=caso, redes=redes, porcentaje_auto=porcentaje))
    return casos


def ejecutar_prueba(prueba, semilla, horizonte):
    modelo, config = materializar(prueba['caso'], semilla, horizonte)
    n = modelo.num_nodos
    automaticas = sorted(nombre for nombre, pc in modelo.equipos().items() if pc.actualizacion_automatica)
    def observar():
        pcs = modelo.equipos().values()
        return dict(tick=modelo.tick, comprometidas=len(modelo.actividad.comprometidos),
                    actualizadas=sum(not p.vulnerabilidades['worm'] for p in pcs))
    serie = [observar()]
    for _ in range(horizonte):
        modelo.step()
        serie.append(observar())
    def cruce(fraccion):
        return next((f['tick'] for f in serie if f['comprometidas'] >= math.ceil(n * fraccion)), None)
    fila = dict(porcentaje_auto=prueba['porcentaje_auto'], redes=prueba['redes'], semilla=semilla,
                equipos=n, automaticas=len(automaticas), cobertura_real=100*len(automaticas)/n,
                comprometidas_finales=serie[-1]['comprometidas'],
                fraccion_comprometida=serie[-1]['comprometidas']/n,
                cifradas_finales=sum(p.cifrado for p in modelo.equipos().values()),
                actualizadas_finales=serie[-1]['actualizadas'],
                actualizaciones=sum(e['tipo']=='actualizacion_so' for e in modelo.eventos),
                t25=cruce(.25), t50=cruce(.5), horizonte=horizonte)
    return dict(resumen=fila, serie=serie, equipos_automaticos=automaticas, configuracion=config)


def resumir(resultados):
    grupos = {}
    for resultado in resultados:
        f = resultado['resumen']
        grupos.setdefault((f['porcentaje_auto'], f['redes']), []).append(f)
    salida = []
    for (porcentaje, redes), filas in sorted(grupos.items()):
        r = dict(porcentaje_auto=porcentaje, redes=redes, replicas=len(filas),
                 cobertura_real=filas[0]['cobertura_real'])
        for campo in ('comprometidas_finales', 'cifradas_finales', 'actualizadas_finales', 'actualizaciones'):
            datos = [f[campo] for f in filas]
            r[campo+'_media'] = statistics.mean(datos)
            r[campo+'_desvio'] = statistics.stdev(datos) if len(datos)>1 else 0
        for campo in ('t25', 't50'):
            datos = [f[campo] for f in filas if f[campo] is not None]
            r[campo+'_alcanzan'] = len(datos)
            r[campo+'_mediana_condicional'] = statistics.median(datos) if datos else None
        # Diferencias por semilla respecto del control 0%, dentro de cada topologia.
        control = {f['semilla']: f for f in grupos.get((0, redes), [])}
        diferencias = [f['comprometidas_finales']-control[f['semilla']]['comprometidas_finales']
                       for f in filas if f['semilla'] in control]
        r['diferencia_vs_control_media'] = statistics.mean(diferencias) if diferencias else None
        r['diferencia_vs_control_error_estandar'] = (statistics.stdev(diferencias)/math.sqrt(len(diferencias))
                                                   if len(diferencias)>1 else None)
        salida.append(r)
    return salida


def guardar_json(ruta, valor):
    temporal = ruta.with_suffix('.tmp')
    temporal.write_text(json.dumps(valor, ensure_ascii=False, indent=2), encoding='utf-8')
    temporal.replace(ruta)


def exportar(salida, resultados, config):
    resumen = resumir(resultados)
    for nombre, filas in [('corridas.csv', [r['resumen'] for r in resultados]), ('resumen.csv', resumen)]:
        with (salida/nombre).open('w', encoding='utf-8-sig', newline='') as archivo:
            writer = csv.DictWriter(archivo, fieldnames=list(filas[0]))
            writer.writeheader(); writer.writerows(filas)
    guardar_json(salida/'series.json', resultados)
    guardar_json(salida/'configuracion.json', config)
    texto = ['Comparacion de actualizacion automatica',
             'Mismas semillas, inventario, paciente cero y condiciones iniciales entre topologias.',
             'Solo cambia la cobertura automatica; los conjuntos de PCs son anidados por semilla.',
             'Actualizada indica que la version instalada no es vulnerable en ese tick.', '']
    for r in resumen:
        texto.append(f"{r['porcentaje_auto']:g}% auto | {r['redes']} redes | "
                     f"comprometidas: {r['comprometidas_finales_media']:.2f} +/- "
                     f"{r['comprometidas_finales_desvio']:.2f} (desvio entre replicas) | "
                     f"alcanzan 50%: {r['t50_alcanzan']}/{r['replicas']}")
    texto += ['', 'Lectura de los resultados:']
    if any(r['replicas']<10 for r in resumen):
        texto.append('Hay menos de 10 replicas por celda: usar estos resultados como exploracion preliminar.')
    for porcentaje in sorted({r['porcentaje_auto'] for r in resumen}):
        filas = [r for r in resumen if r['porcentaje_auto']==porcentaje]
        menor = min(filas, key=lambda r: r['comprometidas_finales_media'])
        mayor = max(filas, key=lambda r: r['comprometidas_finales_media'])
        if menor['comprometidas_finales_media']==mayor['comprometidas_finales_media']:
            texto.append(f'{porcentaje:g}% auto: las topologias empatan en compromiso medio observado.')
        else:
            texto.append(f"{porcentaje:g}% auto: menor compromiso medio observado con {menor['redes']} redes "
                         f"({menor['comprometidas_finales_media']:.2f}); mayor con {mayor['redes']} "
                         f"({mayor['comprometidas_finales_media']:.2f}).")
    texto += ['Las diferencias observadas no prueban por si solas superioridad estadistica.',
              'Los tiempos se resumen solo entre corridas que alcanzan el umbral; no alcanzado no equivale a cero.',
              'Las subredes estan conectadas por un router permisivo: dividir redes no impide por si solo el contagio.',
              'Las conclusiones dependen de las probabilidades, horizonte y condiciones iniciales elegidas.']
    (salida/'lectura.txt').write_text('\n'.join(texto), encoding='utf-8')
    os.environ.setdefault('MPLCONFIGDIR', str((salida/'matplotlib-cache').resolve()))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(9, 5))
    for redes in (1, 2, 4):
        filas = [r for r in resumen if r['redes']==redes]
        ax.errorbar([r['porcentaje_auto'] for r in filas],
                    [r['comprometidas_finales_media'] for r in filas],
                    yerr=[r['comprometidas_finales_desvio'] for r in filas],
                    marker='o', capsize=3, label=f'{redes} redes')
    ax.set(xlabel='PCs con actualizacion automatica (%)', ylabel='PCs comprometidas al cierre',
           title='Media y desvio entre replicas por topologia')
    ax.legend(); ax.grid(alpha=.25); fig.tight_layout()
    fig.savefig(salida/'comparacion.png', dpi=150); plt.close(fig)
    return resumen


def ejecutar(config, salida):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=False)
    replicas = config.get('replicas', 10)
    horizonte = config.get('horizonte', 400)
    semilla = config.get('semilla', 42)
    if type(replicas) is not int or replicas<1 or type(horizonte) is not int or horizonte<1 or type(semilla) is not int:
        raise ValueError('Replicas y horizonte deben ser enteros positivos y la semilla un entero.')
    casos = preparar_casos(config.get('niveles', [0,25,50,75,100]), horizonte,
                           config.get('parametros'), config.get('cantidad_pcs',100))
    total = len(casos)*replicas
    resultados = []
    guardar_json(salida/'progreso.json', dict(completadas=0, total=total, estado='ejecutando'))
    try:
        for prueba in casos:
            for s in range(semilla, semilla+replicas):
                resultados.append(ejecutar_prueba(prueba, s, horizonte))
                guardar_json(salida/'progreso.json', dict(completadas=len(resultados), total=total, estado='ejecutando'))
        resumen = exportar(salida, resultados, config)
        guardar_json(salida/'progreso.json', dict(completadas=total, total=total, estado='completo', resumen=resumen))
        return resumen
    except Exception as error:
        guardar_json(salida/'progreso.json', dict(completadas=len(resultados), total=total, estado='error', error=str(error)))
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--salida', type=Path, required=True)
    args = parser.parse_args()
    ejecutar(json.loads(args.config.read_text(encoding='utf-8')), args.salida)


if __name__ == '__main__':
    main()
