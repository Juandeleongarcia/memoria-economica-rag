"""Localiza el mínimo Q0081 antes/después de reranking; cero generaciones."""
import json
from memoria_economica.evaluacion.referencias import RAIZ, guardar, banco
from memoria_economica.rag.recuperacion.buscador import Recuperador, Filtros
from memoria_economica.rag.recuperacion.avanzada import RecuperacionAvanzada
from memoria_economica.rag.recuperacion.reranking import Reranker
from memoria_economica.rag.motor.permisos import PoliticaPermisos


def main():
    qid = 'Q0081'
    q = next(q['pregunta'] for q in banco('desarrollo') if q['id'] == qid)
    gold = json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas'][qid]
    p = PoliticaPermisos()
    sources = tuple(sorted(d['fuente_id'] for d in p.documentos.values()
        if d.get('llm_local_extractos', d['groq_extractos']) and not d.get('saldo_previo_no_certificado')))
    trace = {}
    with Recuperador() as r:
        advanced = RecuperacionAvanzada(r)
        ranker = Reranker()
        original = ranker.puntuar
        def capture(query, rows):
            trace['antes'] = [{'id': str(x['fragmento_id']), 'documento_id': str(x['documento_id']),
                               'pagina': x['pagina_inicio']} for x in rows]
            ranked, diag = original(query, rows)
            trace['despues'] = [str(x['fragmento_id']) for x in ranked]
            return ranked, diag
        ranker.puntuar = capture
        advanced.reranker = ranker
        result = advanced.buscar(q, top_k=16, filtros=Filtros(fuentes=sources))
        selected = {str(x['fragmento_id']) for x in result['resultados']}
        known = set(gold['fragmentos_con_ancla'])
        diagnostic = {'pregunta_id': qid, 'documento_positivo': gold['documento_id'],
            'minimos_conocidos': sorted(known), 'positivo_autorizado': any(d['documento_id'] == int(gold['documento_id']) and d.get('llm_local_extractos', d['groq_extractos']) for d in p.documentos.values()),
            'documento_antes_reranking': any(x['documento_id'] == gold['documento_id'] for x in trace['antes']),
            'minimo_antes_reranking': bool(known & {x['id'] for x in trace['antes']}),
            'minimo_rango_reranking': [trace['despues'].index(fid)+1 for fid in known if fid in trace['despues']],
            'minimo_despues_diversidad_top16': bool(known & selected),
            'generaciones_adicionales': 0, 'diagnostico': result['diagnostico']}
        ranker.cache.close()
    guardar(RAIZ/'outputs/fase5b/validacion/traza_H2.json', trace)
    guardar(RAIZ/'docs/fase5b/abstencion.json', diagnostic)
    print(json.dumps(diagnostic, ensure_ascii=False))


if __name__ == '__main__':
    main()
