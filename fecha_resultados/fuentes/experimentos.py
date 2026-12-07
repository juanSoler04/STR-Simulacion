"""Ejecutor sin GUI: artefactos verificables, intentos inmutables y reanudacion."""
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess
import traceback
import csv
import os
from uuid import uuid4
from concurrent.futures import ProcessPoolExecutor, as_completed

from escenarios_red import leer_escenario
from mvp_ransomworm import RedSimpleMVP
from metricas import reconstruir

RAIZ = Path(__file__).resolve().parent
PROCESOS = ['inicializacion','contacto','descubrimiento_local','descubrimiento_destino',
            'seleccion_local','seleccion_destino','cobertura_detector','orden_parcheo',
            'observacion_detector','ruido_detector']
PARAMETROS = dict(prob_vulnerabilidad=.4, prob_infeccion=.6, tiempo_t=3,
                  latencia=1, propaga_cifrado=False, prob_vulnerabilidad_so=.02,
                  prob_actualizacion=.5, proporcion_actualizacion_automatica=.5)
PERMITIDOS = set(PARAMETROS) | {'perfil','defensa','propagacion','prob_defensa_it','proporcion_desactualizadas'}


def canonico(dato):
    return json.dumps(dato, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def huella(dato):
    return hashlib.sha256(canonico(dato).encode('utf-8')).hexdigest()


def guardar(ruta, dato):
    ruta = Path(ruta)
    temporal = ruta.with_name(ruta.name + '.' + uuid4().hex + '.parcial')
    try:
        with temporal.open('x', encoding='utf-8', newline='\n') as f:
            f.write(canonico(dato) + '\n')
            f.flush(); os.fsync(f.fileno())
        # Publicacion atomica y exclusiva en el mismo volumen; nunca reemplaza un archivo.
        os.link(temporal, ruta)
    finally:
        temporal.unlink(missing_ok=True)


def cargar(ruta):
    return json.loads(Path(ruta).read_text(encoding='utf-8-sig'))


def fuentes():
    archivos = [*RAIZ.glob('*.py'), *RAIZ.glob('requirements*.txt'), RAIZ/'.gitignore',
                *RAIZ.joinpath('test').glob('*.py'), *RAIZ.joinpath('herramientas').glob('*.py'),
                *RAIZ.joinpath('escenarios').rglob('*.json'), *RAIZ.joinpath('campanas').rglob('*.json'),
                *RAIZ.joinpath('docs').glob('*.md')]
    return {p.relative_to(RAIZ).as_posix(): p.read_bytes() for p in sorted(archivos)}


def entorno():
    def git(*args):
        try:
            r = subprocess.run(['git', *args], cwd=RAIZ, capture_output=True)
        except OSError:
            return None
        return r.stdout.decode('utf-8', errors='replace') if r.returncode == 0 else None
    return dict(python=platform.python_version(), plataforma=platform.platform(),
        dependencias=sorted(f'{d.metadata["Name"]}=={d.version}' for d in importlib.metadata.distributions()),
        git_head=git('rev-parse','HEAD'), git_status=git('status','--short'),
        git_diff=git('diff','--binary','HEAD'))


def preparar_plan(especificacion, base):
    """Congela contenido de escenarios; errores de un caso se conservan por corrida."""
    s = deepcopy(especificacion)
    if (not isinstance(s, dict) or set(s)-{'version','id','horizonte','semillas','casos'} or
            s.get('version') != 1 or type(s.get('version')) is not int or
            not isinstance(s.get('id'), str) or not s['id'].strip() or
            type(s.get('horizonte')) is not int or s['horizonte'] < 0 or
            not isinstance(s.get('semillas'), list) or not s['semillas'] or
            any(type(n) is not int for n in s['semillas']) or len(set(s['semillas'])) != len(s['semillas']) or
            not isinstance(s.get('casos'), list) or not s['casos']):
        raise ValueError('Especificacion de campana invalida.')
    ids = set()
    for caso in s['casos']:
        if (not isinstance(caso, dict) or set(caso)-{'id','escenario','parametros','paciente_cero','semilla_paciente'} or
                not isinstance(caso.get('id'), str) or not caso['id'].strip() or caso['id'] in ids or
                'escenario' not in caso or not isinstance(caso.get('parametros',{}),dict) or
                set(caso.get('parametros',{}))-PERMITIDOS or
                caso.get('paciente_cero','declarado') not in ('declarado','sorteado') or
                ('semilla_paciente' in caso and type(caso['semilla_paciente']) is not int)):
            raise ValueError('Caso invalido, duplicado o parametro desconocido.')
        ids.add(caso['id'])
        if isinstance(caso['escenario'], str):
            try:
                caso['escenario'] = cargar(Path(base)/caso['escenario'])
            except (OSError, ValueError) as e:
                caso['error_entrada'] = dict(tipo=type(e).__name__, mensaje=str(e))
    return s


def materializar(caso, semilla, horizonte, optimizar_red=True):
    if 'error_entrada' in caso:
        raise ValueError(f"Escenario ilegible: {caso['error_entrada']}")
    c = leer_escenario(caso['escenario'])
    semilla_paciente = caso.get('semilla_paciente', semilla)
    if caso.get('paciente_cero','declarado') == 'sorteado':
        orden = sorted(p['id'] for p in c['equipos'])
        # Misma funcion por evento que el motor, con un espacio de nombres propio.
        def clave(n):
            datos = json.dumps([RedSimpleMVP.VERSION_ALEATORIA, semilla_paciente, 'paciente_cero', n],
                               ensure_ascii=True, separators=(',', ':'))
            return hashlib.sha256(datos.encode()).hexdigest()
        elegido = min(orden, key=lambda n: (clave(n), n))
        for p in c['equipos']:
            p['estado']['infeccion'] = 'PROPAGANDO' if p['id'] == elegido else 'LIMPIO'
    p = {**PARAMETROS, **deepcopy(caso.get('parametros', {}))}
    m = RedSimpleMVP(escenario=c, seed=semilla, optimizar_red=optimizar_red, **p)
    return m, configuracion_efectiva(m, horizonte, caso.get('paciente_cero','declarado'),
                                     semilla_paciente if caso.get('paciente_cero')=='sorteado' else None)


def configuracion_efectiva(m, horizonte, modo='declarado', semilla_paciente=None):
    return dict(escenario=deepcopy(m.G.graph['escenario']), defensa_automatica=False,
        modelo_vulnerabilidad='version_sistema_operativo', parametros={k:getattr(m,k)
        for k in ['prob_vulnerabilidad','prob_infeccion','latencia','propaga_cifrado',
                  'prob_vulnerabilidad_so','prob_actualizacion','proporcion_actualizacion_automatica','proporcion_desactualizadas']},
        tiempo_t={n:pc.tiempo_t for n,pc in m.equipos().items()}, horizonte=horizonte,
        semilla=m.semilla, paciente_cero=dict(modo=modo,
            semilla=semilla_paciente,
            equipos=[n for n,p in m.historia[0]['equipos'].items() if p['infeccion'] in {'LATENTE','PROPAGANDO'}]),
        semillas_procesos={nombre:dict(semilla_raiz=m.semilla, clave_proceso=nombre,
            version=RedSimpleMVP.VERSION_ALEATORIA) for nombre in PROCESOS},
        version_modelo=RedSimpleMVP.VERSION, version_aleatoria=RedSimpleMVP.VERSION_ALEATORIA)


def verificar_completa(intento, identidad=None, hash_campana=None):
    manifiesto = cargar(intento/'manifiesto.json')
    if manifiesto.get('estado') != 'completa': return False
    if ((identidad is not None and manifiesto.get('identidad') != identidad) or
            (hash_campana is not None and manifiesto.get('hash_campana') != hash_campana)):
        raise ValueError('La corrida pertenece a otra solicitud o campana.')
    if set(manifiesto['archivos']) != {'configuracion.json','estados.json','eventos.jsonl',
            'serie.json','serie.csv','resumen.json','pendientes.json'}:
        raise ValueError('Manifiesto completo sin todos los artefactos requeridos.')
    for nombre, sha in manifiesto['archivos'].items():
        ruta = intento/nombre
        if not ruta.is_file() or hashlib.sha256(ruta.read_bytes()).hexdigest() != sha:
            raise ValueError(f'Corrida completa alterada: {ruta}')
    if huella(cargar(intento/'configuracion.json')) != manifiesto['hash_configuracion']:
        raise ValueError('Hash de configuracion inconsistente.')
    return True


def ejecutar_intento(ruta, caso, semilla, horizonte, identidad, hash_campana):
    ruta.mkdir()
    try:
        m, efectivo = materializar(caso, semilla, horizonte)
        guardar(ruta/'configuracion.json',efectivo)
        # Horizonte fijo: nunca se acorta por pausa GUI o extincion.
        for _ in range(horizonte): m.step()
        resumen = exportar_modelo(m, efectivo, ruta, identidad, hash_campana)
        return dict(estado='completa', resumen=resumen)
    except Exception as e:
        guardar(ruta/'error.json', dict(tipo=type(e).__name__, mensaje=str(e), traceback=traceback.format_exc()))
        guardar(ruta/'manifiesto.json', dict(estado='error', identidad=identidad, hash_campana=hash_campana))
        return dict(estado='error', tipo=type(e).__name__, mensaje=str(e))


def exportar_modelo(m, efectivo, ruta, identidad, hash_campana):
    """Publica los mismos ocho artefactos desde CLI o GUI en una carpeta vacia."""
    ruta=Path(ruta)
    existentes={p.name for p in ruta.iterdir()}
    if existentes-{'configuracion.json'}:raise ValueError('La carpeta de exportacion debe estar vacia.')
    if existentes and cargar(ruta/'configuracion.json')!=efectivo:raise ValueError('Configuracion existente distinta.')
    if efectivo['horizonte']!=m.tick:raise ValueError('El horizonte exportado debe coincidir con el historial.')
    serie,resumen=reconstruir(efectivo['escenario'],m.historia,m.eventos)
    if not existentes:guardar(ruta/'configuracion.json',efectivo)
    guardar(ruta/'estados.json',m.historia)
    with (ruta/'eventos.jsonl').open('x',encoding='utf-8',newline='\n') as f:
        for indice,e in enumerate(m.eventos):f.write(canonico(dict(e,indice=indice))+'\n')
    guardar(ruta/'serie.json',serie)
    with (ruta/'serie.csv').open('x',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(serie[0]));w.writeheader();w.writerows(serie)
    guardar(ruta/'resumen.json',resumen)
    guardar(ruta/'pendientes.json',dict(eventos=m.programados,defensa=m.defensor.instantanea(),
                                      hay_actividad_pendiente=m.hay_actividad_pendiente))
    archivos={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(ruta.iterdir())}
    guardar(ruta/'manifiesto.json',dict(estado='completa',identidad=identidad,
        hash_campana=hash_campana,hash_configuracion=huella(efectivo),archivos=archivos))
    return resumen


def resolver_corrida(salida, caso, semilla, horizonte, hash_campana):
    salida=Path(salida)
    rid=huella(dict(caso=caso,semilla=semilla,horizonte=horizonte))
    raiz=salida/'corridas'/rid; raiz.mkdir(parents=True,exist_ok=True)
    intentos=sorted(p for p in raiz.iterdir() if p.is_dir() and p.name.startswith('intento-'))
    try:
        completa=next((p for p in intentos if (p/'manifiesto.json').exists()
                       and verificar_completa(p,rid,hash_campana)),None)
        if completa:
            ruta=completa
            resultado=dict(estado='completa',reutilizada=True,resumen=cargar(completa/'resumen.json'))
        else:
            ruta=raiz/f'intento-{len(intentos)+1:04d}'
            resultado=dict(ejecutar_intento(ruta,caso,semilla,horizonte,rid,hash_campana),reutilizada=False)
    except (OSError,ValueError,KeyError) as e:
        ruta=raiz
        resultado=dict(estado='error_integridad',tipo=type(e).__name__,mensaje=str(e))
    return dict(caso=caso['id'],semilla=semilla,id=rid,ruta=ruta.relative_to(salida).as_posix(),**resultado)


def ejecutar_campana(especificacion, salida, base=RAIZ, trabajadores=1, progreso=None):
    if type(trabajadores) is not int or not 1 <= trabajadores <= 4:
        raise ValueError('trabajadores debe estar entre 1 y 4.')
    plan = preparar_plan(especificacion, base)
    salida = Path(salida)
    codigo = fuentes()
    hashes = {n:hashlib.sha256(b).hexdigest() for n,b in codigo.items()}
    env = entorno()
    identidad = dict(plan=plan, fuentes=hashes, entorno={k:env[k] for k in ('python','plataforma','dependencias')})
    hash_campana = huella(identidad)
    salida.mkdir(parents=True, exist_ok=True)
    candado = salida/'.lock'
    with candado.open('x',encoding='utf-8') as f: f.write(datetime.now(timezone.utc).isoformat())
    try:
        manifiesto = salida/'manifiesto.json'
        if manifiesto.exists():
            anterior = cargar(manifiesto)
            if (anterior['hash_campana'] != hash_campana or
                    huella(anterior['identidad']) != hash_campana):
                raise ValueError('La campana, fuentes o entorno cambiaron; usar otra carpeta de salida.')
            for n, sha in anterior['identidad']['fuentes'].items():
                if hashlib.sha256((salida/anterior['directorio_fuentes']/n).read_bytes()).hexdigest() != sha:
                    raise ValueError('Copia de fuentes alterada.')
        else:
            # Manifiesto al final: una captura de fuentes parcial nunca se confunde con completa.
            if (salida/'corridas').exists():
                raise ValueError('Falta el manifiesto de una campana con corridas; preservar y revisar la carpeta.')
            archivo_fuentes = 'fuentes'
            indice = 1
            while (salida/archivo_fuentes).exists():
                indice += 1
                archivo_fuentes = f'fuentes-{indice:04d}'
            for n, b in codigo.items():
                ruta = salida/archivo_fuentes/n; ruta.parent.mkdir(parents=True,exist_ok=True)
                with ruta.open('xb') as f: f.write(b)
            guardar(manifiesto, dict(version_formato=1, hash_campana=hash_campana,
                identidad=identidad, entorno=env, directorio_fuentes=archivo_fuentes,
                creado_utc=datetime.now(timezone.utc).isoformat()))
        tareas=[(str(salida),caso,semilla,plan['horizonte'],hash_campana)
                for caso in plan['casos'] for semilla in plan['semillas']]
        filas=[None]*len(tareas)
        if trabajadores == 1:
            for i,tarea in enumerate(tareas):
                filas[i]=resolver_corrida(*tarea)
                if progreso: progreso(i+1,len(tareas),filas[i])
        else:
            with ProcessPoolExecutor(max_workers=trabajadores) as pool:
                pendientes={pool.submit(resolver_corrida,*tarea):i for i,tarea in enumerate(tareas)}
                for terminadas,futuro in enumerate(as_completed(pendientes),1):
                    i=pendientes[futuro]
                    filas[i]=futuro.result()
                    if progreso: progreso(terminadas,len(tareas),filas[i])
        reportes = salida/'reportes'; reportes.mkdir(exist_ok=True)
        informe = dict(hash_campana=hash_campana, corridas=filas,
            completas=sum(f['estado']=='completa' for f in filas),
            errores=sum(f['estado']!='completa' for f in filas))
        guardar(reportes/f'{len(list(reportes.glob("*.json")))+1:04d}.json', informe)
        return informe
    finally:
        candado.unlink()
