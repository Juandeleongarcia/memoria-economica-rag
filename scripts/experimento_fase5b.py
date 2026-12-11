"""Ablación A/B/C/D privada y reanudable, sin LLM ni cambios del índice activo.

Preparar muestra -> un proceso por modelo -> resumir. Índices y JSONL en outputs.
Las unidades positivas son intervalos originales, no IDs de chunks candidatos.
"""
import argparse
from collections import defaultdict
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import sqlite3
import statistics
import time

from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar, sha
from memoria_economica.rag.almacenamiento.contextualizacion import generar, VERSION
from memoria_economica.rag.almacenamiento.fragmentacion import Fragmentador
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.modelo import memoria_proceso, validar_vector
from memoria_economica.rag.recuperacion.lexico import consulta_fts

IDS = ['Q0001', 'Q0004', 'Q0007', 'Q0013', 'Q0016', 'Q0022', 'Q0029', 'Q0031',
       'Q0035', 'Q0038', 'Q0044', 'Q0046', 'Q0049', 'Q0052', 'Q0058', 'Q0064',
       'Q0067', 'Q0073', 'Q0019', 'Q0061']
EXTRAS = [
    ('X1', '¿Qué consecuencias económicas tuvo la Primera Guerra Mundial para Europa?'),
    ('X2', '¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979?'),
    ('X3', '¿Qué diferencias existen entre las crisis de 1929 y 2008?'),
    ('X4', '¿Qué papel desempeñaron el comercio y la inversión en las reformas económicas de China?'),
]
OUT = RAIZ/'outputs/fase5b/v3'


def freeze(path, obj):
    if path.exists() and json.loads(path.read_text(encoding='utf-8')) != obj:
        raise ValueError('Configuración distinta: no mezclar ejecuciones; usar otra revisión')
    guardar(path, obj)


def leer_jsonl(path):
    with path.open(encoding='utf-8') as f:
        return [json.loads(line) for line in f]


def escribir_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix('.tmp')
    with tmp.open('w', encoding='utf-8') as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False)+'\n')
    tmp.replace(path)


def localizar(text, anchor):
    """Ignorar solo espacios y mayúsculas; mapa exacto al original, sin fuzzy libre."""
    positions = [i for i, c in enumerate(text) if not c.isspace()]
    flattened = ''.join(text[i].lower() for i in positions)
    needle = ''.join(c.lower() for c in anchor if not c.isspace())
    i = flattened.find(needle)
    if i < 0:
        return None
    a, b = positions[i], positions[i+len(needle)-1]+1
    # Una unidad factual mínima original alrededor del ancla revisada previamente.
    left = max(text.rfind('. ', max(0, a-250), a)+2, text.rfind('\n\n', max(0, a-250), a)+2, 0)
    if left > a or left < a-250:
        left = a
    right = text.find('. ', b, min(len(text), b+500))
    right = right+1 if right >= 0 else min(len(text), b+200)
    return left, right, a, b


