"""Ventanas de exploración explícitas a partir de acontecimientos catalogados."""
import json
import re
from datetime import datetime
from ..ingesta.adquisicion import RAIZ
from ..recuperacion.cobertura import contiene


def intervalo_explicito(pregunta):
    """Prioridad del intervalo escrito frente a fechas sueltas de sucesos."""
    year=r'((?:19|20)\d{2})'
    patterns=[r'\bentre\s+(?:el\s+)?'+year+r'\s+y\s+(?:el\s+)?'+year,
              r'\bdesde\s+(?:el\s+)?'+year+r'\s+(?:hasta|a)\s+(?:el\s+)?'+year,
              r'\bde(?:l)?\s+'+year+r'\s+a(?:l)?\s+'+year,
              r'\b'+year+r'\s*[–—-]\s*'+year+r'\b']
    matches=[m for p in patterns for m in re.finditer(p,pregunta,re.I)]
    return list(max(matches,key=lambda m:m.start()).groups()) if matches else None


def intervalo_hasta_disponible(pregunta):
    """Detecta un extremo abierto; la fecha final se resolverá en SQLite."""
    n=pregunta.lower()
    m=re.search(r'\bdesde\s+(?:el\s+)?((?:19|20)\d{2})\b.*?\b(?:actualidad|presente|hoy|[uú]ltimo dato(?: disponible)?)\b',n)
    return m[1] if m else None


def consulta_documental(pregunta):
    """Separar cláusulas estadísticas, sin introducir información externa."""
    parts=re.split(r'\by\s+(?:analiza|calcula|muestra|representa|compara)\s+(?:la\s+)?(?:evoluci[oó]n|tasa|serie|variaci[oó]n|crecimiento)\b',pregunta,maxsplit=1,flags=re.I)
    if len(parts)>1 and parts[0].strip():return parts[0].strip(' .?¿')
    parts=re.split(r'\by\s+(?:explica|contextualiza|analiza)\b',pregunta,maxsplit=1,flags=re.I)
    return parts[1].strip() if len(parts)>1 else pregunta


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
