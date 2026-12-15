"""Equivalencias de representación, sin convertir unidades ni calcular cifras."""
from decimal import Decimal,InvalidOperation
import re

def atomos(texto):
    t=texto.casefold()
    t=re.sub(r'\bper\s+cent\.?|\bpor\s+ciento\b','%',t)
    t=re.sub(r'\bpuntos?\s+porcentuales?\b','pp',t)
    # Desarrollar años abreviados antes de interpretar el guion como intervalo.
    def years(m):
        a,b=m.groups();full=a[:2]+b
        return a+' '+full if int(full)>=int(a) else m[0]
    t=re.sub(r'\b((?:18|19|20)\d{2})\s*[-–—]\s*(\d{2})(?!\d)',years,t)
    number=r'(\d+(?:[.,]\d+)?)'
    t=re.sub(r'\b(?:between|entre)\s+'+number+r'\s+(?:and|y)\s+'+number+r'\s*(%|pp)',r'\1\3 \2\3',t)
    t=re.sub(number+r'\s*[-–—]\s*'+number+r'\s*(%|pp)',r'\1\3 \2\3',t)
    t=re.sub(r'(?<=\d)[-–—](?=\d)',' ',t)
    result=set()
    for m in re.finditer(r'(?<![\w.])([+-]?\d+(?:[.,]\d+)*)(?:\s*(%|pp)\b|\s*(%))?',t):
        raw=m[1];unit=m[2] or m[3] or ''
        # Decimal simple; miles/formatos ambiguos no se reinterpretan.
        if raw.count(',')+raw.count('.')<=1:
            try:raw=format(Decimal(raw.replace(',','.')).normalize(),'f')
            except InvalidOperation:pass
        result.add((raw,unit))
    return result

def numeros_equivalentes(afirmacion,cita):
    return atomos(afirmacion).issubset(atomos(cita))
