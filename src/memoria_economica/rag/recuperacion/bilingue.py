"""Plan léxico local de propósito general: FreeDict completo, sin respuestas gold."""
import hashlib
import json
import re
from ..ingesta.adquisicion import RAIZ
from .lexico import normalizar,VACIAS,literal

VACIAS_BUSQUEDA=VACIAS|set('afecto afectaron afectan papel relacion relaciones durante anos decada caracterizo tuvieron tuvo cambio cambios principal principales contribuyo condiciono explican impacto efectos factores politicas medidas'.split())

def variantes(palabra):
    values=[palabra]
    if palabra.endswith('es') and len(palabra)>5:values.append(palabra[:-2])
    if palabra.endswith('s') and len(palabra)>4:values.append(palabra[:-1])
    for w in list(values):
        if w.endswith('a'):values.append(w[:-1]+'o')
    return list(dict.fromkeys(values))

class PlanificadorBilingue:
    def __init__(self,config_path=None):
        config=json.loads((config_path or RAIZ/'config/lexico_bilingue.json').read_text(encoding='utf-8'));path=RAIZ/config['ruta']
        if hashlib.sha256(path.read_bytes()).hexdigest()!=config['sha256_indice']:raise ValueError('Recurso lingüístico alterado')
        self.lexico=json.loads(path.read_text(encoding='utf-8'));self.config=config
        self.alias=json.loads((RAIZ/'config/alias_recuperacion.json').read_text(encoding='utf-8'))['grupos']

    def plan(self,pregunta):
        if not isinstance(pregunta,str) or not pregunta.strip() or not 1<=len(pregunta)<=1600 or '\x00' in pregunta:raise ValueError('Consulta inválida')
        n=normalizar(pregunta);groups=[];english=[];covered=set()
        # Expresiones editoriales existentes, sin añadir alias desde la evaluación.
        for aliases in sorted(self.alias,key=lambda a:-max(map(len,a))):
            hits=[normalizar(a) for a in aliases if ' '+normalizar(a)+' ' in ' '+n+' ']
            if hits:
                g=list(dict.fromkeys(normalizar(a) for a in aliases));groups.append(g[:6]);covered.update(' '.join(hits).split())
                english.extend(g[1:3])
        tokens=[w for w in n.split() if len(w)>2 and w not in VACIAS_BUSQUEDA and w not in covered]
        for word in dict.fromkeys(tokens):
            alternatives=[]
            for form in variantes(word):
                if form in self.lexico:
                    alternatives.extend(normalizar(v) for v in self.lexico[form] if 1<=len(normalizar(v).split())<=4)
                    if alternatives:break
            alternatives=list(dict.fromkeys(v for v in alternatives if v and v not in VACIAS_BUSQUEDA))[:3]
            groups.append(list(dict.fromkeys([word,*alternatives])))
            english.extend(alternatives[:2] or [word])
        groups=list({tuple(g):g for g in groups}.values())[:16]
        translated=' '.join(dict.fromkeys(english))[:420]
        queries=list(dict.fromkeys([pregunta,translated])) if translated else [pregunta]
        years=re.findall(r'\b(?:19|20)\d{2}\b',pregunta)
        if len(set(years))==2 and re.search(r'compar|diferenc|contrasta',n):
            for y in dict.fromkeys(years):
                # Separar episodios sin asignar nombres o hechos que no estén en la pregunta.
                base=re.sub(r'\b(?:19|20)\d{2}\b','',translated or n)
                queries.append(base+' '+y)
        return {'consultas':queries[:4],'grupos':groups,'anos_explicitos':list(dict.fromkeys(years)),
                'traduccion':'expansión de términos, no traducción oracional ni afirmación histórica',
                'recurso_revision':self.config['revision']}

def expresion_or(groups):
    return ' OR '.join('('+' OR '.join(literal(w) for w in group)+')' for group in groups if group)
