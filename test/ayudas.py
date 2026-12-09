"""Rangos acotados para probar descubrimiento determinista sin precargar PCs."""
from source.escenarios_red import leer_escenario


def contactos_conocidos(escenario):
    """Escanear todos los endpoints en un tick; el contagio requiere otro tick."""
    config = leer_escenario(escenario)
    pcs = config['equipos']
    return dict(presupuesto_descubrimiento=len(pcs), presupuesto_intentos=len(pcs) - 1,
                redes_descubrimiento=[ip+'/32' for ip in sorted({
                    p['interfaces'][0]['ip'].split('/')[0] for p in pcs})], conocimiento_inicial=[])
