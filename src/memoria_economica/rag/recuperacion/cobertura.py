"""Selección explicable por relevancia y cobertura, sin generar conocimiento.

El vocabulario solo traduce términos de búsqueda; las marcas no prueban hechos.
No consulta golds, IDs documentales ni contiene respuestas predefinidas.
"""
from functools import lru_cache
import json
import re
from .lexico import normalizar, VACIAS
from ..ingesta.adquisicion import RAIZ

VOCABULARIO = [
 ('integracion_regional', ['integración regional','regional integration']),
 ('industria', ['industry','industrial development','industrialisation','industrialization','industria','industrial','industrialización','manufacturing']),
 ('reformas', ['economic reforms','reform','reforms','reformas','reforma']),
 ('comercio', ['trade','exports','comercio','exportaciones','imports','importaciones']),
 ('inversion', ['investment','foreign direct investment','inversión','inversiones','FDI']),
 ('competencia', ['competencia','competition','competitive']),
 ('franquismo', ['franquismo','franquista','Franco','Francoist']),
 ('africa', ['África','Africa','africano','africana','African']),
 ('europa', ['Europa','Europe','europeo','europea','European']),
 ('china', ['China','Chinese','chino','chinos','chinas']),
]
ASPECTOS = {
 'causas': (r'caus|factor|origin|por que', ['because','caused','causes','factor','factors','origin','debido','causa']),
 'consecuencias': (r'consecuenc|efecto|impact', ['effect','effects','impact','consequences','result','efecto','consecuencia','consecuencias']),
 'politicas': (r'politic|medida|combat|adopt', ['policy','policies','measures','adopted','introduced','implemented','politica','medidas','adoptaron']),
}


def contiene(texto, alias):
    n = ' '+normalizar(texto)+' '
    return any(' '+normalizar(a)+' ' in n for a in alias)


@lru_cache(maxsize=1)
def grupos():
    ontology = json.loads((RAIZ/'config/ontologia_economica.json').read_text(encoding='utf-8'))
    result = [(e['id'], list(dict.fromkeys(e['alias']+e['terminos']))) for e in ontology['conceptos']]
    return result+VOCABULARIO


@lru_cache(maxsize=256)
def temas(consulta):
    return tuple((key, tuple(aliases)) for key, aliases in grupos() if contiene(consulta, aliases))


def enriquecer(consulta):
    # Dos términos alternativos por concepto, sin repetir toda la ontología.
    words = []
    for _, aliases in temas(consulta):
        alternatives = [a for a in aliases if not contiene(consulta, [a])]
        words.extend(alternatives[:2])
    return consulta+(' — '+'; '.join(dict.fromkeys(words))[:360] if words else '')


def episodios(consulta):
    years = list(dict.fromkeys(re.findall(r'\b(?:19|20)\d{2}\b', consulta)))
    if not re.search(r'compar|diferenc|contrasta',normalizar(consulta)) or len(years) != 2:
        return []
    result = []
    for year in years:
        aliases = [year]
        for _, group in grupos():
            if any(year in a for a in group):
                aliases.extend(a for a in group if not re.search(r'\b(?:19|20)\d{2}\b',a) or year in a)
        result.append((year, aliases))
    return result


def perfil(consulta, texto):
    ts = {key for key, aliases in temas(consulta) if contiene(texto, aliases)}
    es = {key for key, aliases in episodios(consulta) if contiene(texto, aliases)}
    n = normalizar(consulta)
    aspects = {key for key,(trigger,aliases) in ASPECTOS.items() if re.search(trigger,n) and contiene(texto,aliases)}
    return ts, es, aspects


def calidad_ventana(consulta, texto):
    ts, es, aspects = perfil(consulta,texto)
    words = set(normalizar(enriquecer(consulta)).split())-VACIAS
    overlap = len(words & set(normalizar(texto).split()))
    weight=sum(2 if len(aliases[0].split())>1 else 1 for key,aliases in temas(consulta) if key in ts)
    return 3*weight+3*len(es)+len(aspects)+.12*min(12,overlap)


