"""Estadistica reproducible sobre replicas, sin tratar ticks como muestras."""
from math import log, sqrt
from statistics import NormalDist
import numpy as np
from scipy.stats import t as student


def wilson(exitos, n, confianza=.95):
    if n < 1 or not 0 <= exitos <= n:
        raise ValueError('Conteo binomial invalido.')
    z = NormalDist().inv_cdf((1+confianza)/2)
    p = exitos/n
    d = 1+z*z/n
    centro = (p+z*z/(2*n))/d
    radio = z*sqrt(p*(1-p)/n+z*z/(4*n*n))/d
    return max(0.,centro-radio), min(1.,centro+radio)


def describir(valores):
    x = np.asarray(valores, dtype=float)
    if not len(x) or not np.isfinite(x).all():
        raise ValueError('Muestra vacia o no finita.')
    return dict(n=len(x), media=float(x.mean()), desvio=float(x.std(ddof=1)) if len(x)>1 else None,
                minimo=float(x.min()), p05=float(np.quantile(x,.05)),
                p25=float(np.quantile(x,.25)), mediana=float(np.median(x)),
                p75=float(np.quantile(x,.75)), p95=float(np.quantile(x,.95)), maximo=float(x.max()))


def diferencia_pareada(a, b, binaria=False):
    """B-A por semilla: t de Student; Hoeffding finito para Bernoulli pareadas."""
    if set(a) != set(b) or len(a)<2:
        raise ValueError('Se requieren semillas iguales y al menos dos pares.')
    d = np.array([b[s]-a[s] for s in sorted(a)],dtype=float)
    media = float(d.mean())
    if binaria:
        # Cada diferencia esta en [-1,1]; cota bilateral sin aproximacion normal.
        radio = sqrt(2*log(40)/len(d))
        inferior,superior=max(-1.,media-radio),min(1.,media+radio)
        metodo='Hoeffding bilateral 95%, diferencias en [-1,1]'
    else:
        radio=float(student.ppf(.975,len(d)-1)*d.std(ddof=1)/sqrt(len(d)))
        inferior,superior=media-radio,media+radio
        metodo='t de Student pareada 95%; aproximacion sobre replicas'
    return dict(n=len(d),diferencia=media,inferior=inferior,superior=superior,metodo=metodo)


def supervivencia(tiempos, horizonte):
    """Kaplan-Meier para primer evento; None es censura administrativa a T."""
    if not tiempos or any(t is not None and not 0 <= t <= horizonte for t in tiempos):
        raise ValueError('Tiempos invalidos.')
    riesgo=len(tiempos); supervivencia=1.; filas=[]; mediana=None
    for t in sorted({t for t in tiempos if t is not None} | {horizonte}):
        if not riesgo:break
        eventos=sum(x==t for x in tiempos if x is not None)
        censuras=sum(x is None for x in tiempos) if t==horizonte else 0
        supervivencia *= 1-eventos/riesgo
        filas.append(dict(tick=t,en_riesgo=riesgo,eventos=eventos,censuras=censuras,supervivencia=supervivencia))
        if mediana is None and supervivencia <= .5:mediana=t
        riesgo -= eventos+censuras
    return dict(n=len(tiempos),observados=sum(t is not None for t in tiempos),
                censurados=sum(t is None for t in tiempos),mediana_km=mediana,tabla=filas)
