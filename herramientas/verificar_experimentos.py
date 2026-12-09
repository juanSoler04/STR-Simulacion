"""Aceptacion del paso 8: repeticion exacta, reanudacion y errores diferenciados."""
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source.experimentos import RAIZ, cargar, ejecutar_campana, guardar
from source.metricas import reconstruir


def main():
    spec=cargar(RAIZ/'campanas/control_paso8.json')
    salida=RAIZ/'docs/evidencia/paso8/campana'
    if salida.exists(): raise FileExistsError('La evidencia ya existe; conservarla.')
    primero=ejecutar_campana(spec,salida,RAIZ/'campanas')
    assert (primero['completas'],primero['errores'])==(4,2)
    comparados=[]
    with tempfile.TemporaryDirectory() as tmp:
        segundo=ejecutar_campana(spec,Path(tmp)/'replica',RAIZ/'campanas')
        for a,b in zip(primero['corridas'],segundo['corridas']):
            assert a['estado']==b['estado']
            if a['estado']!='completa': continue
            carpeta=salida/a['ruta']; otra=Path(tmp)/'replica'/b['ruta']
            for nombre in ['configuracion.json','eventos.jsonl','estados.json','serie.json','serie.csv','resumen.json']:
                assert (carpeta/nombre).read_bytes()==(otra/nombre).read_bytes(),nombre
            import json
            eventos=[json.loads(linea) for linea in (carpeta/'eventos.jsonl').read_text(encoding='utf-8').splitlines()]
            serie,resumen=reconstruir(cargar(carpeta/'configuracion.json')['escenario'],cargar(carpeta/'estados.json'),eventos)
            assert resumen==cargar(carpeta/'resumen.json')
            assert serie==cargar(carpeta/'serie.json')
            comparados.append(a['id'])
    reanudado=ejecutar_campana(spec,salida,RAIZ/'campanas')
    assert sum(c.get('reutilizada',False) for c in reanudado['corridas'])==4
    assert reanudado['errores']==2
    assert 'tkinter' not in sys.modules
    guardar(salida.parent/'validaciones.json',dict(corridas_identicas=comparados,
        completas=4,errores_esperados=2,reutilizadas=4,metricas_reconstruidas=True,importa_tkinter=False))
    print('4 corridas identicas, 4 reutilizadas, 2 errores esperados; metricas reconstruidas; sin Tkinter.')


if __name__=='__main__': main()
