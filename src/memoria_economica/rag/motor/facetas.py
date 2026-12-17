"""Consultas complementarias derivadas del texto del usuario, sin hechos añadidos."""
import re
from ..almacenamiento.tipos import normalizar_nombre


def aspectos(pregunta):
    """Reutiliza vocabulario de cobertura; las marcas no certifican respaldo."""
    from ..recuperacion.cobertura import ASPECTOS
    n=normalizar_nombre(pregunta);out=[]
    if re.search(r'compar|diferenc|contrasta',n):
        years=list(dict.fromkeys(re.findall(r'\b(?:19|20)\d{2}\b',n)))
        if len(years)==2:
            separated=historicas(pregunta)
            for i,y in enumerate(years):
                query=separated[i] if len(separated)==2 else re.sub(r'\b(?:19|20)\d{2}\b',lambda m:y,n)
                out.append({'id':'periodo:'+y,'consulta':query,'alias':[y]})
    base=re.sub(r'\b(?:causas|consecuencias|politicas|medidas|efectos)\b',' ',n)
    for key,(trigger,aliases) in ASPECTOS.items():
        if re.search(trigger,n):out.append({'id':key,'consulta':base+' '+key+' '+' '.join(aliases[:3]),'alias':aliases})
    if re.search(r'transform|creacion|objetiv|funciones|sistema monetario',n):
        out.append({'id':'instituciones','consulta':pregunta+' objectives functions established monetary system',
                    'alias':['objectives','functions','established','created','monetary system','objetivo','objetivos','funciones','creacion','sistema monetario']})
    return out[:4]

def historicas(pregunta):
    n=normalizar_nombre(pregunta)
    if re.search(r'compar|diferenc|contrasta',n):
        # Restituir el sustantivo omitido: crisis de A y B -> crisis de A/crisis de B.
        match=re.search(r'((?:crisis|guerras?|recesiones?|devaluaciones?)[^\d.!?]{0,55})((?:19|20)\d{2})\s*(?:y|frente a|versus)\s*(?:la de |el de )?((?:19|20)\d{2})',n)
        if match:
            head=match[1].strip()
            return [f'{head} {year}: causas, consecuencias y respuestas económicas' for year in (match[2],match[3])]
    if re.search(r'comercio',n) and re.search(r'inversion',n):
        return [re.sub(r'\b(?:y )?(?:la )?inversion\b','',pregunta,flags=re.I)+' comercio trade',
            re.sub(r'\b(?:el )?comercio(?: y)?\b','',pregunta,flags=re.I)+' inversión investment']
    if 'consecuenc' in n:
        return [pregunta,pregunta+' producción, deuda, comercio y empleo; output debt trade employment']
    return [pregunta]


def entidades_comparadas(pregunta):
    """Separar dos entidades escritas por el usuario; no añadir hechos ni alias."""
    if not re.search(r'compar|diferenc|contrasta',normalizar_nombre(pregunta)):return []
    m=re.search(r'\bentre\s+(.+?)\s+y\s+(.+?)[?¿.]*$',pregunta,re.I)
    if not m:m=re.search(r'\bcompara\s+(.+?)\s+(?:con|frente a|versus)\s+(.+?)[?¿.]*$',pregunta,re.I)
    if not m:return []
    out=[]
    for i,part in enumerate(m.groups()):
        part=re.sub(r'^(?:el|la|los|las)\s+','',part.strip(),flags=re.I).rstrip('?.')
        if len(part)<2:return []
        out.append({'id':'entidad:'+str(i+1),'consulta':part+' '+pregunta,'alias':[part]})
    return out

def temas(texto):
    n=normalizar_nombre(texto)
    patrones={'monetario':r'inflacion|monetar|money|currency|exchange|precios',
        'fiscal':r'deuda|debt|fiscal|tax|presupuesto|borrowing|reparations',
        'productivo':r'produc|industr|output|capital|investment|inversion',
        'comercio':r'trade|comerc|export|import', 'laboral':r'employ|desemple|salari|wage|labour|trabajo',
        'politicas':r'polic|reform|medidas|adopt|implemented'}
    return {k for k,p in patrones.items() if re.search(p,n)}
