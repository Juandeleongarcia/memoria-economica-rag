"""Recuperación federada local con facetas y reranking opcionales.

Mismo RRF y ajuste de cupo ya comparados; no contiene casos de evaluación.
"""
from collections import Counter,defaultdict
import re
from itertools import zip_longest
from time import perf_counter
from .lexico import normalizar
from .bilingue import expresion_or
from .cobertura import ventana,elegir,calidad_ventana,oraciones
from .calidad import rol_texto,contiene
from ..motor.permisos import narrativo_propio
from ..motor.contexto import decada_incompatible

def fusion(lists, k=60):
    score = defaultdict(float)
    for ids in lists:
        for i, fid in enumerate(dict.fromkeys(ids)):
            score[int(fid)] += 1 / (k + 1 + i)
    return sorted(score, key=lambda x: (-score[x], x))


def permiso(c, row):
    ref = row['referencia']; p = c.policy.documento(ref['archivo_sha256'], row['documento_id'], ref['fuente_id'])
    return p if p and p.get('llm_local_extractos', p['groq_extractos']) and p['recuperacion_textual'] and not p.get('saldo_previo_no_certificado') else None


def menciona_territorio(texto,aliases):
    aliases=[normalizar(alias) for alias in aliases]
    n=normalizar(texto)
    for alias in aliases:
        n=re.sub(r'\b(?:banco|bank) (?:central )?(?:de|of) '+re.escape(normalizar(alias))+r'\b',' ',n)
    return contiene(n,aliases)


def ventana_periodo(texto,consulta,year=None,maximo=900,aliases=()):
    spans=list(oraciones(texto));choices=[]
    for i,(a,_) in enumerate(spans):
        ends=[b for _,b in spans[i:] if b-a<=maximo]
        if not ends:continue
        b=max(ends);body=texto[a:b]
        if len(body)>=100 and (not year or re.search(r'\b'+year+r'\b',body)) and (not aliases or menciona_territorio(body,aliases)):
            choices.append((calidad_ventana(consulta,body),-a,body,a,b))
    if not choices:return '',0,0
    _,_,body,a,b=max(choices);return body,a,b


def contexto(q, rows, c, tokenizer, count=4, budget=900, current=False, ajustar_cupo=False):
    """Presupuestos en tokens E5 como proxy explícito; Qwen se medirá al inferir."""
    if current:
        rows = elegir(q, rows, 16)
    def prepared():
        for row in rows:
            text = row['texto']
            if rol_texto(text,row.get('seccion',''))=='referencias_o_navegacion_probables':continue
            if row.get('_periodo_foco') or row.get('_territorio_foco'):
                text,a,b=ventana_periodo(text,row.get('_consulta_contexto',q),row.get('_periodo_foco'),aliases=row.get('_territorio_foco',()))
            elif current or len(text)>1000 or not narrativo_propio(text):
                text, a, b = ventana(text, row.get('_consulta_contexto',q), 900)
            else:
                a, b = 0, len(text)
            yield row | {'_texto_contexto': text, '_extracto': (a, b),
                         '_valor_contexto': row.get('score_reranker', 0) + (.55 * calidad_ventana(q, text) if current else 0)}
    candidates = prepared()
    if current:
        candidates = elegir(q, list(candidates), len(rows), texto='_texto_contexto', score='_valor_contexto')
    used = Counter(); selected = []
    for row in candidates:
        p = permiso(c, row); text = row['_texto_contexto']; ref = row['referencia']; key = ref['archivo_sha256']
        if not p or not narrativo_propio(text) or (current and decada_incompatible(q,text)):
            continue
        if any(normalizar(text) in normalizar(e['texto']) or normalizar(e['texto']) in normalizar(text) for e in selected):
            continue
        if used[key] + len(text) > p['max_caracteres_por_consulta']:
            remaining = p['max_caracteres_por_consulta'] - used[key]
            if not ajustar_cupo or remaining < 100:
                continue
            if row.get('_periodo_foco') or row.get('_territorio_foco'):
                fitted,a2,b2=ventana_periodo(text,row.get('_consulta_contexto',q),row.get('_periodo_foco'),remaining,row.get('_territorio_foco',()))
            else:fitted, a2, b2 = ventana(text, row.get('_consulta_contexto',q), remaining)
            if not narrativo_propio(fitted):
                continue
            a0, _ = row['_extracto']
            row = row | {'_extracto': (a0 + a2, a0 + b2)}
            text = fitted
        if row.get('_periodo_foco') and not re.search(r'\b'+row['_periodo_foco']+r'\b',text):continue
        if row.get('_territorio_foco') and not menciona_territorio(text,row['_territorio_foco']):continue
        previous = [e['texto'] for e in selected if e['referencia']['archivo_sha256'] == key]
        if not c.policy.disponible(p, previous + [text]):
            continue
        cost = len(tokenizer.encode('\n'.join(e['texto'] for e in selected) + '\n' + text, verbose=False))
        if cost > budget:
            continue
        a, b = row['_extracto']
        selected.append({'evidencia_id': 'D' + str(row['fragmento_id']), 'fragmento_id': row['fragmento_id'],
                         'texto': text, 'referencia': ref, 'permiso': p,
                         'offset_extracto_inicio': a, 'offset_extracto_fin': b})
        used[key] += len(text)
        if len(selected) == count:
            break
    return selected


