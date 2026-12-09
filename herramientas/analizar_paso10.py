"""Tablas, figuras e informe regenerables del paso 10, desde artefactos verificados."""
import argparse
import csv
from copy import deepcopy
import hashlib
import importlib.metadata
from itertools import combinations, product
import json
import os
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import numpy as np
from source.analisis_experimental import describir, diferencia_pareada, supervivencia, wilson
from source.diseno_experimental import catalogo
from source.experimentos import cargar, verificar_completa, huella
from source.mvp_ransomworm import RedSimpleMVP
from source.topologia import escenario_sencillo

PRINCIPALES=['fraccion_comprometida','fraccion_trabajo','brote_extenso','dano_ponderado_acumulado']
SECUNDARIAS=['activos_criticos_danados','sanos_afectados_ticks','sanos_indisponibles_ticks',
             'alertas_falsas','fraccion_datos_danados']


def escribir_csv(ruta,filas):
    if not filas:return
    campos=list(dict.fromkeys(k for f in filas for k in f))
    with ruta.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=campos);w.writeheader();w.writerows(filas)


def mundo(config):
    if config['version_modelo']!=9 or config['version_aleatoria']!=2:
        raise ValueError('El analisis requiere motor v9 y sorteos por evento v2.')
    return huella(dict(equipos=sorted(config['escenario']['equipos'],key=lambda p:p['id']),
                      actividad=config['escenario']['actividad'],paciente=config['paciente_cero']['equipos']))


def ampliar_resumen(r):
    """Agrega resúmenes por corrida, sin convertir hosts detectados en réplicas."""
    r=deepcopy(r)
    r['demora_deteccion_media_observada']=float(np.mean([d['demora'] for d in r['detecciones']])) if r['detecciones'] else None
    r['demora_respuesta_media_observada']=float(np.mean([d['demora'] for d in r['respuestas']])) if r['respuestas'] else None
    r['fraccion_comprometidos_sin_alerta']=r['comprometidos_sin_alerta']/r['comprometidos_acumulados'] if r['comprometidos_acumulados'] else None
    for departamento in ['Administracion','Operaciones','Servidores','TI']:
        r['comprometidos_departamento_'+departamento]=r['comprometidos_por_departamento'].get(departamento,0)
    for rol,cuenta in r['solicitudes_por_rol'].items():
        r['fraccion_trabajo_rol_'+rol]=cuenta['completadas']/cuenta['generadas'] if cuenta['generadas'] else None
    return r


def verificar_entradas_analisis(ruta,indice):
    """Paso 9 ya audito todos los archivos; revalidar los cuatro insumos usados."""
    if hashlib.sha256((ruta/'manifiesto.json').read_bytes()).hexdigest()!=indice['sha256_manifiesto']:
        raise ValueError('Manifiesto distinto de la verificacion del paso 9.')
    m=cargar(ruta/'manifiesto.json')
    if m['estado']!='completa' or m['identidad']!=indice['id'] or m['hash_campana']!=indice['hash_campana']:
        raise ValueError('Identidad de corrida inesperada.')
    for nombre in ['configuracion.json','resumen.json','pendientes.json','serie.json']:
        if hashlib.sha256((ruta/nombre).read_bytes()).hexdigest()!=m['archivos'][nombre]:
            raise ValueError('Entrada de analisis alterada: '+nombre)