def elegir(consulta, candidatos, top_k, *, texto='texto', score='score_reranker', max_caracteres=None):
    """MMR acotado: cuota documental suave, no veto a un tercer pasaje relevante."""
    remaining = list(candidatos)
    selected, covered, events, aspects, size = [], set(), set(), set(), 0
    while remaining and len(selected)<top_k:
        choices=[]
        for order, row in enumerate(remaining):
            body=row[texto]
            if max_caracteres is not None and size+len(body)>max_caracteres:continue
            terms=set(normalizar(body).split())-VACIAS
            if any(normalizar(body)==normalizar(p[texto]) for p in selected):continue
            if row.get('evidencia_id') is not None and any(row['evidencia_id']==p.get('evidencia_id') and (body in p[texto] or p[texto] in body) for p in selected):continue
            ts, es, asp=perfil(consulta,body)
            similarity=max((len(terms & (set(normalizar(p[texto]).split())-VACIAS))/max(1,len(terms | (set(normalizar(p[texto]).split())-VACIAS))) for p in selected),default=0)
            # Evitar ventanas casi idénticas, no borrar todo pasaje que comparta obra.
            if similarity>.87:continue
            did=row.get('documento_id',row.get('evidencia_id'))
            same=sum(p.get('documento_id',p.get('evidencia_id'))==did for p in selected)
            base=float(row.get(score,0))
            value=base+2*len(es-events)+1.2*len(ts-covered)+.7*len(asp-aspects)-1.4*similarity-.25*max(0,same-2)
            choices.append((value,-order,row,ts,es,asp))
        if not choices:break
        # Reservar soporte para el otro acontecimiento antes de agotar presupuesto
        # con más detalles del primero. Es cobertura de consulta, no cuota de obras.
        missing={key for key,_ in episodios(consulta)}-events
        complementary=[c for c in choices if c[4] & missing]
        if selected and missing and complementary:choices=complementary
        _,_,best,ts,es,asp=max(choices,key=lambda x:(x[0],x[1]))
        selected.append(best);remaining.remove(best);size+=len(best[texto]);covered|=ts;events|=es;aspects|=asp
    return selected


def oraciones(texto):
    """Intervalos literales; conservar siglas, abreviaturas, decimales y notas.

    Ante una abreviatura ambigua se conserva el contexto unido. No se convierte
    una ausencia de mayúscula (habitual en OCR) en pérdida de texto.
    """
    start=0
    abbreviations={'sr','sra','srta','dr','dra','prof','profa','mr','mrs','ms','st',
                   'fig','figs','p','pp','pag','pág','pags','págs','núm','num','no',
                   'vol','vs','etc','aprox','ej','al'}
    for m in re.finditer(r'[.!?]+',texto):
        a,b=m.span()
        if texto[a]=='.':
            if a and b<len(texto) and texto[a-1].isdigit() and texto[b].isdigit():continue
            previous=re.search(r'([\w.]+)\.$',texto[:b])
            token=previous[1] if previous else ''
            if b<len(texto) and (token.casefold() in abbreviations
                or re.fullmatch(r'(?:[A-Za-zÁÉÍÓÚÑ]{1,3}\.)+[A-Za-zÁÉÍÓÚÑ]{1,3}|[A-Za-zÁÉÍÓÚÑ]',token)
                or token in ('EE','UU')):continue
        # La referencia pertenece a la oración, no a una unidad suelta.
        end=b
        trailer=re.match(r'(?:[\)\]”»\"\'])*(?:\s*(?:\[\d+(?:\s*[-,–]\s*\d+)*\]|\(\d+(?:\s*[-,–]\s*\d+)*\)|[⁰¹²³⁴⁵⁶⁷⁸⁹]+))*',texto[b:])
        if trailer:end+=trailer.end()
        before=end
        # Wikipedia conserva separadores de ancho cero tras notas/puntos.
        # Tratarlos como límites sin alterar el texto ni sus offsets.
        while end<len(texto) and texto[end] in '\u200b\u200e\u200f\ufeff':end+=1
        if end<len(texto) and not texto[end].isspace() and end==before:continue
        while start<end and (texto[start].isspace() or texto[start] in '\u200b\u200e\u200f\ufeff'):start+=1
        if start<end:yield start,end
        start=end
    while start<len(texto) and texto[start].isspace():start+=1
    if start<len(texto):yield start,len(texto)


def ventana(texto,consulta,maximo=900,*,solo_narrativo=False):
    sentences=list(oraciones(texto))
    choices=[]
    for i,(a,_) in enumerate(sentences):
        ends=[b for _,b in sentences[i:] if b-a<=maximo]
        if not ends:continue
        for b in sorted(ends,reverse=True):
            body=texto[a:b]
            if len(body)<100:continue
            if solo_narrativo:
                from ..motor.permisos import narrativo_propio
                # El JSONL por palabras puede terminar a mitad de oración.
                # No presentar esa cola como una explicación completa.
                if b==len(texto) and not re.search(r'[.!?][\s\u200b\u200e\u200f\ufeff\]\)"”»⁰¹²³⁴⁵⁶⁷⁸⁹]*$',body):continue
                if not narrativo_propio(body):continue
            choices.append((calidad_ventana(consulta,body),-a,body,a,b))
            break
    if not choices:return '',0,0
    _,_,body,a,b=max(choices)
    return body,a,b
