"""Corridas y campanas sin Tkinter; rutas de escenarios relativas al JSON de campana."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from source.experimentos import ejecutar_campana, cargar


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modo = p.add_mutually_exclusive_group(required=True)
    modo.add_argument('--campana',type=Path)
    modo.add_argument('--escenario',type=Path)
    p.add_argument('--salida',required=True,type=Path)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--ticks',type=int,default=12)
    p.add_argument('--trabajadores',type=int,default=1)
    p.add_argument('--paciente-cero',choices=('declarado','sorteado'),default='declarado')
    args=p.parse_args()
    try:
        if args.campana:
            spec=cargar(args.campana); base=args.campana.resolve().parent
        else:
            spec=dict(version=1,id='individual',horizonte=args.ticks,semillas=[args.seed],
                casos=[dict(id='individual',escenario=str(args.escenario.resolve()),paciente_cero=args.paciente_cero)])
            base=Path.cwd()
        informe=ejecutar_campana(spec,args.salida,base,trabajadores=args.trabajadores)
    except (OSError,ValueError,KeyError) as e:
        p.exit(2,f'{type(e).__name__}: {e}\n')
    print(json.dumps(dict(completas=informe['completas'],errores=informe['errores'],
        reutilizadas=sum(c.get('reutilizada',False) for c in informe['corridas']),
        salida=str(args.salida.resolve())),ensure_ascii=False,indent=2))
    return 1 if informe['errores'] else 0


if __name__=='__main__': sys.exit(main())