def leer_registros(raiz):
    validacion=cargar(raiz/'docs/evidencia/paso9/validacion_campana.json')
    if validacion['completas']!=2690 or validacion['errores']:raise ValueError('Paso 9 sin verificar.')
    indice=cargar(raiz/'docs/evidencia/paso9/indice_datos.json')['corridas']
    registros=[]
    for f in indice:
        if f['fase']!='final':continue
        ruta=raiz/f['ruta']
        verificar_entradas_analisis(ruta,f)
        r=ampliar_resumen(cargar(ruta/'resumen.json'));c=cargar(ruta/'configuracion.json');p=cargar(ruta/'pendientes.json')
        registros.append(dict(fase='final',caso=f['caso'],semilla=f['semilla'],resumen=r,
            mundo=mundo(c),horizonte=c['horizonte'],ruta=ruta,
            recuperacion_pendiente=bool(p['eventos'] or p['defensa']['cola'] or p['defensa']['bloqueos'])))
        if len(registros)%200==0:print(f'Entradas finales verificadas: {len(registros)}/1700',flush=True)
    base=raiz/'resultados/paso10/sensibilidad'
    carpeta=base/'campana';m=cargar(carpeta/'manifiesto.json')
    reportes=sorted((carpeta/'reportes').glob('*.json'))
    if not reportes:raise ValueError('Sensibilidad todavia incompleta.')
    reporte=cargar(reportes[-1]);plan=cargar(base/'plan.json')
    if plan['horizonte']!=400 or plan['semillas']!=list(range(20000,20020)) or len(plan['casos'])!=22:
        raise ValueError('Sensibilidad distinta del protocolo congelado.')
    if set(plan['semillas']) & {f['semilla'] for f in registros}:
        raise ValueError('Semillas de sensibilidad y evaluacion superpuestas.')
    esperado={(c['id'],s) for c in plan['casos'] for s in plan['semillas']}
    if reporte['errores'] or {(f['caso'],f['semilla']) for f in reporte['corridas']}!=esperado:
        raise ValueError('Sensibilidad con errores o casos faltantes.')
    for f in reporte['corridas']:
        ruta=carpeta/f['ruta']
        if not verificar_completa(ruta,f['id'],m['hash_campana']):raise ValueError('Sensibilidad incompleta.')
        c=cargar(ruta/'configuracion.json');r=ampliar_resumen(cargar(ruta/'resumen.json'));p=cargar(ruta/'pendientes.json')
        registros.append(dict(fase='sensibilidad',caso=f['caso'],semilla=f['semilla'],resumen=r,
            mundo=mundo(c),horizonte=c['horizonte'],ruta=ruta,
            vulnerables_declarados=sum(p['estado']['vulnerable'] for p in c['escenario']['equipos']),
            recuperacion_pendiente=bool(p['eventos'] or p['defensa']['cola'] or p['defensa']['bloqueos'])))
        if (len(registros)-1700)%100==0:print(f'Sensibilidad verificada: {len(registros)-1700}/440',flush=True)
    if len(registros)!=2140:raise ValueError('Numero total inesperado.')
    return registros


def tablas(registros,salida):
    grupos={}
    for f in registros:grupos.setdefault((f['fase'],f['caso']),[]).append(f)
    descriptivos=[];proporciones=[];tiempos=[];km=[]
    for (fase,caso),grupo in grupos.items():
        claves=sorted({k for f in grupo for k,v in f['resumen'].items() if type(v) in (int,float,bool)})
        for k in claves:
            if k in ['version_metricas','n','tick']:continue
            v=[f['resumen'][k] for f in grupo if f['resumen'].get(k) is not None]
            if not v:continue
            descriptivos.append(dict(fase=fase,caso=caso,metrica=k,**describir(v),
                faltantes=len(grupo)-len(v),condicional_observado=k in ['primer_tick_sin_infeccion','tick_brote_extenso','demora_deteccion_media_observada','demora_respuesta_media_observada']))
        serie_tardia=[]
        for f in grupo:
            r=f['resumen'];s=cargar(f['ruta']/'serie.json')
            tardia=r['comprometidos_acumulados']>s[max(0,len(s)-21)]['comprometidos_acumulados']
            serie_tardia.append(tardia or r['infectados']>r['propagadores'])
        for nombre,valores in [('brote_extenso',[f['resumen']['brote_extenso'] for f in grupo]),
                ('infeccion_residual',[f['resumen']['infectados']>0 for f in grupo]),
                ('truncamiento_propagacion',serie_tardia),
                ('recuperacion_pendiente',[f['recuperacion_pendiente'] for f in grupo])]:
            lo,hi=wilson(sum(valores),len(valores))
            proporciones.append(dict(fase=fase,caso=caso,metrica=nombre,n=len(valores),exitos=sum(valores),
                                     proporcion=float(np.mean(valores)),inferior=lo,superior=hi,metodo='Wilson 95%'))
        for nombre in ['primer_tick_sin_infeccion','tick_brote_extenso']:
            resultado=supervivencia([f['resumen'][nombre] for f in grupo],grupo[0]['horizonte'])
            filas=resultado.pop('tabla');tiempos.append(dict(fase=fase,caso=caso,metrica=nombre,**resultado))
            km.extend(dict(fase=fase,caso=caso,metrica=nombre,**f) for f in filas)
    for nombre,filas in [('descriptivos.csv',descriptivos),('proporciones.csv',proporciones),
                         ('tiempos_censura.csv',tiempos),('kaplan_meier.csv',km)]:escribir_csv(salida/nombre,filas)
    return grupos,proporciones


