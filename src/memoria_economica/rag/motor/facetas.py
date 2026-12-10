"""Ensayo de descomposición: no activado en producción tras la evaluación 5A.

El checkpoint 529f896 conserva su integración experimental. Sin respuestas fijas.
"""
import re
from ..almacenamiento.tipos import normalizar_nombre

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

def temas(texto):
    n=normalizar_nombre(texto)
    patrones={'monetario':r'inflacion|monetar|money|currency|exchange|precios',
        'fiscal':r'deuda|debt|fiscal|tax|presupuesto|borrowing|reparations',
        'productivo':r'produc|industr|output|capital|investment|inversion',
        'comercio':r'trade|comerc|export|import', 'laboral':r'employ|desemple|salari|wage|labour|trabajo',
        'politicas':r'polic|reform|medidas|adopt|implemented'}
    return {k for k,p in patrones.items() if re.search(p,n)}
