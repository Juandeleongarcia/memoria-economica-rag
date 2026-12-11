"""Expansión vecina acotada: medir cobertura privada, sin inferencias nuevas.

No habilita citas nuevas ni cambia el selector de producción. Cada expansión es
un intervalo exacto de una página canónica; nunca se envía un padre completo.
"""
import json
import re
from experimento_fase5b import OUT, leer_jsonl, positivo
from memoria_economica.evaluacion.referencias import RAIZ, guardar
from memoria_economica.rag.almacenamiento.fragmentacion import Fragmentador
from memoria_economica.rag.recuperacion.lexico import normalizar, VACIAS


def main():
    manifest = json.loads((OUT/'muestra.json').read_text(encoding='utf-8'))
    queries = {q['id']: q for q in manifest['consultas']}
    rows = leer_jsonl(OUT/'contextual.jsonl')
    by_id = {r['id']: r for r in rows}
    parents = {(r['documento_id'], r['pagina']): r['texto_original'] for r in leer_jsonl(OUT/'padres.jsonl')}
    groups = {}
    for r in rows:
        groups.setdefault(r['parent_id'], []).append(r)
    tokenizer = Fragmentador()
    def expand(row, query):
        siblings = sorted(groups[row['parent_id']], key=lambda r: r['offset_inicio'])
        i = siblings.index(row)
        options = [siblings[n] for n in (i-1, i+1) if 0 <= n < len(siblings) and siblings[n]['seccion'] == row['seccion']]
        terms = set(normalizar(query).split())-VACIAS
        options.sort(key=lambda r: (-len(terms & set(normalizar(r['texto_original']).split())), r['offset_inicio']))
        for neighbor in options:
            a, b = min(row['offset_inicio'], neighbor['offset_inicio']), max(row['offset_fin'], neighbor['offset_fin'])
            text = parents[row['documento_id'], row['pagina_inicio']][a:b]
            tokens = tokenizer.contar('passage: '+row['titulo']+'\n'+text)
            if tokens <= 448:
                return row | {'texto_original': text, 'tokens': tokens}
        return row
    results = {}
    for code in 'BD':
        record = json.loads((OUT/(code+'.json')).read_text(encoding='utf-8'))
        cases = []
        for result in record['resultados']:
            if result['metodo'] != 'reranking' or not queries[result['id']]['unidad']:
                continue
            q = queries[result['id']]
            selected = [by_id[fid] for fid in result['ranking'][:3]]
            expanded, used = [], 0
            for row in selected:
                candidate = expand(row, q['pregunta'])
                if used+candidate['tokens'] > 1100:
                    candidate = row
                if used+candidate['tokens'] <= 1100:
                    expanded.append(candidate)
                    used += candidate['tokens']
            cases.append({'id': q['id'], 'minimo_top3': any(positivo(r, q) for r in selected),
                          'minimo_top3_expandido': any(positivo(r, q) for r in expanded),
                          'tokens_originales': sum(r['tokens'] for r in selected), 'tokens_expandidos': used})
        results[code] = {'casos': cases, 'minimos_antes': sum(c['minimo_top3'] for c in cases),
                         'minimos_despues': sum(c['minimo_top3_expandido'] for c in cases),
                         'limite': 'Expansión privada de recuperación; requiere selección literal y validación de permisos antes de cualquier envío al LLM.'}
    guardar(RAIZ/'docs/fase5b/padres.json', results)
    print(json.dumps({c: {k: v for k, v in r.items() if k != 'casos'} for c, r in results.items()}, ensure_ascii=False))


if __name__ == '__main__':
    main()
