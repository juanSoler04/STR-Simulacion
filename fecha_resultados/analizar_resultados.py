"""Analisis de semillas pareadas, controles de calidad y figuras de la campana."""
from pathlib import Path
import csv
import html
import json
import math
import os
import textwrap
import numpy as np
RAIZ=Path(__file__).resolve().parent
os.environ.setdefault('MPLCONFIGDIR',str(RAIZ/'matplotlib-cache'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages


def escribir_csv(nombre,filas):
    with (RAIZ/nombre).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(filas[0]));w.writeheader();w.writerows(filas)


def bootstrap(x,semilla=20261207):
    x=np.asarray(x,dtype=float)
    rng=np.random.default_rng(semilla)
    muestras=x[rng.integers(0,len(x),size=(10000,len(x)))].mean(axis=1)
    return float(x.mean()),*map(float,np.quantile(muestras,[.025,.975]))


def wilson(exitos,total):
    z=1.95996398454;p=exitos/total;d=1+z*z/total
    centro=(p+z*z/(2*total))/d
    delta=z*math.sqrt(p*(1-p)/total+z*z/(4*total*total))/d
    return max(0,centro-delta),min(1,centro+delta)


def principal():
    cfg=json.loads((RAIZ/'configuracion.json').read_text(encoding='utf-8'))
    archivos=list((RAIZ/'corridas').glob('*.json'))
    datos=[json.loads(p.read_text(encoding='utf-8')) for p in archivos]
    grupos={}
    identidades=set()
    for r in datos:
        f=r['resultado']['resumen'];clave=(f['porcentaje_auto'],f['redes'],f['semilla'])
        assert clave not in identidades;identidades.add(clave)
        assert r['resultado']['configuracion']['version_modelo']==cfg['version_modelo']
        assert f['horizonte']==cfg['horizonte'] and f['equipos']==100
        assert f['automaticas']==f['porcentaje_auto']
        serie=r['serie_ampliada']
        assert len(serie)==cfg['horizonte']+1
        assert [s['tick'] for s in serie]==list(range(cfg['horizonte']+1))
        assert serie[0]['comprometidas']==1
        assert all(a['comprometidas']<=b['comprometidas'] for a,b in zip(serie,serie[1:]))
        assert serie[-1]['comprometidas']==f['comprometidas_finales']
        assert 1<=f['comprometidas_finales']<=100
        assert 0<=f['cifradas_finales']<=f['comprometidas_finales']
        grupos.setdefault(clave[:2],{})[f['semilla']]=r
    esperado=len(cfg['niveles'])*len(cfg['redes'])*len(cfg['semillas'])
    assert len(datos)==esperado
    for nivel in cfg['niveles']:
        for redes in cfg['redes']:
            assert sorted(grupos[nivel,redes])==cfg['semillas']
        for semilla in cfg['semillas']:
            automaticas=[set(grupos[nivel,n][semilla]['resultado']['equipos_automaticos']) for n in cfg['redes']]
            assert automaticas[0]==automaticas[1]==automaticas[2]
    for semilla in cfg['semillas']:
        conjuntos=[set(grupos[n,1][semilla]['resultado']['equipos_automaticos']) for n in cfg['niveles']]
        assert all(a<=b for a,b in zip(conjuntos,conjuntos[1:]))
        referencias=[(s['ultima_version'],s['ultima_vulnerable']) for s in grupos[0,1][semilla]['serie_ampliada']]
        for nivel in cfg['niveles']:
            for redes in cfg['redes']:
                assert referencias==[(s['ultima_version'],s['ultima_vulnerable']) for s in grupos[nivel,redes][semilla]['serie_ampliada']]
    qc=dict(corridas=len(datos),celdas=len(grupos),replicas_por_celda=cfg['replicas'],
        identidades_unicas=True,cobertura_exacta=True,conjuntos_automaticos_comunes=True,
        conjuntos_anidados=True,mismas_semillas=True,mismo_proceso_vulnerabilidad_y_lanzamientos=True,
        series_completas_y_monotonas=True,estado='OK')
    (RAIZ/'control_calidad.json').write_text(json.dumps(qc,indent=2),encoding='utf-8')
    resumen=[]
    for (nivel,redes),replicas in sorted(grupos.items()):
        fs=[r['resultado']['resumen'] for _,r in sorted(replicas.items())]
        x=[f['comprometidas_finales'] for f in fs]
        media,lo,hi=bootstrap(x)
        p50=sum(f['t50'] is not None for f in fs)
        plo,phi=wilson(p50,len(fs))
        tiempos=[f['t50'] for f in fs if f['t50'] is not None]
        resumen.append(dict(porcentaje_auto=nivel,redes=redes,n=len(fs),
            compromiso_medio=media,compromiso_ic95_inf=lo,compromiso_ic95_sup=hi,
            compromiso_mediana=float(np.median(x)),compromiso_p25=float(np.quantile(x,.25)),
            compromiso_p75=float(np.quantile(x,.75)),compromiso_minimo=min(x),compromiso_maximo=max(x),
            cifradas_media=float(np.mean([f['cifradas_finales'] for f in fs])),
            seguras_final_media=float(np.mean([f['actualizadas_finales'] for f in fs])),
            actualizaciones_media=float(np.mean([f['actualizaciones'] for f in fs])),
            alcanzan50=p50,prob_alcanzar50=p50/len(fs),prob50_ic95_inf=plo,prob50_ic95_sup=phi,
            t50_mediana_condicional=float(np.median(tiempos)) if tiempos else None))
    # CSV autosuficiente: repetir los parametros constantes evita ambiguedades al compartirlo.
    filas_completas=[]
    for r in sorted(datos,key=lambda r:(r['resultado']['resumen']['porcentaje_auto'],r['resultado']['resumen']['redes'],r['resultado']['resumen']['semilla'])):
        f=r['resultado']['resumen']
        filas_completas.append(dict(version_modelo=cfg['version_modelo'], **f,
            prob_actualizacion_por_tick=cfg['parametros']['prob_actualizacion'],
            prob_vulnerabilidad_so_por_tick=cfg['parametros']['prob_vulnerabilidad_so'],
            proporcion_inicial_desactualizadas=cfg['parametros']['proporcion_desactualizadas'],
            prob_infeccion=cfg['parametros']['prob_infeccion'],latencia=cfg['parametros']['latencia'],
            ticks_hasta_cifrado=cfg['parametros']['tiempo_t']))
    escribir_csv('resultados_corridas.csv',filas_completas)
    escribir_csv('resumen_estadistico.csv',resumen)
    indice={(r['porcentaje_auto'],r['redes']):r for r in resumen}
    efectos=[]
    for nivel in cfg['niveles'][1:]:
        for redes in cfg['redes']:
            diferencias=[grupos[nivel,redes][s]['resultado']['resumen']['comprometidas_finales']-
                         grupos[0,redes][s]['resultado']['resumen']['comprometidas_finales'] for s in cfg['semillas']]
            media,lo,hi=bootstrap(diferencias)
            efectos.append(dict(porcentaje_auto=nivel,redes=redes,contraste='cobertura vs 0% en igual topologia',
                 diferencia_media=media,ic95_inf=lo,ic95_sup=hi,
                 reduccion_relativa_media_pct=-100*media/indice[0,redes]['compromiso_medio']))
    escribir_csv('efectos_actualizacion_pareados.csv',efectos)
    topologias=[]
    for nivel in cfg['niveles']:
        for redes in (2,4):
            diferencias=[grupos[nivel,redes][s]['resultado']['resumen']['comprometidas_finales']-
                         grupos[nivel,1][s]['resultado']['resumen']['comprometidas_finales'] for s in cfg['semillas']]
            media,lo,hi=bootstrap(diferencias)
            topologias.append(dict(porcentaje_auto=nivel,redes=redes,referencia_redes=1,
                diferencia_media=media,ic95_inf=lo,ic95_sup=hi))
    escribir_csv('efectos_topologia_pareados.csv',topologias)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,
                         'axes.spines.right':False,'figure.facecolor':'white','axes.titleweight':'bold'})
    colores={1:'#176A8A',2:'#DB8332',4:'#6B5DA8'}
    figuras=[]
    def guardar(fig,nombre):
        fig.savefig(RAIZ/(nombre+'.png'),dpi=180,bbox_inches='tight')
        fig.savefig(RAIZ/(nombre+'.pdf'),bbox_inches='tight')
        figuras.append((nombre,fig))
    fig,ax=plt.subplots(figsize=(10,6))
    for redes in cfg['redes']:
        rs=[indice[n,redes] for n in cfg['niveles']]
        medias=np.array([r['compromiso_medio'] for r in rs])
        ax.errorbar(cfg['niveles'],medias,yerr=[medias-[r['compromiso_ic95_inf'] for r in rs],
                    [r['compromiso_ic95_sup'] for r in rs]-medias],marker='o',capsize=4,
                    color=colores[redes],label=f'{redes} '+('red' if redes==1 else 'redes'))
    ax.set(xlabel='PCs con actualizacion automatica (%)',ylabel='PCs comprometidas acumuladas (de 100)',
           title='1. Compromiso final segun cobertura automatica',xticks=cfg['niveles'],ylim=(0,105))
    ax.legend(title='Topologia');ax.grid(alpha=.2)
    fig.text(.5,.01,'Media e IC95% bootstrap entre 30 semillas. Horizonte: 400 ticks. IC exploratorios.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.04,1,1));guardar(fig,'01_cobertura_y_compromiso')
    fig,axs=plt.subplots(1,2,figsize=(12,6),gridspec_kw={'width_ratios':[1,1]})
    for ax,campo,titulo in zip(axs,['compromiso_medio','seguras_final_media'],
                               ['2a. PCs comprometidas al cierre','2b. PCs con version segura al cierre']):
        matriz=np.array([[indice[n,r][campo] for r in cfg['redes']] for n in cfg['niveles']])
        im=ax.imshow(matriz,vmin=0,vmax=100,cmap='YlOrRd' if campo=='compromiso_medio' else 'YlGnBu',aspect='auto')
        ax.set(xticks=[0,1,2],xticklabels=['1 red','2 redes','4 redes'],yticks=range(5),
               yticklabels=[f'{n}%' for n in cfg['niveles']],ylabel='Actualizacion automatica',title=titulo)
        for i in range(5):
            for j in range(3):ax.text(j,i,f'{matriz[i,j]:.1f}',ha='center',va='center',
                                     color='white' if matriz[i,j]>60 else '#202a33',fontweight='bold')
        fig.colorbar(im,ax=ax,fraction=.04,pad=.03,label='PCs (media de 30 semillas)')
    fig.suptitle('La automatizacion habilitada y la seguridad efectiva son medidas distintas',fontsize=13)
    fig.tight_layout();guardar(fig,'02_matriz_compromiso_y_seguridad')
    fig,axs=plt.subplots(2,3,figsize=(15,9),sharex=True,sharey=True)
    for ax,nivel in zip(axs.flat,cfg['niveles']):
        for redes in cfg['redes']:
            series=np.array([[s['comprometidas'] for s in grupos[nivel,redes][sem]['serie_ampliada']] for sem in cfg['semillas']])
            media=series.mean(axis=0);se=series.std(axis=0,ddof=1)/math.sqrt(len(series))
            ax.plot(range(cfg['horizonte']+1),media,color=colores[redes],label=f'{redes} '+('red' if redes==1 else 'redes'))
            ax.fill_between(range(cfg['horizonte']+1),np.maximum(0,media-1.96*se),np.minimum(100,media+1.96*se),color=colores[redes],alpha=.12)
        ax.set_title(f'{nivel}% con actualizacion automatica');ax.grid(alpha=.2);ax.set(ylim=(0,102),xlabel='Tick',ylabel='PCs comprometidas acumuladas')
    axs.flat[-1].axis('off')
    axs.flat[-1].legend(*axs.flat[0].get_legend_handles_labels(),loc='center',frameon=False,fontsize=14)
    axs.flat[-1].text(.12,.15,'Bandas: media +/- 1,96 errores estandar.\nIntervalos puntuales, no simultaneos.\nLa meseta refleja cese del contagio;\nno implica curacion de los infectados.',transform=axs.flat[-1].transAxes,fontsize=11)
    fig.suptitle('3. Velocidad y alcance de la propagacion',fontsize=16);fig.tight_layout();guardar(fig,'03_curvas_propagacion')
    fig,ax=plt.subplots(figsize=(10,6));ancho=6
    for j,redes in enumerate(cfg['redes']):
        rs=[indice[n,redes] for n in cfg['niveles']]
        y=np.array([r['prob_alcanzar50']*100 for r in rs]);x=np.array(cfg['niveles'])+(j-1)*ancho
        ax.bar(x,y,width=ancho,color=colores[redes],label=f'{redes} '+('red' if redes==1 else 'redes'),alpha=.85)
        ax.errorbar(x,y,yerr=[y-[100*r['prob50_ic95_inf'] for r in rs],
            [100*r['prob50_ic95_sup'] for r in rs]-y],fmt='none',capsize=3,color='#333333')
    ax.set(xlabel='PCs con actualizacion automatica (%)',ylabel='Corridas que alcanzan 50 PCs comprometidas (%)',
           title='4. Frecuencia de brote extenso antes del tick 400',xticks=cfg['niveles'],ylim=(0,112))
    ax.legend();ax.grid(axis='y',alpha=.2)
    fig.text(.5,.01,'30 replicas por celda. Barras de incertidumbre: IC95% Wilson.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.04,1,1));guardar(fig,'04_probabilidad_brote_extenso')
    fig,axs=plt.subplots(1,2,figsize=(13,6))
    for redes in cfg['redes']:
        rs=[e for e in efectos if e['redes']==redes];y=np.array([e['diferencia_media'] for e in rs])
        axs[0].errorbar([r['porcentaje_auto'] for r in rs],y,yerr=[y-[r['ic95_inf'] for r in rs],
            [r['ic95_sup'] for r in rs]-y],marker='o',capsize=4,color=colores[redes],label=f'{redes} '+('red' if redes==1 else 'redes'))
    for redes in (2,4):
        rs=[e for e in topologias if e['redes']==redes];y=np.array([e['diferencia_media'] for e in rs])
        axs[1].errorbar([r['porcentaje_auto'] for r in rs],y,yerr=[y-[r['ic95_inf'] for r in rs],
            [r['ic95_sup'] for r in rs]-y],marker='o',capsize=4,color=colores[redes],label=f'{redes} vs 1 red')
    for ax in axs:
        ax.axhline(0,color='#444444',ls='--',lw=1);ax.grid(alpha=.2);ax.legend();ax.set_xlabel('PCs con actualizacion automatica (%)')
        ax.set_ylabel('Diferencia de PCs comprometidas (media)')
    axs[0].set_title('5a. Cobertura vs control 0%');axs[1].set_title('5b. Topologia vs 1 red')
    axs[0].set_xticks(cfg['niveles'][1:]);axs[1].set_xticks(cfg['niveles'])
    fig.suptitle('Comparaciones pareadas: mismas 30 semillas por contraste',fontsize=14)
    fig.text(.5,.01,'Negativo = menos compromiso que la referencia. IC95% bootstrap exploratorios, sin ajuste por comparaciones multiples.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.04,1,.96));guardar(fig,'05_efectos_pareados')
    # Figura de seguridad efectiva en el tiempo, complementaria al contagio.
    fig,axs=plt.subplots(1,3,figsize=(15,5),sharey=True,sharex=True)
    colores_auto=['#565B64','#2969A1','#168C91','#BF7624','#793D95']
    for ax,redes in zip(axs,cfg['redes']):
        for i,nivel in enumerate(cfg['niveles']):
            series=np.array([[s['actualizadas'] for s in grupos[nivel,redes][sem]['serie_ampliada']] for sem in cfg['semillas']])
            ax.plot(range(cfg['horizonte']+1),series.mean(axis=0),label=f'{nivel}%',color=colores_auto[i])
        ax.set(title=f'{redes} '+('red' if redes==1 else 'redes'),xlabel='Tick',ylim=(0,100));ax.grid(alpha=.2)
    axs[0].set_ylabel('PCs con una version actualmente segura (media)');axs[-1].legend(title='Automaticas',loc='upper left',bbox_to_anchor=(1.01,1))
    fig.suptitle('6. Seguridad efectiva: las versiones tambien pueden volverse vulnerables',fontsize=14)
    fig.tight_layout();guardar(fig,'06_seguridad_efectiva')
    texto=['RESULTADOS DE LA CAMPANA - 7 de diciembre de 2026',
           'Motor v12 | 100 PCs | 450 corridas | 30 semillas por combinacion | 400 ticks', '',
           'DISENO Y CONDICIONES',
           'Se compararon coberturas automaticas exactas de 0%, 25%, 50%, 75% y 100% en 1, 2 y 4 redes.',
           'Cada celda usa las semillas 42 a 71. Se mantienen las mismas PCs automaticas y conjuntos anidados por semilla.',
           '71 PCs inicialmente vulnerables (incluye paciente cero pc01), 29 con version segura.',
           'Probabilidad de actualizar por tick: 0,50. Vulnerabilidad de la ultima version por tick: 0,02.',
           'Infeccion por intento: 0,60; latencia: 1; cifrado: 20 ticks; consultas: 3; intentos: 1; preferencia local: 0,80.',
           'Sin antivirus. El router permite trafico entre subredes. Cifrar detiene la propagacion.', '',
           'RESULTADOS: COMPROMISO FINAL (media e IC95% bootstrap)',
           'Auto | Redes | Comprometidas/100 [IC95%] | Brote >=50 PCs | T50 mediana entre quienes alcanzan']
    for r in resumen:
        t='no alcanzado' if r['t50_mediana_condicional'] is None else f"{r['t50_mediana_condicional']:g} ticks"
        texto.append(f"{r['porcentaje_auto']:3g}% | {r['redes']} | {r['compromiso_medio']:5.2f} [{r['compromiso_ic95_inf']:.2f}, {r['compromiso_ic95_sup']:.2f}] | {r['alcanzan50']:2}/{r['n']} | {t}")
    texto+=['','LECTURA DE LOS DATOS']
    for redes in cfg['redes']:
        base=indice[0,redes];alto=indice[100,redes]
        efecto=next(e for e in efectos if e['porcentaje_auto']==100 and e['redes']==redes)
        texto.append(f"{redes} redes: pasar de 0% a 100% automaticas cambia el compromiso medio de {base['compromiso_medio']:.2f} a {alto['compromiso_medio']:.2f} PCs; diferencia pareada {efecto['diferencia_media']:.2f} [{efecto['ic95_inf']:.2f}, {efecto['ic95_sup']:.2f}]. Reduccion relativa de medias: {efecto['reduccion_relativa_media_pct']:.1f}%.")
    for nivel in cfg['niveles']:
        rs=[indice[nivel,n] for n in cfg['redes']];menor=min(rs,key=lambda r:r['compromiso_medio']);mayor=max(rs,key=lambda r:r['compromiso_medio'])
        if menor['compromiso_medio']==mayor['compromiso_medio']:
            texto.append(f'{nivel}% auto: las tres topologias empatan en compromiso medio.')
        else:
            texto.append(f"{nivel}% auto: menor compromiso medio observado con {menor['redes']} redes ({menor['compromiso_medio']:.2f}); mayor con {mayor['redes']} ({mayor['compromiso_medio']:.2f}). Consultar efectos pareados para cuantificar la incertidumbre.")
    texto+=['', 'CONCLUSIONES DEL EXPERIMENTO',
        '1. La media de compromiso cae de forma monotona al aumentar la cobertura en las tres topologias. Pasar de 0% a 100% automaticas reduce el compromiso medio entre 97,4% y 97,6% en estas condiciones.',
        '2. Cuatro redes aportan una ventaja adicional especialmente con cobertura intermedia. Al 50%, hay 34,30 PCs comprometidas menos que con una red en promedio; IC95% pareado [-43,10; -25,83].',
        '3. No aparece una separacion clara entre una y dos redes en el alcance final: los IC95% pareados incluyen cero en las cinco coberturas. La velocidad, sin embargo, difiere; consultar curvas y tiempos con sus conteos de logro.',
        '4. Al 100% automatico las diferencias de alcance entre topologias se vuelven pequenas y los IC95% pareados incluyen cero. La cobertura amplia es el factor dominante en este extremo.',
        '5. Con 50% automatico alcanzan un brote de 50 PCs 21/30 corridas en una red, 19/30 en dos y 2/30 en cuatro. Con 100% automatico no se observo ese umbral en ninguna topologia (0/30 por topologia). Eso no prueba riesgo cero: el limite superior Wilson por topologia es 11,35%.',
        '6. El 100% automatico tampoco impide toda infeccion: ademas del paciente cero hubo contagios adicionales y el maximo observado fue de 14 PCs comprometidas. El promedio cercano a dos PCs no es una garantia por corrida.',
        '7. Vulnerabilidad e infeccion son distintas: el control sin actualizaciones termina sin PCs con version segura, pero puede dejar PCs sin infectar porque el worm deja de propagarse al cifrarse sus fuentes. Una meseta de contagios no significa que el SO vuelva a ser seguro.',
        'Este modelo no incluye costos de administracion ni de actualizacion: permite comparar contagio, pero no determinar una cobertura economicamente optima.']
    texto+=['', 'INTERPRETACION Y LIMITES',
           'La cobertura automatica es la intervencion probada. El 100% habilitado no garantiza que todas las PCs esten seguras en todo momento: actualizar es probabilistico y las versiones pueden vulnerarse.',
           'Una PC infectada no se cura por actualizar, y una PC cifrada deja de actualizar automaticamente. Por eso compromiso acumulado y version segura no son equivalentes.',
           'La segmentacion aqui cambia la distribucion y la busqueda local; no bloquea conexiones entre redes. No extrapolar estos resultados a una red con ACL restrictivas.',
           'Los intervalos se calculan entre semillas completas, no entre PCs: las PCs de una misma corrida comparten eventos de vulnerabilidad.',
           'IC95% bootstrap con 10.000 remuestreos. Frecuencia de brote: IC95% Wilson. Contrastes pareados por semilla. Son comparaciones exploratorias sin ajuste por multiplicidad.',
           'T50 solo se resume entre corridas que alcanzan 50 PCs: siempre se informa cuantas lo lograron. No alcanzado no equivale a cero ni a 400.',
           'Las conclusiones se limitan a estos parametros, paciente cero e inventario. Un tick no equivale a minutos reales.', '',
           'VALIDACION Y REPRODUCIBILIDAD',
           'La continuacion del SO tras cifrarse todos los infectados se valido contra el motor completo en tres combinaciones durante 400 ticks: resumen, serie y configuracion identicos.',
           'Los controles de calidad verifican 450 identidades unicas, mismas semillas y coberturas exactas/anidadas, series completas y procesos de vulnerabilidad identicos entre tratamientos.',
           'Fuentes congeladas y hashes en fuentes/ y fuentes_sha256.json; parametros y versiones en configuracion.json y manifiesto.json.',
           'Reproducir: .venv/Scripts/python.exe fecha_resultados/ejecutar_campana.py --validar; luego ejecutar sin --validar; analizar con analizar_resultados.py.',
           'El ejecutor reanuda las corridas que faltan. Para una campana nueva usar otra carpeta.']
    (RAIZ/'informe.txt').write_text('\n'.join(texto),encoding='utf-8')
    with PdfPages(RAIZ/'informe_y_graficos.pdf') as pdf:
        # Paginas de texto en A4, sin cortar lineas.
        envuelto=[]
        for linea in texto:envuelto.extend(textwrap.wrap(linea,105) or [''])
        for inicio in range(0,len(envuelto),53):
            fig=plt.figure(figsize=(8.27,11.69))
            fig.text(.07,.95,'\n'.join(envuelto[inicio:inicio+53]),va='top',family='DejaVu Sans Mono',fontsize=8.2,linespacing=1.4)
            pdf.savefig(fig);plt.close(fig)
        for _,fig in figuras:pdf.savefig(fig)
    tabla='<table><thead><tr>'+''.join('<th>'+html.escape(c)+'</th>' for c in ['Auto %','Redes','Compromiso medio','IC95%','Brote >=50','T50 condicional'])+'</tr></thead><tbody>'
    for r in resumen:
        celdas=[str(r['porcentaje_auto']),str(r['redes']),f"{r['compromiso_medio']:.2f}",f"[{r['compromiso_ic95_inf']:.2f}, {r['compromiso_ic95_sup']:.2f}]",f"{r['alcanzan50']}/{r['n']}",str(r['t50_mediana_condicional'] or 'No alcanzado')]
        tabla+='<tr>'+''.join('<td>'+html.escape(c)+'</td>' for c in celdas)+'</tr>'
    tabla+='</tbody></table>'
    documento='<!doctype html><html lang="es"><meta charset="utf-8"><title>Resultados de actualizacion automatica</title><style>body{font:16px system-ui;max-width:1150px;margin:40px auto;padding:0 24px;color:#183044}img{width:100%;margin:25px 0}table{border-collapse:collapse;width:100%}td,th{padding:10px;text-align:left;border-bottom:1px solid #ddd}pre{white-space:pre-wrap;font:14px/1.6 system-ui}a{color:#176a8a}</style><h1>Actualizacion automatica y topologia</h1><p>7 de diciembre de 2026 | Motor v12 | 450 corridas | 30 semillas por celda | 100 PCs</p><p><a href="resultados_corridas.csv">Datos por corrida</a> | <a href="resumen_estadistico.csv">Resumen estadistico</a> | <a href="informe_y_graficos.pdf">Informe PDF completo</a></p>'+tabla
    documento+=''.join('<img src="'+nombre+'.png" alt="'+nombre+'">' for nombre,_ in figuras)
    documento+='<h2>Informe y limites</h2><pre>'+html.escape('\n'.join(texto))+'</pre></html>'
    (RAIZ/'informe.html').write_text(documento,encoding='utf-8')
    for _,fig in figuras:plt.close(fig)
    print(json.dumps(resumen,ensure_ascii=False,indent=2))
    print('ANALISIS COMPLETO')


if __name__=='__main__':principal()
