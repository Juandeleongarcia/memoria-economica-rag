"""Plan léxico local de propósito general: FreeDict completo, sin respuestas gold."""
import hashlib
import json
import re
from datetime import datetime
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

def periodos_textuales(texto):
    """Decenios lingüísticos; conservar ambigüedad de siglo, sin fechar acontecimientos."""
    n=normalizar(texto);periods=[]
    for year in re.findall(r'\b((?:19|20)\d0)s\b',n):periods.append((int(year),int(year)+9))
    nombres={'veinte':20,'treinta':30,'cuarenta':40,'cincuenta':50,'sesenta':60,'setenta':70,'ochenta':80,'noventa':90}
    for name,value in nombres.items():
        if re.search(r'\b(?:anos|decada de los) '+name+r'\b',n):
            for century in (1900,2000):
                if century+value<=datetime.now().year:periods.append((century+value,century+value+9))
    for y in re.findall(r'\b(?:anos|decada de) ((?:19|20)\d0)\b',n):periods.append((int(y),int(y)+9))
    if not periods:periods=[(int(y),int(y)) for y in re.findall(r'\b(?:19|20)\d{2}\b',n)]
    return list(dict.fromkeys(periods))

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
        stop=VACIAS_BUSQUEDA-{'politicas','medidas'} if self.config.get('version',1)>=2 else VACIAS_BUSQUEDA
        tokens=[w for w in n.split() if len(w)>2 and w not in stop and w not in covered]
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
                if self.config.get('version',1)>=2:
                    separate=[]
                    for g in groups:
                        dated=set(re.findall(r'\b(?:19|20)\d{2}\b',' '.join(g)))
                        if dated and y not in dated:continue
                        separate.extend(g[:3])
                    base=re.sub(r'\b(?:19|20)\d{2}\b','',' '.join(separate))[:380]
                else:base=re.sub(r'\b(?:19|20)\d{2}\b','',translated or n)
                queries.append(base+' '+y)
        elif self.config.get('version',1)>=2:
            if re.search(r'caus|factor|origin',n) and re.search(r'politic|medida|combat',n):
                queries.extend([translated+' causes origins factors',translated+' policy response measures adopted'])
            elif re.search(r'cambio|evoluc|transform',n):queries.append(translated+' transition evolution changes')
        return {'consultas':queries[:4],'grupos':groups,'anos_explicitos':list(dict.fromkeys(years)),
                'periodos_textuales_alternativos':periodos_textuales(pregunta),
                'traduccion':'expansión de términos, no traducción oracional ni afirmación histórica',
                'recurso_revision':self.config['revision']}

def expresion_or(groups):
    return ' OR '.join('('+' OR '.join(literal(w) for w in group)+')' for group in groups if group)
