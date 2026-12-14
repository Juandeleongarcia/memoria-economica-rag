"""Ventanas de exploración explícitas a partir de acontecimientos catalogados."""
import json
import re
from datetime import datetime
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.cobertura import contiene


def ventana_abierta(pregunta):
    if not re.search(r'durante|posterior|recuperaci[oó]n|evoluci[oó]n|evolucion',pregunta,re.I):return None
    ontology=json.loads((RAIZ/'config/ontologia_economica.json').read_text(encoding='utf-8'))
    periods={tuple(e['periodo']) for e in ontology['conceptos'] if e.get('periodo') and contiene(pregunta,e['alias'])}
    if len(periods)!=1:return None
    start,end=next(iter(periods));since=max(1900,start-1)
    until=min(datetime.now().year,max(end,start+3))
    if re.search(r'posterior|recuperaci[oó]n',pregunta,re.I) and end>start:
        until=min(datetime.now().year,end+3)
    return [str(since),str(until)],('Ventana estadística explícita: año previo al comienzo catalogado y al menos tres posteriores; '
        'no fija la duración real del acontecimiento ni acredita causalidad. Se muestran únicamente los datos disponibles.')