def contrastar(grupos,raiz,salida):
    pares=[];auditoria=[]
    def agregar(fase,a,b,primario=False):
        ga={f['semilla']:f for f in grupos[(fase,a)]};gb={f['semilla']:f for f in grupos[(fase,b)]}
        semillas=set(ga)&set(gb)
        if not primario and fase=='final':semillas &= set(range(10000,10030))
        if any(ga[s]['mundo']!=gb[s]['mundo'] for s in semillas):
            raise ValueError(f'Mundo inicial no comparable: {a}, {b}')
        auditoria.append(dict(fase=fase,a=a,b=b,pares=len(semillas),mundo_declarado_igual=True,
                             aleatoriedad='v2 por proceso y evento; claves comunes, no trayectorias identicas'))
        for k in PRINCIPALES+SECUNDARIAS:
            pares.append(dict(fase=fase,a=a,b=b,metrica=k,primario=primario,
                **diferencia_pareada({s:ga[s]['resumen'][k] for s in semillas},
                                    {s:gb[s]['resumen'][k] for s in semillas},k=='brote_extenso')))
    agregar('final','E0-ad','E4-d3-c1',True)
    for (fase,caso) in grupos:
        if fase=='final' and (caso.startswith(('E1-','E2','E3-','E4-','E5-')) and caso!='E4-d3-c1'):
            agregar(fase,'E0-ad',caso)
    agregar('final','E4-d3-c1','E7-PC-S1')
    for caso in ['E8-criticidad','E8-conectividad','E8-combinada']:agregar('final','E8-fifo',caso)
    factores=cargar(raiz/'resultados/paso10/sensibilidad/factores.json')
    for f in factores:
        if f.get('grupo')=='factorial' and f['respuesta']:
            otro=next(g for g in factores if g.get('grupo')=='factorial' and not g['respuesta'] and
                      all(g[k]==f[k] for k in ['probabilidad','prevalencia','latencia']))
            agregar('sensibilidad',otro['caso'],f['caso'])
    for prefijo in ['central','intentos3']:agregar('sensibilidad',prefijo+'-E0-ad',prefijo+'-E4-d3-c1')
    for base in ['E0-ad','E4-d3-c1']:agregar('sensibilidad','central-'+base,'intentos3-'+base)
    agregar('sensibilidad','S1-cadena','S1-agregada')
    escribir_csv(salida/'contrastes.csv',pares)
    (salida/'auditoria_pares.json').write_text(json.dumps(auditoria,ensure_ascii=False,indent=2),encoding='utf-8')
    return pares


def factorial(grupos,salida):
    _,filas=catalogo()
    celdas={tuple(f['factores']):f['caso'] for f in filas if f['experimento']=='E5' and 'factores' in f}
    resultados=[]
    nombres=['parcheo','e2','respuesta']
    for orden in [1,2,3]:
        for indices in combinations(range(3),orden):
            for metrica in PRINCIPALES:
                diferencias={s:0. for s in range(10000,10030)}
                for niveles,caso in celdas.items():
                    signo=np.prod([1 if niveles[i] else -1 for i in indices])/2**(3-orden)
                    for f in grupos[('final',caso)]:
                        if f['semilla'] in diferencias:diferencias[f['semilla']]+=signo*f['resumen'][metrica]
                resultado=diferencia_pareada(dict.fromkeys(diferencias,0.),diferencias)
                resultados.append(dict(efecto=':'.join(nombres[i] for i in indices),metrica=metrica,**resultado))
    escribir_csv(salida/'factorial_e5.csv',resultados)
    return resultados


