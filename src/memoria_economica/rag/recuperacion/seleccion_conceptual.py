"""Selección de extractos por conceptos de consulta y título real, sin golds."""
from collections import Counter
import math
import re
from .lexico import normalizar,literal,VACIAS
from .cobertura import perfil
from .bilingue import periodos_textuales

def menciona(texto,terms):
    n=normalizar(texto)
    return any(re.search(r'(?<!\w)'+re.escape(t)+(r'\w*' if len(t)>=4 and ' ' not in t else '')+r'(?!\w)',n) for t in terms)

def elegir_por_conceptos(units,q,plan,r,policy,maximo=3200):
    from .jerarquica import elegibles
    docs=tuple(elegibles(r,policy));marks=','.join('?'*len(docs));weighted=[]
    if not docs:return []
    for group in plan['grupos']:
        parts=[literal(t)+('*' if len(t)>=4 and ' ' not in t else '') for t in group]
        expression=' OR '.join(parts)
        count=r.db.execute(f'''SELECT count(DISTINCT f.documento_id) FROM fragmentos_fts
            JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid
            WHERE fragmentos_fts MATCH ? AND f.documento_id IN ({marks})''',[expression,*docs]).fetchone()[0]
        if count:weighted.append((group,math.log((len(docs)+1)/(count+1))))
    denominator=sum(w for _,w in weighted) or 1
    quality={};positions={u['fragmento_id']:i for i,u in enumerate(units)};periods=periodos_textuales(q)
    for u in units:
        body=sum(w for g,w in weighted if menciona(u['texto'],g))/denominator
        title=sum(w for g,w in weighted if menciona(u['referencia']['titulo'],g))/denominator
        years=list(map(int,re.findall(r'\b(?:19|20)\d{2}\b',u['texto'])))
        offperiod=bool(periods and years and not any(a-5<=y<=b+5 for a,b in periods for y in years))
        quality[u['fragmento_id']]=2*body+1.5*title-int(offperiod)
    chosen=[];remaining=list(units);books=Counter();total=0;aspects=set();events=set();initial=None
    while remaining and len(chosen)<4:
        options=[]
        for u in remaining:
            if any(u['original_id']==s['original_id'] for s in chosen):continue
            terms=set(normalizar(u['texto']).split())-VACIAS
            overlap=max((len(terms&(set(normalizar(s['texto']).split())-VACIAS))/max(1,len(terms|(set(normalizar(s['texto']).split())-VACIAS))) for s in chosen),default=0)
            if overlap>.8:continue
            ref=u['referencia'];d=policy.documento(ref['archivo_sha256'],u['documento_id'],ref['fuente_id'])
            if not d or not d['recuperacion_textual'] or not d['local_extractos'] or not d.get('llm_local_extractos',d['groq_extractos']) or d.get('saldo_previo_no_certificado'):continue
            length=len(u['texto'])
            if total+length>maximo or books[ref['archivo_sha256']]+length>d['max_caracteres_por_consulta']:continue
            if not policy.disponible(d,[*[s['texto'] for s in chosen if s['referencia']['archivo_sha256']==ref['archivo_sha256']],u['texto']]):continue
            _,es,asp=perfil(q,u['texto'])
            value=1/(1+positions[u['fragmento_id']]/8)+quality[u['fragmento_id']]+.4*len(es-events)+.25*len(asp-aspects)-1.2*overlap
            options.append((value,u,es,asp))
        if not options:break
        value,best,es,asp=max(options,key=lambda row:row[0])
        if initial is None:initial=value
        elif value<.55*initial:break
        chosen.append(best);remaining.remove(best);total+=len(best['texto']);books[best['referencia']['archivo_sha256']]+=len(best['texto']);aspects|=asp;events|=es
    return chosen
