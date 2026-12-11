"""Diagnóstico reproducible de representabilidad, idiomas y diferencias pareadas."""
import json
import statistics
from experimento_fase5b import OUT, leer_jsonl, positivo
from memoria_economica.evaluacion.referencias import RAIZ, guardar


def main():
    manifest = json.loads((OUT/'muestra.json').read_text(encoding='utf-8'))
    queries = [q for q in manifest['consultas'] if q['unidad']]
    result = {'muestra': OUT.relative_to(RAIZ).as_posix()}
    for strategy in ['actual', 'contextual']:
        rows = leer_jsonl(OUT/(strategy+'.jsonl'))
        hits = {q['id']: any(positivo(r, q) for r in rows) for q in queries}
        result[strategy] = {'minimos_representables_sin_busqueda': sum(hits.values()),
            'no_representables': [q for q, v in hits.items() if not v], 'fragmentos': len(rows),
            'tokens': {'min': min(r['tokens'] for r in rows), 'max': max(r['tokens'] for r in rows),
                      'media': statistics.mean(r['tokens'] for r in rows)}}
    configs = {c: json.loads((OUT/(c+'.json')).read_text(encoding='utf-8')) for c in 'ABCD'}
    for method in ['vectorial', 'hibrida', 'reranking']:
        a = {r['id']: r for r in configs['A']['resultados'] if r['metodo'] == method and r['evaluada']}
        c = {r['id']: r for r in configs['C']['resultados'] if r['metodo'] == method and r['evaluada']}
        result[method] = {
            'base_gana_R10': [q for q in a if not a[q]['metricas']['pasaje_recall10'] and c[q]['metricas']['pasaje_recall10']],
            'base_pierde_R10': [q for q in a if a[q]['metricas']['pasaje_recall10'] and not c[q]['metricas']['pasaje_recall10']]}
    for code, config in configs.items():
        by_language = {}
        for language in ['es', 'en']:
            docs = {d['documento_id'] for d in manifest['documentos'] if d['idioma'] == language}
            ids = {q['id'] for q in queries if q['unidad']['documento_id'] in docs}
            rows = [r for r in config['resultados'] if r['id'] in ids and r['metodo'] == 'reranking']
            by_language[language] = {'n': len(rows), 'minimos_R10': sum(r['metricas']['pasaje_recall10'] for r in rows)}
        rows = [r for r in config['resultados'] if r['metodo'] == 'reranking']
        result[code] = {'idiomas_fuente_preguntas_todas_es': by_language,
            'reranking_ms_mediana': statistics.median(r['reranking_ms'] for r in rows),
            'pares_nuevos': sum(r['diagnostico_reranker']['pares_nuevos'] for r in rows)}
    guardar(RAIZ/'docs/fase5b/diagnostico.json', result)
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