def factorial_sensibilidad(grupos,raiz,salida):
    factores=cargar(raiz/'resultados/paso10/sensibilidad/factores.json')
    campos=['probabilidad','prevalencia','latencia','respuesta']
    celdas={tuple(f[k] for k in campos):f['caso'] for f in factores if f['grupo']=='factorial'}
    niveles={k:sorted({n[i] for n in celdas}) for i,k in enumerate(campos)}
    filas=[]
    for orden in range(1,5):
        for indices in combinations(range(4),orden):
            for metrica in PRINCIPALES:
                d=dict.fromkeys(range(20000,20020),0.)
                for n,caso in celdas.items():
                    signo=np.prod([1 if n[i]==niveles[campos[i]][1] else -1 for i in indices])/2**(4-orden)
                    for f in grupos[('sensibilidad',caso)]:d[f['semilla']]+=signo*f['resumen'][metrica]
                filas.append(dict(efecto=':'.join(campos[i] for i in indices),metrica=metrica,
                    **diferencia_pareada(dict.fromkeys(d,0.),d)))
    escribir_csv(salida/'factorial_sensibilidad.csv',filas)
    escribir_csv(salida/'diseno_sensibilidad.csv',[dict(f,vulnerables_declarados=
        grupos[('sensibilidad',f['caso'])][0]['vulnerables_declarados']) for f in factores])
    return filas


def control_analitico():
    resultados=[];n=1000;p=.3;T=5
    conteos=[0]*T
    for semilla in range(30000,30000+n):
        m=RedSimpleMVP(num_nodos=2,seed=semilla,prob_infeccion=p,tiempo_t=100,prob_defensa_it=0,
            propagacion=dict(presupuesto_descubrimiento=1,presupuesto_intentos=1,
                redes_descubrimiento=['192.168.1.3/32'],conocimiento_inicial=[]))
        for t in range(T):m.step();conteos[t]+=m.equipos()['computadora2'].comprometido_en is not None
    # Union de cinco cotas de Hoeffding: cobertura conjunta >=99% bajo semillas independientes.
    radio=float(np.sqrt(np.log(2*T/.01)/(2*n)))
    for t,k in enumerate(conteos,1):
        # El primer tick se dedica al descubrimiento; los intentos comienzan en t=2.
        exacta=1-(1-p)**max(0,t-1)
        resultados.append(dict(tick=t,n=n,observada=k/n,exacta=exacta,error=abs(k/n-exacta),
                               tolerancia_conjunta_99=radio,compatible=abs(k/n-exacta)<=radio))
    if not all(f['compatible'] for f in resultados):raise ValueError('Control SI incompatible; investigar.')
    return resultados


