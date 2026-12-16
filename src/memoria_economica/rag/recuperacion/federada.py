"""Recuperación federada de fase 13, sin reranker ni reconstrucción de índices.

Mismo RRF y ajuste de cupo ya comparados; no contiene casos de evaluación.
"""
from collections import Counter,defaultdict
from time import perf_counter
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


def contexto(q, rows, c, tokenizer, count=4, budget=900, current=False, ajustar_cupo=False, prioridades=()):
    """Presupuestos en tokens E5 como proxy explícito; Qwen se medirá al inferir."""
    if current:
        rows = elegir(q, rows, 16)
    def prepared():
        for row in rows:
            text = row['texto']
            if current or len(text)>1000 or not narrativo_propio(text):
                text, a, b = ventana(text, row.get("_consulta_contexto",q), 900)
            else:
                a, b = 0, len(text)
            yield row | {'_texto_contexto': text, '_extracto': (a, b),
                         '_valor_contexto': row.get('score_reranker', 0) + (.55 * calidad_ventana(q, text) if current else 0)}
    candidates = prepared()
    if current:
        candidates = elegir(q, list(candidates), len(rows), texto='_texto_contexto', score='_valor_contexto')
    used = Counter(); selected = []; candidates=list(candidates)
    from .calidad import rol_texto
    from .cobertura import contiene
    for aspecto in [*(prioridades or []),None]:
        if len(selected)>=count:break
        if aspecto and any(contiene(e['texto'],aspecto['alias']) for e in selected):continue
        for row in candidates:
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
                fitted, a2, b2 = ventana(text, q, remaining)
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
                             'offset_extracto_inicio': a, 'offset_extracto_fin': b})
            used[key] += len(text)
            if aspecto:break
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
    ranking=fusion([semantic,fusion(lex)])
    prioridades=[];labels={};all_ids=list(ranking[:100])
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
        for aspecto in prioridades:
            query=aspecto['consulta'];vec=r.modelo.consulta(query);parts=[]
            for index,eligible in [(r.indice,primary),(c.index,extra)]:
                _,ids=index.search(vec,index.ntotal)
                parts.append([int(i) for i in ids[0] if int(i) in eligible][:60])
            expression=expresion_or(c.plan.plan(query)['grupos'])
            if expression:
                if dids:parts.append([x[0] for x in r.db.execute('SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ? AND f.documento_id IN ('+marks+') ORDER BY bm25(fragmentos_fts) LIMIT 60',(expression,*dids))])
                parts.append([x[0] for x in c.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 100',(expression,)) if x[0] in extra][:60])
            ids=fusion(parts)[:60]
            for i in ids:labels.setdefault(i,[]).append(aspecto['id'])
            all_ids.extend(ids)
    all_ids=list(dict.fromkeys(all_ids));rows=r._filas(all_ids)
    for i in all_ids:
        rows[i]['_aspectos']=labels.get(i,[])
        focus=next((a for a in prioridades if a['id'] in labels.get(i,[])),None)
        if focus:rows[i]['_consulta_contexto']=focus['consulta']
    ev=contexto(q,[rows[i] for i in all_ids],c,r.modelo.tokenizador,count=config.get('federada_fragmentos',4),budget=config.get('federada_tokens_proxy_e5',900),ajustar_cupo=True,prioridades=prioridades)
    # Guardia documental existente: identidad, texto, permisos y reserva atómica.
    if ev:
        from ..motor.simple import validar_contexto_local
        validar_contexto_local([{'id':e['evidencia_id'],'texto':e['texto'],'titulo':e['referencia']['titulo']} for e in ev],r,c.policy,reservar=True)
    return ev,{'metodo':'hibrida_federada_sin_reranker','segundos':perf_counter()-start,
               'fragmentos':len(ev),'aspectos_solicitados':[a['id'] for a in prioridades],'aspectos_sin_mencion_literal':[a['id'] for a in prioridades if not any(contiene(e['texto'],a['alias']) for e in ev)],'tokens_proxy_e5':len(r.modelo.tokenizador.encode('\n'.join(e['texto'] for e in ev),verbose=False))}
