"""Recuperación federada de fase 13, sin reranker ni reconstrucción de índices.

Mismo RRF y ajuste de cupo ya comparados; no contiene casos de evaluación.
"""
from collections import Counter,defaultdict
from time import perf_counter
from math import log
from .lexico import normalizar
from .bilingue import expresion_or
from .cobertura import ventana,elegir,calidad_ventana,contiene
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


def priorizar_consulta(q,rows,*,texto='texto'):
    """Cobertura léxica de la pregunta, independiente del origen y del tamaño del corpus.

    IDF por documento en el pool recuperado; sin expandir sentidos de diccionario
    ambiguos. RRF desempata; las coincidencias no certifican respaldo factual.
    """
    from .lexico import VACIAS
    vacias={normalizar(x) for x in VACIAS}-{'economico','economica','economia','economic'}
    terms={w[:5] if len(w)>5 else w for w in normalizar(q).split() if w not in vacias and len(w)>2}
    documents={row['documento_id'] for row in rows};matches={};frequency={t:set() for t in terms}
    for row in rows:
        words=normalizar(row['referencia']['titulo']+' '+row.get('seccion','')+' '+row[texto]).split()
        hit={t for t in terms if any(w.startswith(t) for w in words)}
        matches[row['fragmento_id']]=hit
        for t in hit:frequency[t].add(row['documento_id'])
    weights={t:1+log((1+len(documents))/(1+len(ds))) for t,ds in frequency.items() if ds}
    total=sum(weights.values()) or 1
    for row in rows:row['_cobertura_literal']=sum(weights.get(t,0) for t in matches[row['fragmento_id']])/total
    # La cobertura literal orienta, pero no sustituye al ranking semántico/RRF.
    return sorted(rows,key=lambda row:-(.5*row['_cobertura_literal']
        +.35/(1+row.get('_rango_semantico',100))+.15*61/(61+row.get('_rango_rrf',0))))


