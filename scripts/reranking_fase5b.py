"""Segunda etapa pareada con el mismo reranker local, sin modelos E5 cargados."""
import json
import time
from experimento_fase5b import OUT, leer_jsonl, metricas, resumir
from memoria_economica.evaluacion.referencias import guardar
from memoria_economica.rag.recuperacion.reranking import Reranker
from memoria_economica.rag.recuperacion.modelo import memoria_proceso


def main():
    manifest = json.loads((OUT/'muestra.json').read_text(encoding='utf-8'))
    qs = {q['id']: q for q in manifest['consultas']}
    if all((OUT/(c+'.json')).exists() and
           len([r for r in json.loads((OUT/(c+'.json')).read_text(encoding='utf-8'))['resultados']
                if r['metodo'] == 'reranking']) == len(qs) for c in 'ABCD'):
        print('Reranking completo; no se carga el modelo ni se repiten pares.', flush=True)
        resumir()
        return
    reranker = Reranker()
    for code in 'ABCD':
        path = OUT/(code+'.json')
        if not path.exists():
            continue
        record = json.loads(path.read_text(encoding='utf-8'))
        rows = leer_jsonl(OUT/('actual.jsonl' if code in 'AC' else 'contextual.jsonl'))
        positions = {r['id']: i for i, r in enumerate(rows)}
        previous = {r['id'] for r in record['resultados'] if r['metodo'] == 'reranking'}
        for result in list(record['resultados']):
            if result['metodo'] != 'hibrida' or result['id'] in previous:
                continue
            query = qs[result['id']]
            candidates = []
            for n, fid in enumerate(result['ranking'][:32]):
                row = rows[positions[fid]]
                candidates.append({'fragmento_id': fid, 'texto': row['texto_original'],
                                   'referencia': {'titulo': row['titulo']}, 'score_fusion_avanzada': -n})
            start = time.perf_counter()
            ranked, diag = reranker.puntuar(query['pregunta'], candidates)
            ranking = [positions[r['fragmento_id']] for r in ranked]
            record['resultados'].append({'id': query['id'], 'metodo': 'reranking',
                'evaluada': bool(query['documentos_positivos']), 'metricas': metricas(ranking, rows, query),
                'reranking_ms': (time.perf_counter()-start)*1000, 'diagnostico_reranker': diag,
                'ranking': [rows[i]['id'] for i in ranking[:32]], 'memoria': memoria_proceso()})
            guardar(path, record)  # Checkpoint por pregunta y configuración.
            print(code, query['id'], diag, flush=True)
    reranker.cache.close()
    resumir()


if __name__ == '__main__':
    main()