def graficar(grupos,pares,proporciones,salida):
    # Dependencias de figuras aisladas: no cambia el entorno congelado del motor.
    sys.path.append(str(Path(__file__).resolve().parents[1]/'resultados/paso10/dependencias'))
    os.environ.setdefault('MPLCONFIGDIR',str(Path(__file__).resolve().parents[1]/'resultados/paso10/matplotlib-cache'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    casos=['E0-ad','E2','E3-roles','E4-d3-c1','E7-PC-S1','E8-combinada']
    fig,axs=plt.subplots(1,2,figsize=(12,4),layout='constrained')
    for ax,k,titulo in zip(axs,['fraccion_comprometida','fraccion_trabajo'],['Compromiso acumulado','Trabajo completado']):
        ax.boxplot([[f['resumen'][k] for f in grupos[('final',c)]] for c in casos],tick_labels=casos)
        ax.set_title(titulo);ax.tick_params(axis='x',rotation=35);ax.set_ylim(-.03,1.03)
    fig.savefig(salida/'distribuciones.png',dpi=160);plt.close(fig)
    seleccion=[f for f in pares if f['fase']=='sensibilidad' and f['metrica']=='fraccion_comprometida' and f['a'].startswith('F-')]
    fig,ax=plt.subplots(figsize=(10,5),layout='constrained')
    ax.errorbar([f['diferencia'] for f in seleccion],range(len(seleccion)),
        xerr=[[max(0,f['diferencia']-f['inferior']) for f in seleccion],
              [max(0,f['superior']-f['diferencia']) for f in seleccion]],fmt='o')
    ax.set_yticks(range(len(seleccion)),[f['a'] for f in seleccion]);ax.axvline(0,color='grey',lw=1)
    ax.set_xlabel('Con respuesta − sin respuesta: fracción comprometida (IC 95% aproximado)')
    fig.savefig(salida/'sensibilidad.png',dpi=160);plt.close(fig)
    fig,axs=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for ax,k,titulo in zip(axs,['fraccion_comprometida','fraccion_trabajo'],['Parcheo: compromiso','Parcheo: trabajo']):
        for orden in ['aleatoria','criticidad']:
            nombres=['E0-ad']+[f'E1-{orden}-{n}' for n in [25,50,75,100]]
            medias=[np.mean([f['resumen'][k] for f in grupos[('final',c)]]) for c in nombres]
            ax.plot([0,25,50,75,100],medias,'o-',label=orden)
        ax.set_title(titulo);ax.set_xlabel('Cobertura (%)');ax.set_ylim(-.03,1.03);ax.legend()
    fig.savefig(salida/'parcheo.png',dpi=160);plt.close(fig)


def informe(grupos,pares,proporciones,efectos,analitico,salida):
    principales=[f for f in pares if f['primario'] and f['metrica'] in PRINCIPALES]
    texto='''# Paso 10: análisis de campañas sintéticas

Se analizaron 1.700 corridas finales del paso 9 y 440 de sensibilidad adicional.
Los 990 pilotos se excluyeron de la estimación final. Métodos y decisiones en
[PROTOCOLO_PASO10.md](../../PROTOCOLO_PASO10.md). La unidad es la corrida;
las réplicas emparejan mundo inicial declarado y sorteos de eventos comunes.
Los intervalos individuales no controlan la multiplicidad de comparaciones.
Brote extenso significa al menos siete de los 28 hosts comprometidos acumulados,
incluido el paciente inicial; no se determina contando alertas.

## Comparación principal previamente declarada

E4-d3-c1 menos E0-ad, 385 pares. Una diferencia negativa en compromiso o daño
favorece respuesta; una positiva en trabajo favorece respuesta. La probabilidad
de brote usa una cota conservadora de Hoeffding; las otras diferencias usan
Student pareada. Los intervalos son condicionales al modelo y sus parámetros.

| Métrica | Diferencia media | IC individual 95 % |
|---|---:|---:|
'''
    for f in principales:texto+=f"| {f['metrica']} | {f['diferencia']:.4f} | [{f['inferior']:.4f}, {f['superior']:.4f}] |\n"
    compromiso=next(f for f in principales if f['metrica']=='fraccion_comprometida')
    trabajo=next(f for f in principales if f['metrica']=='fraccion_trabajo')
    texto+=f"\nEn esta configuración sintética, activar la respuesta cambió la fracción comprometida en {100*compromiso['diferencia']:.2f} puntos porcentuales y la fracción de trabajo en {100*trabajo['diferencia']:.2f} puntos. Estos efectos corresponden a 400 ticks, paciente ad01 y los parámetros registrados; no estiman eficacia en una empresa real.\n"
    texto+='\n## Demora, capacidad y paciente inicial\n\nMedias descriptivas; la dispersión y los tamaños están en `descriptivos.csv`.\n\n'
    texto+='| Caso | n | Fracción comprometida | Fracción de trabajo |\n|---|---:|---:|---:|\n'
    casos=[c for fase,c in grupos if fase=='final' and c.startswith(('E0-','E4-'))]
    for c in casos:
        g=grupos[('final',c)]
        texto+=f"| {c} | {len(g)} | {np.mean([f['resumen']['fraccion_comprometida'] for f in g]):.4f} | {np.mean([f['resumen']['fraccion_trabajo'] for f in g]):.4f} |\n"
    texto+='''
## Incertidumbre y censura

Las distribuciones completas se exportan con media, mediana y percentiles.
Wilson conserva incertidumbre en proporciones observadas de cero o uno.
Las métricas constantes en una muestra no demuestran una constante universal.
Los tiempos faltantes se censuran a 400 ticks; la mediana KM queda vacía si
no puede estimarse. No se iguala primer tick sin infección con recuperación.

## Sensibilidad y efectos conjuntos

El factorial E5 aporta efectos marginales e interacciones de parcheo, E2 y
respuesta con 30 semillas comunes; las celdas reutilizadas no son muestras nuevas.
La sensibilidad adicional cruza propagación, vulnerabilidad, latencia y respuesta;
el paciente ad01 se conserva. E0 compara pacientes iniciales y E4 demoras/capacidades.
El cambio de estructura agrupa 12 estaciones en un switch por departamento y
puede modificar el costo de S1: el contraste no es una intervención de política.

| Contexto | Cambio de compromiso con respuesta | IC 95 % aproximado |
|---|---:|---:|
'''
    sensibilidad=[f for f in pares if f['fase']=='sensibilidad' and f['metrica']=='fraccion_comprometida' and f['a'].startswith('F-')]
    for f in sensibilidad:texto+=f"| {f['a']} | {f['diferencia']:.4f} | [{f['inferior']:.4f}, {f['superior']:.4f}] |\n"
    signos={int(np.sign(f['diferencia'])) for f in sensibilidad}
    texto+=f'\nLos signos observados del efecto de respuesta en estos ocho contextos son {sorted(signos)}. '
    texto+='Esto describe esta rejilla; no garantiza estabilidad fuera de ella.\n'
    texto+='\n| Cambio de presupuesto o estructura (B−A) | Métrica | Diferencia | IC 95 % aproximado |\n|---|---|---:|---:|\n'
    for f in pares:
        if f['fase']=='sensibilidad' and (f['b'].startswith('intentos3-') and f['a'].startswith('central-') or f['b']=='S1-agregada') and f['metrica'] in ['fraccion_comprometida','fraccion_trabajo','sanos_afectados_ticks']:
            texto+=f"| {f['a']} → {f['b']} | {f['metrica']} | {f['diferencia']:.4f} | [{f['inferior']:.4f}, {f['superior']:.4f}] |\n"
    texto+='\n## Corte de switches y prioridades\n\n'
    texto+='Cada fila expresa B−A en 30 pares. El corte S1 añade señal agrupada y una intervención de grupo; no es un efecto puro del interruptor. E8 compara prioridades bajo la misma política por roles.\n\n'
    texto+='| A → B | Métrica | Diferencia | IC 95 % aproximado |\n|---|---|---:|---:|\n'
    for f in pares:
        if f['fase']=='final' and (f['b']=='E7-PC-S1' or f['b'].startswith('E8-')) and f['metrica'] in ['fraccion_comprometida','fraccion_trabajo','sanos_afectados_ticks','activos_criticos_danados']:
            texto+=f"| {f['a']} → {f['b']} | {f['metrica']} | {f['diferencia']:.4f} | [{f['inferior']:.4f}, {f['superior']:.4f}] |\n"
    texto+='''
El umbral de vulnerabilidad 0,5 usa una única realización fija por host, anidada
en el caso de vulnerabilidad total; no es un muestreo de todas sus ubicaciones.
Las muestras de sensibilidad tienen 20 réplicas por celda y son exploratorias.

## Control analítico y detalle de red

En dos hosts con conocimiento explícito, sin defensa ni daño y con un intento
por tick, el compromiso acumulado coincide con la referencia SI geométrica
`1-(1-p)^t`: los cinco tiempos quedaron dentro de la tolerancia conjunta del
99 % prefijada para 1.000 simulaciones. Se valida ese caso compatible, sin
afirmar que la empresa completa siga una ecuación SI homogénea.

La variación de latencia y presupuesto evalúa supuestos temporales y de presión
de contacto. No introduce colas ni congestión: no permite descartar que esas
omisiones cambien resultados reales. Las conclusiones se limitan al contacto
lógico y capacidad defensiva modelados. Una afirmación sobre desempeño de red
requiere otro estudio con tiempos de protocolo y capacidad explícitos.

No existen observaciones reales comparables en este proyecto: no se calibraron
tasas ni se afirma eficacia empresarial. Las alertas son observaciones del
detector, y los compromisos provienen de los eventos/estados reales del modelo.
La evidencia evalúa E7/S1 y E8/S2 bajo estos supuestos; E9 sigue en el paso 11.

## Archivos regenerables

- `descriptivos.csv`: métricas escalares, percentiles y faltantes.
- `proporciones.csv`: intervalos Wilson y prevalencia de cierres pendientes.
- `contrastes.csv`: diferencias por semilla, tamaños y métodos.
- `factorial_e5.csv`: efectos e interacciones, sin duplicar controles.
- `factorial_sensibilidad.csv`: efectos e interacciones de los cuatro factores adicionales.
- `diseno_sensibilidad.csv`: niveles y número efectivo de hosts vulnerables declarados.
- `tiempos_censura.csv` y `kaplan_meier.csv`: eventos y censuras.
- `control_si.csv`: referencia analítica y contraste Monte Carlo.
- `auditoria_pares.json`: condiciones declaradas comparables.
- `distribuciones.png` y `sensibilidad.png`: figuras generadas desde los datos.
- `parcheo.png`: medias descriptivas por cobertura y orden de parcheo, sin banda inferencial.
- `proveniencia.json`: entradas y huellas del analizador.
'''
    (salida/'INFORME.md').write_text(texto,encoding='utf-8')


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--raiz',type=Path,default=Path.cwd())
    p.add_argument('--salida',type=Path,default=Path('docs/evidencia/paso10'))
    a=p.parse_args();a.salida.mkdir(parents=True,exist_ok=True)
    # Un fallo al regenerar nunca deja un cierre anterior aparentando ser actual.
    (a.salida/'proveniencia.json').unlink(missing_ok=True)
    registros=leer_registros(a.raiz)
    grupos,proporciones=tablas(registros,a.salida)
    pares=contrastar(grupos,a.raiz,a.salida);efectos=factorial(grupos,a.salida)
    factorial_sensibilidad(grupos,a.raiz,a.salida)
    analitico=control_analitico();escribir_csv(a.salida/'control_si.csv',analitico)
    graficar(grupos,pares,proporciones,a.salida);informe(grupos,pares,proporciones,efectos,analitico,a.salida)
    entradas=['docs/evidencia/paso9/indice_datos.json','resultados/paso10/sensibilidad/plan.json',
              'resultados/paso10/sensibilidad/factores.json','source/analisis_experimental.py','herramientas/analizar_paso10.py']
    proveniencia=dict(corridas_finales=1700,corridas_sensibilidad=440,pilotos_excluidos=990,
        versiones_motor={n:importlib.metadata.version(n) for n in ['numpy','scipy','Mesa','networkx']},
        dependencias_figuras={d.metadata['Name']:d.version for d in importlib.metadata.distributions(
            path=[str(a.raiz/'resultados/paso10/dependencias')])},
        entradas_sha256={n:hashlib.sha256((a.raiz/n).read_bytes()).hexdigest() for n in entradas},
        registros_sha256=huella([dict(fase=f['fase'],caso=f['caso'],semilla=f['semilla'],resumen=f['resumen']) for f in registros]))
    (a.salida/'proveniencia.json').write_text(json.dumps(proveniencia,indent=2),encoding='utf-8')
    print('Analisis completo: 2140 corridas, tablas, figuras, censura y control SI.',flush=True)


if __name__=='__main__':main()