def preparar():
    OUT.mkdir(parents=True, exist_ok=True)
    if (OUT/'muestra.json').exists():
        print('Muestra congelada existente; no se vuelve a seleccionar.', flush=True)
        return
    qrels = json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas']
    annotations = json.loads((RAIZ/'evaluacion/anotaciones_documentales_desarrollo.json').read_text(encoding='utf-8'))
    ann = {qid: a for a in annotations for qid in a['preguntas']}
    cases = {c['id']: c for c in banco('desarrollo')}
    permissions = json.loads((RAIZ/'config/permisos_contexto.json').read_text(encoding='utf-8'))['documentos']
    rights = {d['documento_id']: d for d in permissions.values()
              if d.get('llm_local_extractos', d['groq_extractos']) and d['recuperacion_textual']
              and not d.get('saldo_previo_no_certificado')}
    groups = defaultdict(list)
    for qid in IDS:
        groups[int(qrels[qid]['documento_id'])].append(qid)
    if not set(groups).issubset(rights):
        raise ValueError('Positivo sin permiso local vigente')
    with Recuperador() as r:
        others = sorted(set(rights) & set(r.documentos) - set(groups))
        # Distractores sistemáticos anteriores a los rankings; documentos no positivos.
        distractors = others[::max(1, len(others)//10)][:10]
        selected = sorted(set(groups) | set(distractors))
        old, new, queries, inventory = [], [], [], []
        tok = Fragmentador().t
        for did in selected:
            doc = r.documentos[did]
            numbers = [x[0] for x in r.db.execute("SELECT numero FROM paginas WHERE documento_id=? AND estado='util' ORDER BY numero", (did,))]
            if not numbers:
                continue
            wanted = {numbers[len(numbers)//3], numbers[2*len(numbers)//3]}
            for qid in groups.get(did, []):
                n = qrels[qid]['pagina']
                wanted.update([n-1, n, n+1])
            nums = sorted(wanted & set(numbers))
            marks = ','.join('?'*len(nums))
            pages = [dict(p) for p in r.db.execute(f'SELECT * FROM paginas WHERE documento_id=? AND numero IN ({marks}) ORDER BY numero', [did, *nums])]
            ids = [x[0] for x in r.db.execute(f'SELECT fragmento_id FROM fragmentos_vigentes WHERE documento_id=? AND (pagina_inicio IN ({marks}) OR pagina_inicio IS NULL) ORDER BY ordinal', [did, *nums])]
            for f in r._filas(ids).values():
                md = json.loads(r.db.execute('SELECT metadatos_json FROM fragmentos WHERE fragmento_id=?', (f['fragmento_id'],)).fetchone()[0])
                refs = md.get('referencias', [])
                old.append({'id': str(f['fragmento_id']), 'documento_id': str(did),
                            'pagina_inicio': f['pagina_inicio'], 'pagina_fin': f['pagina_fin'],
                            'texto_original': f['texto'], 'entrada_e5': md['entrada_e5'], 'tokens': f['tokens'],
                            'titulo': doc['titulo'], 'seccion': f.get('seccion'),
                            'referencias': refs, 'fuente_id': doc['fuente_id']})
            children = list(generar(pages, doc, rights[did], tok))
            new.extend(children)
            for qid in groups.get(did, []):
                gold = qrels[qid]
                page = next(p for p in pages if p['numero'] == gold['pagina'])
                anchor = ann[qid]['ancla']
                located = localizar(page['texto_limpio'], anchor)
                if located is None:
                    # No inventar etiqueta cuando la anotación antigua no puede localizarse.
                    unit = None
                else:
                    a, b, aa, bb = located
                    unit = {'documento_id': str(did), 'pagina': gold['pagina'], 'inicio': a, 'fin': b,
                            'ancla_inicio': aa, 'ancla_fin': bb, 'texto_original': page['texto_limpio'][a:b],
                            'hechos_minimos': ann[qid]['hechos_minimos'], 'alcance': ann[qid]['alcance']}
                queries.append({'id': qid, 'pregunta': cases[qid]['pregunta'],
                                'documentos_positivos': gold['qrels_documentos_positivos_conocidos'],
                                'unidad': unit, 'uso': 'desarrollo; anotación previa asistida no exhaustiva'})
            inventory.append({'documento_id': str(did), 'fuente_id': doc['fuente_id'],
                              'titulo': doc['titulo'], 'idioma': doc['idioma'], 'paginas': nums,
                              'distractor': did in distractors, 'archivo_sha256': doc['archivo_sha256']})
        for qid, question in EXTRAS:
            queries.append({'id': qid, 'pregunta': question, 'documentos_positivos': [], 'unidad': None,
                            'uso': 'diagnóstico cualitativo sin gold; excluido de métricas de relevancia'})
        escribir_jsonl(OUT/'actual.jsonl', old)
        escribir_jsonl(OUT/'contextual.jsonl', new)
        # Los padres se conservan aparte: nunca se envían automáticamente al generador.
        parents = []
        for d in inventory:
            for page in r.db.execute('SELECT numero,texto_limpio FROM paginas WHERE documento_id=? ORDER BY numero', (int(d['documento_id']),)):
                if page['numero'] in d['paginas']:
                    parents.append({'documento_id': d['documento_id'], 'pagina': page['numero'], 'texto_original': page['texto_limpio']})
        escribir_jsonl(OUT/'padres.jsonl', parents)
    manifest = {'base_git': 'e18185f', 'version': VERSION, 'python': platform.python_version(),
                'documentos': inventory, 'consultas': queries, 'configuraciones': {'A': ['actual', 'small'],
                'B': ['contextual', 'small'], 'C': ['actual', 'base'], 'D': ['contextual', 'base']},
                'k': [5, 10], 'candidatos_rrf': 64, 'rerank': 32,
                'positivo_pasaje': 'Ancla localizada + cobertura >=70% del intervalo factual original, no solo documento.',
                'limites': ['Muestra enriquecida con páginas positivas y dos páginas sistemáticas por obra, diez obras distractoras.',
                            'El chunk actual que comienza en una página seleccionada puede terminar en la siguiente; efecto de borde documentado.',
                            'Anotaciones mínimas asistidas, no exhaustivas ni evaluación humana ciega.',
                            'Cuatro consultas abiertas sin gold no se cuentan como aciertos.'],
                'sha256': {str(p.relative_to(RAIZ)): sha(p) for p in [OUT/'actual.jsonl', OUT/'contextual.jsonl',
                    RAIZ/'evaluacion/qrels_desarrollo.json', RAIZ/'evaluacion/anotaciones_documentales_desarrollo.json',
                    RAIZ/'config/permisos_contexto.json', RAIZ/'src/memoria_economica/rag/almacenamiento/contextualizacion.py']}}
    freeze(OUT/'muestra.json', manifest)
    print(json.dumps({'documentos': len(inventory), 'distractores': sum(d['distractor'] for d in inventory),
                      'actual': len(old), 'contextual': len(new), 'consultas': len(queries),
                      'unidades_localizadas': sum(q['unidad'] is not None for q in queries)}, ensure_ascii=False), flush=True)


class ModeloExperimental:
    """Contrato E5 explícito sin descargar ni mezclar dimensión/modelo."""
    def __init__(self, nombre):
        os.environ['HF_HUB_OFFLINE'] = '1'
        os.environ['TRANSFORMERS_OFFLINE'] = '1'
        os.environ['TOKENIZERS_PARALLELISM'] = 'false'
        import torch
        from sentence_transformers import SentenceTransformer
        c = json.loads((RAIZ/('config/modelo_e5.json' if nombre == 'small' else 'config/modelo_e5_base_experimental.json')).read_text(encoding='utf-8'))
        folder = RAIZ/c['ruta_local']
        if not folder.resolve().is_relative_to((RAIZ/'models').resolve()):
            raise ValueError('Modelo fuera del directorio privado')
        for f in c['archivos']:
            if sha(folder/f['archivo']) != f['sha256']:
                raise ValueError('Pesos alterados')
        if nombre == 'base' and not c['completo']:
            raise ValueError('Descarga incompleta')
        torch.set_num_threads(8)
        self.torch = torch
        self.config = c
        self.modelo = SentenceTransformer(str(folder), device='cpu', local_files_only=True,
                    trust_remote_code=False, token=False, model_kwargs={'attn_implementation': 'sdpa'})
        self.modelo.float().eval()
        self.t = self.modelo.tokenizer
        if self.modelo.get_embedding_dimension() != c['dimension'] or self.modelo.max_seq_length != 512:
            raise ValueError('Arquitectura E5 incompatible')

    def representar(self, textos, tipo='pasaje'):
        import numpy as np
        prefix = 'query: ' if tipo == 'consulta' else 'passage: '
        if not textos or any(not t.startswith(prefix) for t in textos):
            raise ValueError('Prefijos inválidos')
        features = self.t(textos, padding=True, truncation=False, return_tensors='pt', verbose=False)
        sizes = features['attention_mask'].sum(dim=1).tolist()
        if max(sizes) > (512 if tipo == 'consulta' else 448):
            raise ValueError('No se permite truncar entradas E5')
        with self.torch.inference_mode():
            v = self.modelo(features)['sentence_embedding']
            v = self.torch.nn.functional.normalize(v, p=2, dim=1).cpu().numpy().astype('float32', copy=False)
        for row in v:
            validar_vector(row, self.config['dimension'])
        return np.ascontiguousarray(v)


def matriz(model, rows, folder, batch=8):
    """Bloques atómicos con entrada+revisión verificada al reanudar."""
    import numpy as np
    folder.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    fresh = 0
    vectors = []
    for offset in range(0, len(rows), batch):
        block = rows[offset:offset+batch]
        fingerprint = hashlib.sha256(json.dumps([model.config['revision'], [r['entrada_e5'] for r in block]], ensure_ascii=False).encode()).hexdigest()
        p = folder/f'{offset:07}.npz'
        if p.exists():
            with np.load(p, allow_pickle=False) as cache:
                if str(cache['sha']) != fingerprint:
                    raise ValueError('Checkpoint distinto del bloque actual')
                v = cache['vectores']
        else:
            v = model.representar([r['entrada_e5'] for r in block])
            temporary = p.with_suffix('.tmp')
            with temporary.open('wb') as out:
                np.savez(out, vectores=v, sha=fingerprint)
            temporary.replace(p)
            fresh += len(v)
        if v.shape != (len(block), model.config['dimension']):
            raise ValueError('Dimensión de checkpoint incorrecta')
        vectors.append(v)
        if offset % 160 == 0:
            print(folder.name, offset, '/', len(rows), flush=True)
    return np.concatenate(vectors), {'segundos': time.perf_counter()-start, 'vectores_nuevos': fresh,
                                    'total': len(rows), 'memoria': memoria_proceso()}


def positivo(row, query):
    """No aceptar mera coincidencia de documento ni de fragmento antiguo."""
    u = query['unidad']
    if not u or row['documento_id'] != u['documento_id']:
        return False
    # La unidad canónica debe aparecer con >=70% del contenido y el ancla factual.
    # Tokens lexicales conservan comparación incluso al cambiar chunking.
    def compact(t):
        return ''.join(t.lower().split())
    text = compact(row['texto_original'])
    evidence = u['texto_original']
    rel_a, rel_b = u['ancla_inicio']-u['inicio'], u['ancla_fin']-u['inicio']
    anchor = compact(evidence[rel_a:rel_b])
    if not anchor or anchor not in text:
        return False
    # Secuencia contigua coincidente, no bolsa de palabras o presencia del año.
    from difflib import SequenceMatcher
    gold = compact(evidence)
    match = SequenceMatcher(None, gold, text, autojunk=False).find_longest_match()
    return match.size/max(1, len(gold)) >= .7


def metricas(ranking, rows, query):
    selected = [rows[i] for i in ranking[:10]]
    doc_ranks = [i for i, r in enumerate(selected, 1) if r['documento_id'] in query['documentos_positivos']]
    passage_ranks = [i for i, r in enumerate(selected, 1) if positivo(r, query)]
    # Recall de unidades conocidas: un mínimo anotado por consulta, no recall exhaustivo.
    return {'doc_hit5': bool(doc_ranks and doc_ranks[0] <= 5), 'doc_hit10': bool(doc_ranks),
            'pasaje_recall5': bool(passage_ranks and passage_ranks[0] <= 5) if query['unidad'] else None,
            'pasaje_recall10': bool(passage_ranks) if query['unidad'] else None,
            'mrr10': 1/passage_ranks[0] if passage_ranks else (0 if query['unidad'] else None),
            'diversidad_documentos_top5': len({r['documento_id'] for r in selected[:5]}),
            'tokens_top3': sum(r['tokens'] for r in selected[:3])}


def ejecutar(nombre):
    import numpy as np
    import faiss
    manifest = json.loads((OUT/'muestra.json').read_text(encoding='utf-8'))
    for path, digest in manifest['sha256'].items():
        if sha(RAIZ/path) != digest:
            raise ValueError('Muestra, permisos o preprocesamiento cambiaron')
    codes = 'AB' if nombre == 'small' else 'CD'
    if all((OUT/(c+'.json')).exists() for c in codes):
        print('Ambas configuraciones completas; no se carga el modelo ni se repiten consultas.', flush=True)
        return
    start = time.perf_counter()
    model = ModeloExperimental(nombre)
    load = time.perf_counter()-start
    freeze(OUT/(nombre+'_modelo.json'), {'revision': model.config['revision'], 'dimension': model.config['dimension'],
                                       'archivos': model.config['archivos']})
    faiss.omp_set_num_threads(8)
    queries = manifest['consultas']
    query_vectors, query_ms = [], []
    # Se miden individualmente, sin caché; el primer tiempo es separado.
    for q in queries:
        t = time.perf_counter()
        query_vectors.append(model.representar(['query: '+q['pregunta']], 'consulta')[0])
        query_ms.append((time.perf_counter()-t)*1000)
    query_matrix = np.asarray(query_vectors, dtype='float32')
    for strategy, code in [('actual', 'A' if nombre == 'small' else 'C'),
                           ('contextual', 'B' if nombre == 'small' else 'D')]:
        path = OUT/(code+'.json')
        if path.exists():
            print(code, 'ya completo; se conserva.', flush=True)
            continue
        rows = leer_jsonl(OUT/(strategy+'.jsonl'))
        matrix, index_stats = matriz(model, rows, OUT/('bloques_'+code))
        index = faiss.IndexFlatIP(model.config['dimension'])
        index.add(matrix)
        if index.ntotal != len(rows) or not np.isfinite(matrix).all() or not np.allclose(np.linalg.norm(matrix, axis=1), 1, atol=2e-5):
            raise ValueError('Índice experimental inválido')
        # FAISS C++ en Windows no abre rutas Unicode: serializar con pathlib.
        (OUT/(code+'.faiss')).write_bytes(faiss.serialize_index(index).tobytes())
        db = sqlite3.connect(':memory:')
        db.execute("CREATE VIRTUAL TABLE textos USING fts5(titulo, texto, tokenize='unicode61 remove_diacritics 2')")
        db.executemany('INSERT INTO textos(rowid,titulo,texto) VALUES(?,?,?)', [(i+1, r['titulo'], r.get('texto_busqueda', r['texto_original'])) for i, r in enumerate(rows)])
        results = []
        for qi, q in enumerate(queries):
            t = time.perf_counter()
            scores, positions = index.search(query_matrix[qi:qi+1], min(64, len(rows)))
            vector_ms = (time.perf_counter()-t)*1000
            semantic = list(map(int, positions[0]))
            t = time.perf_counter()
            expr, _ = consulta_fts(q['pregunta'])
            lexical = [r[0]-1 for r in db.execute('SELECT rowid FROM textos WHERE textos MATCH ? ORDER BY bm25(textos) LIMIT 64', (expr,))] if expr else []
            lexical_ms = (time.perf_counter()-t)*1000
            fused = defaultdict(float)
            for ranking in (semantic, lexical):
                for rank, i in enumerate(ranking, 1):
                    fused[i] += 1/(60+rank)
            hybrid = sorted(fused, key=lambda i: (-fused[i], rows[i]['id']))
            for method, ranking in [('vectorial', semantic), ('lexica', lexical), ('hibrida', hybrid)]:
                results.append({'id': q['id'], 'metodo': method,
                    'evaluada': bool(q['documentos_positivos']), 'metricas': metricas(ranking, rows, q),
                    'embedding_ms': query_ms[qi], 'busqueda_vectorial_ms': vector_ms,
                    'busqueda_lexica_ms': lexical_ms,
                    'ranking': [rows[i]['id'] for i in ranking[:32]]})
        db.close()
        guardar(path, {'configuracion': code, 'modelo': nombre, 'revision': model.config['revision'],
                       'dimension': model.config['dimension'], 'carga_modelo_segundos': load,
                       'embedding_consulta_frio_ms': query_ms[0],
                       'embedding_consulta_caliente_mediana_ms': statistics.median(query_ms[1:]),
                       'indexacion': index_stats, 'bytes_indice': (OUT/(code+'.faiss')).stat().st_size,
                       'resultados': results})
        print(code, 'completo', index_stats, flush=True)


def resumir():
    summary = {}
    for code in 'ABCD':
        p = OUT/(code+'.json')
        if not p.exists():
            continue
        j = json.loads(p.read_text(encoding='utf-8'))
        methods = {}
        for method in ['vectorial', 'lexica', 'hibrida', 'reranking']:
            rs = [r for r in j['resultados'] if r['metodo'] == method and r['evaluada']]
            if not rs:
                continue
            methods[method] = {'n_documentos': len(rs), 'n_pasajes': sum(r['metricas']['mrr10'] is not None for r in rs)}
            for key in ['doc_hit5', 'doc_hit10', 'pasaje_recall5', 'pasaje_recall10', 'mrr10', 'tokens_top3', 'diversidad_documentos_top5']:
                values = [r['metricas'][key] for r in rs if r['metricas'][key] is not None]
                methods[method][key] = statistics.mean(values) if values else None
        summary[code] = {k: v for k, v in j.items() if k != 'resultados'} | {'metodos': methods}
    guardar(RAIZ/'docs/fase5b/comparacion.json', {'muestra': OUT.relative_to(RAIZ).as_posix(), 'configuraciones': summary,
        'advertencia': 'Recuperación de mínimos positivos conocidos, no exactitud de respuestas. Diagnósticos X1-X4 sin gold excluidos. Solo desarrollo.'})
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fase', choices=['preparar', 'small', 'base', 'resumir'], required=True)
    a = p.parse_args()
    if a.fase == 'preparar':
        preparar()
    elif a.fase == 'resumir':
        resumir()
    else:
        ejecutar(a.fase)


if __name__ == '__main__':
    main()