def contexto(q, rows, c, tokenizer, count=4, budget=900, current=False, ajustar_cupo=False, prioridades=(),prioridad_consulta=False):
    """Presupuestos en tokens E5 como proxy explícito; Qwen se medirá al inferir."""
    if current:
        rows = elegir(q, rows, 16)
    def prepared():
        for row in rows:
            text = row['texto']
            if current or len(text)>1000 or not narrativo_propio(text):
                text, a, b = ventana(text, row.get("_consulta_contexto",q), 900,solo_narrativo=True)
            else:
                a, b = 0, len(text)
            aliases=row.get('_territorios_consulta',[])
            if aliases and not contiene(text+' '+row['referencia']['titulo']+' '+row.get('seccion',''),aliases):continue
            yield row | {'_texto_contexto': text, '_extracto': (a, b),
                         '_valor_contexto': row.get('score_reranker', 0) + (.55 * calidad_ventana(q, text) if current else 0)}
    candidates = prepared()
    if current:
        candidates = elegir(q, list(candidates), len(rows), texto='_texto_contexto', score='_valor_contexto')
    used = Counter(); selected = []; candidates=list(candidates)
    if prioridad_consulta:
        candidates=priorizar_consulta(q,[row for row in candidates if narrativo_propio(row['_texto_contexto'])],texto='_texto_contexto')
    mejor=max((row.get('_cobertura_literal',0) for row in candidates),default=0)
    from .calidad import rol_texto
    # Primero anclar la respuesta en la evidencia global más pertinente; después
    # complementar aspectos. Una palabra causal no puede desplazar ese anclaje.
    partes=[a for a in prioridades or [] if a['id'].startswith(('periodo:','territorio:','entidad:'))]
    pasos=[*partes,*partes,*[a for a in prioridades or [] if a not in partes],None] if len(partes)>1 else [None,*(prioridades or []),None]
    for paso,aspecto in enumerate(pasos):
        if len(selected)>=count:break
        estructurado=aspecto is not None and aspecto in partes
        objetivo=2 if estructurado and len(partes)<=paso<2*len(partes) else 1
        if aspecto and sum(aspecto['id'] in e.get('aspectos_recuperacion',[]) if estructurado else contiene(e['texto'],aspecto['alias']) for e in selected)>=objetivo:continue
        pool=sorted(candidates,key=lambda row:row.get('_rangos_aspectos',{}).get(aspecto['id'],999)) if estructurado else candidates
        for position,row in enumerate(pool):
            if estructurado and row.get('_rangos_aspectos',{}).get(aspecto['id'],999)>=60:continue
            # Un "efecto" genérico no basta para priorizar otro acontecimiento.
            if not estructurado and row.get('_cobertura_literal',mejor)<mejor*.5:continue
            if aspecto and not estructurado and position>=count*3:continue
            if aspecto and (aspecto['id'] not in row.get('_aspectos',[]) or not contiene(row['_texto_contexto'],aspecto['alias'])):continue
            if rol_texto(row['_texto_contexto'],row.get('seccion',''))!='contenido':continue
            p = permiso(c, row); text = row['_texto_contexto']; ref = row['referencia']; key = ref['archivo_sha256']
            if not p or not narrativo_propio(text) or (current and decada_incompatible(q,text)):
                continue
            if any(normalizar(text) in normalizar(e['texto']) or normalizar(e['texto']) in normalizar(text) for e in selected):
                continue
            if used[key] + len(text) > p['max_caracteres_por_consulta']:
                remaining = p['max_caracteres_por_consulta'] - used[key]
                if not ajustar_cupo or remaining < 100:
                    continue
                fitted, a2, b2 = ventana(text, q, remaining,solo_narrativo=True)
                if not narrativo_propio(fitted):
                    continue
                a0, _ = row['_extracto']
                row = row | {'_extracto': (a0 + a2, a0 + b2)}
                text = fitted
            previous = [e['texto'] for e in selected if e['referencia']['archivo_sha256'] == key]
            if aspecto and not contiene(text,aspecto['alias']):continue
            if not c.policy.disponible(p, previous + [text]):
                continue
            cost = len(tokenizer.encode('\n'.join(e['texto'] for e in selected) + '\n' + text, verbose=False))
            if cost > budget:
                continue
            a, b = row['_extracto']
            selected.append({'evidencia_id': 'D' + str(row['fragmento_id']), 'fragmento_id': row['fragmento_id'],
                             'texto': text, 'referencia': ref, 'permiso': p,
                             'aspectos_recuperacion':row.get('_aspectos',[]),
                             'partes_solicitadas':[a['id'] for a in partes] if len(partes)>1 else [],
                             'offset_extracto_inicio': a, 'offset_extracto_fin': b})
            used[key] += len(text)
            if aspecto or paso==0:break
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
    wikipedia=getattr(c,'wikipedia',None)
    wiki_ids=extra&wikipedia.ids if wikipedia is not None else set()
    v=r.modelo.consulta(q);lists=[]
    for index,eligible in [(r.indice,primary),(c.index,extra)]:
        _,ids=index.search(v,index.ntotal)
        lists.append([int(i) for i in ids[0] if int(i) in eligible][:100])
    semantic=fusion(lists);lex=[]
    dids=sorted(allowed & set(r.documentos));marks=','.join('?'*len(dids))
    expr=expresion_or(c.plan.plan(q)['grupos'])
    if expr:
        dids=sorted(allowed & set(r.documentos));marks=','.join('?'*len(dids))
        if dids:
            lex.append([u[0] for u in r.db.execute('SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ? AND f.documento_id IN ('+marks+') ORDER BY bm25(fragmentos_fts) LIMIT 100',(expr,*dids))])
        lex.append([u[0] for u in c.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 150',(expr,)) if u[0] in extra][:100])
        if wikipedia is not None:lex.append(wikipedia.lexical(expr,wiki_ids))
    refuerzo=getattr(c,'refuerzo_qwen',None)
    original_qwen=refuerzo.buscar(q,primary|extra) if refuerzo is not None else []
    wiki_qwen=wikipedia.buscar(q,wiki_ids) if wikipedia is not None else []
    # Una sola rama semántica Qwen en RRF: no dar peso doble por añadir un índice.
    qwen=fusion([original_qwen,wiki_qwen])
    # Fusionar posiciones; nunca concatenar vectores o comparar sus puntuaciones.
    ranking=fusion([semantic,qwen,fusion(lex)])
    if config.get('prioridad_consulta',False) and wikipedia is not None:
        # Igualar corpus antes del RRF final: tres modalidades del corpus antiguo
        # no deben convertirse en tres votos frente a un corpus sin E5.
        institucional=fusion([semantic,original_qwen,fusion(lex[:2])])
        wiki=fusion([wiki_qwen,fusion(lex[2:])])
        ranking=fusion([institucional,wiki])
    diagnostico={}
    if config.get('diagnostico_rankings'):
        ramas={'e5_principal':lists[0],'e5_complementario':lists[1],
               'qwen_original':original_qwen,'qwen_wikipedia':wiki_qwen,
               'rrf':ranking}
        ramas.update({'lexica_'+str(i):ids for i,ids in enumerate(lex)})
        mapa=r._filas(list(dict.fromkeys(i for ids in ramas.values() for i in ids[:20])))
        diagnostico['rankings']={name:[{'id':i,'titulo':mapa[i]['referencia']['titulo'],'seccion':mapa[i].get('seccion',''),'texto':mapa[i]['texto']} for i in ids[:20]] for name,ids in ramas.items()}
    # No perder los primeros resultados de una rama exclusiva al cortar el RRF.
    # Participar en el pool no concede una plaza en el contexto.
    prioridades=[];labels={};rangos_aspectos={};all_ids=list(ranking[:100])
    if config.get('prioridad_consulta',False):
        all_ids.extend(i for branch in [*lists,original_qwen,wiki_qwen,*lex] for i in branch[:20])
    if config.get('cobertura_aspectos',False):
        from ..motor.facetas import aspectos
        prioridades=aspectos(q)
        import re
        if re.search(r'compar|diferenc|contrasta',normalizar(q)):
            from ..motor.geografia import resolver,ALIAS,GENTILICIOS
            territories,_=resolver(q,list(r.db.execute('SELECT territorio_id,nombre FROM territorios')))
            if len(territories)>1:
                for iso in territories:
                    native=r.db.execute('SELECT nombre FROM territorios WHERE territorio_id=?',(iso,)).fetchone()[0]
                    aliases=[a for a,i in ALIAS.items() if i==iso]+GENTILICIOS.get(iso,[])+[native]
                    prioridades.append({'id':'territorio:'+iso,'consulta':q+' '+native,'alias':aliases})
        prioridades=prioridades[:4]
        if not any(a['id'].startswith(('periodo:','territorio:')) for a in prioridades):
            from ..motor.facetas import entidades_comparadas
            prioridades=(entidades_comparadas(q)+prioridades)[:4]
        for aspecto in prioridades:
            query=aspecto['consulta'];vec=r.modelo.consulta(query);parts=[]
            for index,eligible in [(r.indice,primary),(c.index,extra)]:
                _,ids=index.search(vec,index.ntotal)
                parts.append([int(i) for i in ids[0] if int(i) in eligible][:60])
            if aspecto['id'].startswith(('periodo:','territorio:','entidad:')):
                # Cada parte es una consulta propia; ambas ramas comparten su vector.
                if refuerzo is not None:parts.append(refuerzo.buscar(query,primary|extra,60))
                if wikipedia is not None:parts.append(wikipedia.buscar(query,wiki_ids,60))
            for branch in parts:
                for position,fid in enumerate(branch):
                    key=(fid,aspecto['id']);rangos_aspectos[key]=min(position,rangos_aspectos.get(key,position))
            expression=expresion_or(c.plan.plan(query)['grupos'])
            if expression:
                if dids:parts.append([x[0] for x in r.db.execute('SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ? AND f.documento_id IN ('+marks+') ORDER BY bm25(fragmentos_fts) LIMIT 60',(expression,*dids))])
                parts.append([x[0] for x in c.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 100',(expression,)) if x[0] in extra][:60])
                if wikipedia is not None:parts.append(wikipedia.lexical(expression,wiki_ids,60))
            ids=fusion(parts)[:60]
            for i in ids:labels.setdefault(i,[]).append(aspecto['id'])
            all_ids.extend(ids)
    all_ids=list(dict.fromkeys(all_ids));rows={i:dict(row) for i,row in r._filas(all_ids).items()}
    posiciones={fid:position for position,fid in enumerate(all_ids)}
    from ..motor.geografia import resolver,ALIAS,GENTILICIOS
    native_territories=list(r.db.execute('SELECT territorio_id,nombre FROM territorios'))
    territories,_=resolver(q,native_territories)
    country_aliases=[a for a,iso in ALIAS.items() if iso in territories]
    country_aliases.extend(a for iso in territories for a in GENTILICIOS.get(iso,[]))
    country_aliases.extend(name for iso,name in native_territories if iso in territories)
    semantic_positions={}
    for branch in [*lists,original_qwen,wiki_qwen]:
        for position,fid in enumerate(branch):semantic_positions[fid]=min(position,semantic_positions.get(fid,position))
    for i in all_ids:
        rows[i]['_rango_rrf']=posiciones[i]
        rows[i]['_rango_semantico']=semantic_positions.get(i,100)
        rows[i]['_territorios_consulta']=country_aliases if config.get('prioridad_consulta',False) else []
        rows[i]['_aspectos']=labels.get(i,[])
        rows[i]['_rangos_aspectos']={a['id']:rangos_aspectos.get((i,a['id']),999) for a in prioridades}
        rows[i].pop('_consulta_contexto',None)
        if i in qwen:
            rows[i]['_aspectos']=list(dict.fromkeys(rows[i]['_aspectos']+[a['id'] for a in prioridades if not a['id'].startswith(('periodo:','territorio:','entidad:')) and contiene(rows[i]['texto'],a['alias'])]))
        # Una alusión a otro año no convierte el pasaje en soporte de ambos casos.
        for prefix in ('periodo:','territorio:','entidad:'):
            matched=[a for a in rows[i]['_aspectos'] if a.startswith(prefix)]
            if len(matched)>1:
                best=min(matched,key=lambda a:rows[i]['_rangos_aspectos'].get(a,999))
                rows[i]['_aspectos']=[a for a in rows[i]['_aspectos'] if not a.startswith(prefix) or a==best]
        focus=next((a for a in prioridades if a['id'] in rows[i]['_aspectos']),None)
        if focus:rows[i]['_consulta_contexto']=focus['consulta']
    candidatos=priorizar_consulta(q,[rows[i] for i in all_ids]) if config.get('prioridad_consulta',False) else [rows[i] for i in all_ids]
    if config.get('diagnostico_rankings'):
        diagnostico['prioridad_consulta']=[{'id':row['fragmento_id'],'titulo':row['referencia']['titulo'],'cobertura_literal':row.get('_cobertura_literal',0)} for row in candidatos[:20]]
    ev=contexto(q,candidatos,c,r.modelo.tokenizador,count=config.get('federada_fragmentos',4),budget=config.get('federada_tokens_proxy_e5',900),ajustar_cupo=True,prioridades=prioridades,prioridad_consulta=config.get('prioridad_consulta',False))
    # Guardia documental existente: identidad, texto, permisos y reserva atómica.
    if ev:
        from ..motor.simple import validar_contexto_local
        validar_contexto_local([{'id':e['evidencia_id'],'texto':e['texto'],'titulo':e['referencia']['titulo']} for e in ev],r,c.policy,reservar=not config.get('solo_diagnostico',False))
    return ev,{'metodo':'hibrida_federada_e5_qwen06_fts5' if qwen else 'hibrida_federada_sin_reranker',
               **diagnostico,
               'wikipedia':wikipedia.estado() if wikipedia is not None else getattr(c,'estado_wikipedia',{'activo':False}),
               'candidatos_qwen_original':len(original_qwen),'candidatos_qwen_wikipedia':len(wiki_qwen),
               'evidencias_wikipedia':[e['evidencia_id'] for e in ev if e['fragmento_id'] in wiki_ids],
               'refuerzo_qwen06':dict(refuerzo.ultima) if refuerzo is not None else getattr(c,'estado_refuerzo',{'estado':'desactivado'}),'segundos':perf_counter()-start,
               'fragmentos':len(ev),'aspectos_solicitados':[a['id'] for a in prioridades],'aspectos_sin_mencion_literal':[a['id'] for a in prioridades if not any(contiene(e['texto'],a['alias']) for e in ev)],'tokens_proxy_e5':len(r.modelo.tokenizador.encode('\n'.join(e['texto'] for e in ev),verbose=False))}
