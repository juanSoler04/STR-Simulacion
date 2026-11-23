"""Caches declaradas solo para aislar pruebas de estados, red y politica."""
from escenarios_red import leer_escenario


def contactos_conocidos(escenario):
    """Conocimiento completo EXPLICITO en pruebas; nunca usado por el motor."""
    config = leer_escenario(escenario)
    pcs = config['equipos']
    return dict(presupuesto_descubrimiento=0, presupuesto_intentos=len(pcs) - 1,
                conocimiento_inicial=[dict(origen=p['id'], direcciones=sorted({
                    otro['interfaces'][0]['ip'].split('/')[0] for otro in pcs
                    if otro['interfaces'][0]['ip'] != p['interfaces'][0]['ip']})) for p in pcs])
