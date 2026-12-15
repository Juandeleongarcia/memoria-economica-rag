"""Ablación A–E sobre índices existentes; ninguna generación ni embedding documental."""
import json
import re
from collections import Counter, defaultdict
from time import perf_counter

from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.explicativa import CorpusExplicativo, RAIZ, DIR, guardar, leer
from memoria_economica.rag.recuperacion.bilingue import expresion_or
from memoria_economica.rag.recuperacion.lexico import normalizar
from memoria_economica.rag.recuperacion.reranking import Reranker
from memoria_economica.rag.recuperacion.cobertura import ventana, elegir, calidad_ventana
from memoria_economica.rag.motor.permisos import narrativo_propio
from memoria_economica.rag.motor.pasajes import seleccionar
from memoria_economica.rag.motor.contexto import decada_incompatible

OUT = RAIZ / 'outputs/fase13'
DOC = RAIZ / 'docs/fase13'


def fusion(lists, k=60):
    score = defaultdict(float)
    for ids in lists:
        for i, fid in enumerate(dict.fromkeys(ids)):
            score[int(fid)] += 1 / (k + 1 + i)
    return sorted(score, key=lambda x: (-score[x], x))


def conocido():
    """Localizadores de soporte del corpus previo, solo para diagnóstico offline."""
    docs = leer(DIR / 'documentos.json')
    specs = {'D1': [(0, 'The Smoot–Hawley Tariff Act of 1930'), (0, 'This act, which more than')],
             'D2': [(26, 'The IMF was charged'), (26, 'The IBRD was responsible')],
             'D3': [(24, 'Such tariff reductions'), (26, 'Participants also signed the General Agreement')],
             'D4': [(5, 'High tariffs insulate'), (5, 'Recognizing that some imported goods')],
             'D5': [(13, 'Peripheral regions usually supply'), (29, 'During the decades of imperialism')],
             'D6': [(33, 'The onset of the embargo'), (33, 'The price of oil per barrel')]}
    result = {}
    for cid, aspects in specs.items():
        result[cid] = []
        for di, prefix in aspects:
            doc = docs[di]
            body = next(b['texto'] for b in doc['bloques'] if prefix in b['texto'])
            start = body.index(prefix)
            # Fin de oración sin confundir decimales; prefijos elegidos no incluyen U.S.
            tail = body[start:]; end = re.search(r'[.!?](?=\s+[A-Z]|$)', tail)
            quote = tail[:end.end()] if end else tail
            result[cid].append({'url': doc['url'], 'titulo': doc['titulo'], 'texto': quote})
    return result


def permiso(c, row):
    ref = row['referencia']; p = c.policy.documento(ref['archivo_sha256'], row['documento_id'], ref['fuente_id'])
    return p if p and p.get('llm_local_extractos', p['groq_extractos']) and p['recuperacion_textual'] and not p.get('saldo_previo_no_certificado') else None


def contexto(q, rows, c, tokenizer, count=4, budget=900, current=False, ajustar_cupo=False):
    """Presupuestos en tokens E5 como proxy explícito; Qwen se medirá al inferir."""
    if current:
        rows = elegir(q, rows, 16)
    def prepared():
        for row in rows:
            text = row['texto']
            if current or not narrativo_propio(text):
                text, a, b = ventana(text, q, 900)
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
            fitted, a2, b2 = ventana(text, q, remaining)
            if not narrativo_propio(fitted):
                continue
            a0, _ = row['_extracto']
            row = row | {'_extracto': (a0 + a2, a0 + b2)}
            text = fitted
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