def recuperar(q,r,c,config=None):
    config=config or {}
    start=perf_counter();r._vectorial();c.policy.recargar()
    allowed={d['documento_id'] for d in c.policy.documentos.values()
             if d['recuperacion_textual'] and d.get('llm_local_extractos',d['groq_extractos'])
             and not d.get('saldo_previo_no_certificado')}
    primary={i for i,did in r._mapa_fragmentos.items() if did in allowed}
    extra={i for i,u in c.rows.items() if permiso(c,u)}
    country_aliases=[]
    if config.get('federada_facetas'):
        from ..motor.geografia import ALIAS,GENTILICIOS
        from .calidad import contiene
        requested={iso for alias,iso in ALIAS.items() if contiene(q,[alias])}
        requested.update(iso for iso,aliases in GENTILICIOS.items() if contiene(q,aliases))
        requested.discard('WLD')
        if len(requested)==1:
            iso=next(iter(requested));country_aliases=[a for a,i in ALIAS.items() if i==iso]+GENTILICIOS.get(iso,[])
            native=r.db.execute('SELECT nombre FROM territorios WHERE territorio_id=?',(iso,)).fetchone()
            if native:country_aliases.append(native[0])
    def rank(query,year=None):
        plan=c.plan.plan(query);lists=[];lex=[]
        for text in plan.get('consultas',[query])[:2]:
            v=r.modelo.consulta(text)
            for index,eligible in [(r.indice,primary),(c.index,extra)]:
                _,ids=index.search(v,index.ntotal)
                lists.append([int(i) for i in ids[0] if int(i) in eligible][:100])
        expr=expresion_or(plan['grupos'])
        if expr:
            if year:expr='('+expr+') AND "'+year+'"'
            if country_aliases:expr='('+expr+') AND ('+expresion_or([country_aliases])+')'
            dids=sorted(allowed & set(r.documentos));marks=','.join('?'*len(dids))
            if dids:lex.append([u[0] for u in r.db.execute('SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ? AND f.documento_id IN ('+marks+') ORDER BY bm25(fragmentos_fts) LIMIT 100',(expr,*dids))])
            lex.append([u[0] for u in c.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 150',(expr,)) if u[0] in extra][:100])
        return fusion([fusion(lists),fusion(lex)])[:100]
    years=list(dict.fromkeys(re.findall(r'\b(?:19|20)\d{2}\b',q)))
    focus=years[0] if config.get('federada_facetas') and len(years)==1 else None
    rankings=[rank(q,focus)];facets=[]
    if config.get('federada_facetas',False):
        if len(years)==2 and re.search(r'compar|diferenc|contrasta',normalizar(q)):
            from ..motor.facetas import historicas
            separated=historicas(q)
            for j,year in enumerate(years):
                query=separated[j] if len(separated)==2 else re.sub(r'\b(?:19|20)\d{2}\b',lambda m:year,q)
                facets.append((query,year));rankings.append(rank(query,year))
        elif re.search(r'caus|origin|por que',normalizar(q)) and re.search(r'consecuenc|efecto|impact',normalizar(q)):
            root=re.sub(r'(?i)\b(?:causas|consecuencias|efectos|mecanismos)\b',' ',q)
            for kind,term in [('causas','causas mecanismos causes mechanisms'),('consecuencias','consecuencias efectos producción empleo consequences effects output employment')]:
                query=root+' '+term;facets.append((query,kind));rankings.append(rank(query,focus))
    rows=r._filas(list(dict.fromkeys(i for ids in rankings for i in ids)))
    for ids in rankings:ids[:]=[i for i in ids if rol_texto(rows[i]['texto'],rows[i].get('seccion',''))=='contenido']
    if focus:
        # Preferencia por el periodo del contenido, no autorización factual ni
        # filtro que convierta la fecha editorial en fecha del acontecimiento.
        rankings[0].sort(key=lambda i:0 if focus in rows[i]['texto'] else 1)
    if country_aliases:
        from .calidad import contiene
        for ids in rankings:ids.sort(key=lambda i:0 if contiene(rows[i]['texto']+' '+rows[i]['referencia']['titulo'],country_aliases) else 1)
    if facets:
        for ids,(query,kind) in zip(rankings[1:],facets):
            if kind and kind.isdigit():ids[:]=[i for i in ids if re.search(r'\b'+kind+r'\b',rows[i]['texto'])]
            else:
                pat=r'consequen|effect|output|unemploy|production|consecuenc|efecto|producci[oó]n|desempleo' if kind=='consecuencias' else r'caus|because|factor|origin|debido'
                # Refinar el primer grupo ya pertinente, sin promover una
                # bibliografía remota del final de la lista sobre el RRF.
                head=ids[:24];head.sort(key=lambda i:0 if re.search(pat,rows[i]['texto'],re.I) else 1);ids[:24]=head
    rerank_seconds=0
    if config.get('federada_reranker',False):
        from .reranking import Reranker
        if not hasattr(c,'_reranker'):c._reranker=Reranker()
        queries=[q]+[x[0] for x in facets]
        for j,(ids,query) in enumerate(zip(rankings,queries)):
            ranked,rd=c._reranker.puntuar(query,[rows[i] for i in ids[:24]])
            if j and facets[j-1][1].isdigit():
                year=facets[j-1][1];ranked.sort(key=lambda row:0 if year in row['texto'] else 1)
            ids[:24]=[x['fragmento_id'] for x in ranked];rerank_seconds+=rd['segundos']
    ordered=[];seen=set();queries=[q]+[x[0] for x in facets]
    tail=[];kinds=[None]+[x[1] for x in facets]
    if facets:
        # Cada aspecto/episodio recibe su turno antes de rellenar con la
        # consulta global; uno solo no consume los cuatro huecos.
        tail=rankings[0];rankings=rankings[1:];queries=queries[1:];kinds=kinds[1:]
    for parts in zip_longest(*rankings):
        for j,i in enumerate(parts):
            if i is not None and i not in seen:
                seen.add(i);ordered.append(rows[i]|{'_consulta_contexto':queries[j],'_periodo_foco':kinds[j] if kinds[j] and kinds[j].isdigit() else None,'_territorio_foco':country_aliases})
    ordered.extend(rows[i]|{'_consulta_contexto':q,'_territorio_foco':country_aliases} for i in tail if i not in seen)
    ev=contexto(q,ordered,c,r.modelo.tokenizador,count=config.get('federada_fragmentos',4),budget=config.get('federada_tokens_proxy_e5',900),ajustar_cupo=True)
    # Guardia documental existente: identidad, texto, permisos y reserva atómica.
    if ev:
        from ..motor.simple import validar_contexto_local
        validar_contexto_local([{'id':e['evidencia_id'],'texto':e['texto'],'titulo':e['referencia']['titulo']} for e in ev],r,c.policy,reservar=True)
    return ev,{'metodo':'hibrida_federada_facetas_reranker' if config.get('federada_reranker') else 'hibrida_federada_sin_reranker','segundos':perf_counter()-start,
               'fragmentos':len(ev),'reranker_segundos':rerank_seconds,'facetas':[x[0] for x in facets],'tokens_proxy_e5':len(r.modelo.tokenizador.encode('\n'.join(e['texto'] for e in ev),verbose=False))}