def diagnosticar():
    OUT.mkdir(parents=True, exist_ok=True)
    design = leer(DOC / 'diseno.json'); known = conocido(); guardar(DOC / 'soportes_conocidos.json', known)
    r = Recuperador(); r.preparar(); c = CorpusExplicativo(r); rerank = Reranker()
    allowed = {d['documento_id'] for d in c.policy.documentos.values() if d['recuperacion_textual'] and d.get('llm_local_extractos', d['groq_extractos']) and not d.get('saldo_previo_no_certificado')}
    primary = {i for i, did in r._mapa_fragmentos.items() if did in allowed}
    extra = {i for i, row in c.rows.items() if permiso(c, row)}
    def hit(rows, aspect):
        quote = normalizar(aspect['texto'])
        return next((i + 1 for i, row in enumerate(rows) if quote in normalizar(row['texto'])), None)
    summary = []
    try:
        for case in design['desarrollo_recuperacion']:
            target = OUT / 'diagnostico' / (case['id'] + '.json')
            if target.exists():
                result = leer(target); summary.append(result['resumen']); continue
            q = case['pregunta']; start = perf_counter(); timing = {}
            t = perf_counter(); v = r.modelo.consulta(q)
            sem = []
            for idx, eligible in [(r.indice, primary), (c.index, extra)]:
                scores, ids = idx.search(v, idx.ntotal)
                sem += [(int(i), float(s)) for i, s in zip(ids[0], scores[0]) if int(i) in eligible][:100]
            A = [i for i, _ in sorted(sem, key=lambda p: (-p[1], p[0]))[:100]]
            timing['A'] = perf_counter() - t
            t = perf_counter(); plan = c.plan.plan(q); expr = expresion_or(plan['grupos']); lex = []
            if expr:
                dids = sorted(allowed & set(r.documentos))
                marks = ','.join('?' for _ in dids)
                ids = [row[0] for row in r.db.execute('SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid WHERE fragmentos_fts MATCH ? AND f.documento_id IN ('+marks+') ORDER BY bm25(fragmentos_fts) LIMIT 100', (expr,*dids))]
                lex.append(ids)
                lex.append([row[0] for row in c.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 150', (expr,)) if row[0] in extra][:100])
            B = fusion(lex); timing['B'] = perf_counter() - t
            C = fusion([A, B]); pool = r._filas(list(dict.fromkeys(A + B)))
            rankings = {'A': A, 'B': B, 'C': C}
            t = perf_counter(); D, diag = rerank.puntuar(q, [pool[i].copy() for i in C[:64]])
            timing['D_incremental'] = perf_counter() - t; rankings['D'] = [row['fragmento_id'] for row in D]
            t = perf_counter(); E = contexto(q, D, c, r.modelo.tokenizador, count=3, budget=1200, current=True)
            # Compactación adicional del cliente estable, exactamente la función vigente.
            passages, compact = seleccionar(q, [{'id': e['evidencia_id'], 'texto': e['texto'], 'titulo': e['referencia']['titulo']} for e in E], 1400)
            compact_rows = [{'texto': p['texto'], 'referencia': {}} for p in passages.values()]
            timing['E_incremental'] = perf_counter() - t
            measures = {}
            for stage, ids in rankings.items():
                rows = [pool[i] for i in ids]
                measures[stage] = {'posiciones_soporte': [hit(rows, aspect) for aspect in known[case['id']]],
                                   'posiciones_documento': [next((i + 1 for i, row in enumerate(rows) if row['referencia'].get('url') == a['url']), None) for a in known[case['id']]]}
            measures['E'] = {'posiciones_soporte': [hit(E, a) for a in known[case['id']]],
                             'posiciones_tras_compactar': [hit(compact_rows, a) for a in known[case['id']]]}
            budgets = {}
            for stage in ('A', 'B', 'C', 'D'):
                rows = [pool[i] for i in rankings[stage][:64]]
                for n in (2, 4):
                    for tokens in (500, 900, 1200):
                        name = stage + '_' + str(n) + '_' + str(tokens)
                        ev = contexto(q, rows, c, r.modelo.tokenizador, count=n, budget=tokens)
                        guardar(OUT / 'contextos' / (case['id'] + '_' + name + '.json'), {'caso': case, 'evidencias': ev})
                        budgets[name] = {'soportes': [hit(ev, a) for a in known[case['id']]],
                                         'tokens_proxy_e5': len(r.modelo.tokenizador.encode('\n'.join(e['texto'] for e in ev), verbose=False))}
            brief = {'id': case['id'], 'medidas': measures, 'presupuestos': budgets, 'tiempos': timing}
            guardar(target, {'caso': case, 'resumen': brief, 'rankings': rankings, 'filas': list(pool.values()),
                             'E': E, 'compactacion': {'pasajes': passages, 'diagnostico': compact},
                             'plan_lexico': plan, 'reranker': diag, 'segundos': perf_counter() - start})
            summary.append(brief); print(case['id'], {k: v['posiciones_soporte'] for k, v in measures.items()}, flush=True)
        guardar(DOC / 'recuperacion.json', {'alcance': {'fragmentos_principales_autorizados': len(primary), 'complementarios_autorizados': len(extra), 'documentos_autorizados_registrados': len(allowed)},
                'metodos': {'A': 'Coseno directo con consulta original sobre ambos FAISS existentes.', 'B': 'FTS5 con expansión bilingüe determinista vigente; RRF entre dos almacenes BM25 no comparables.', 'C': 'RRF A+B sin prioridades temáticas.', 'D': 'Mismo C, reranker de los primeros 64.', 'E': 'Ablación sobre el mismo D: funciones actuales elegir(16), ventanas, selección(3), filtro de década y compactación. No reproduce las ramas adicionales del buscador avanzado.'},
                'limites': 'Soportes conocidos son localizadores parciales: no encontrar uno no prueba que falte toda evidencia equivalente. Presupuestos offline usan tokens E5, no el tokenizador de Qwen. No se generó texto.', 'casos': summary})
    finally:
        c.cerrar(); r.db.close()


if __name__ == '__main__':
    diagnosticar()
