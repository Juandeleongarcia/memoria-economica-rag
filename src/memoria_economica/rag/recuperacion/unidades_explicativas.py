"""Piloto padre/hijo extractivo. No importa evaluaciones ni genera conocimiento."""
import hashlib
import json
import re
import sqlite3
from collections import Counter, defaultdict
from time import perf_counter

import faiss
import numpy as np

from .explicativa import DIR, RAIZ, PoliticaExplicativa, extraer, guardar, leer
from .bilingue import PlanificadorBilingue, expresion_or
from .lexico import normalizar
from ..motor.permisos import narrativo_propio

DATOS = RAIZ / 'data/processed/historico_fase12'
INDICE = RAIZ / 'indexes/historico_fase12'
MUESTRA = [0, 3, 4, 8, 9, 12, 13, 14, 17, 18, 21, 23, 24, 26, 29, 33]


def sha(s):
    return hashlib.sha256(s.encode('utf-8')).hexdigest()


def identidad(s):
    return int(sha('fase12:' + s)[:15], 16) + 1


def ventanas(texto, maximo=950):
    """Segmentos contiguos sin reescritura; no descartar silenciosamente el resto."""
    a = 0
    while a < len(texto):
        z = min(a + maximo, len(texto))
        if z < len(texto):
            cuts = []
            for m in re.finditer(r'[.!?](?=\s|$)', texto[a:z]):
                preceding = texto[a:a + m.end()].split()[-1].strip('.')
                if preceding.lower() in ('u.s', 'u.k', 'mr', 'mrs', 'dr', 'prof', 'st'):
                    continue
                cuts.append(m.end())
            if cuts and cuts[-1] >= 100:
                z = a + cuts[-1]
            else:
                space = texto.rfind(' ', a + 100, z)
                if space > a:
                    z = space
        while a < z and texto[a].isspace():
            a += 1
        if a < z:
            yield a, z
        a = z
        while a < len(texto) and texto[a].isspace():
            a += 1


def metadatos(doc, bloque, offset):
    """Etiquetas literales, no periodos inferidos ni relaciones inventadas."""
    body = bloque['texto']; norm = normalizar(body)
    terms = ['tariff', 'trade', 'inflation', 'unemployment', 'investment', 'debt',
             'gold', 'exchange', 'industrialization', 'exports', 'imports',
             'arancel', 'comercio', 'inflación', 'desempleo', 'inversión', 'deuda']
    geo = ['Europe', 'Africa', 'Asia', 'Japan', 'China', 'India', 'Brazil', 'Spain',
           'United States', 'United Kingdom', 'Latin America', 'España']
    events = ['Great Depression', 'First World War', 'Second World War', 'Bretton Woods',
              'New Deal', 'Cold War', 'Oil Embargo', 'Gran Depresión', 'Guerra Civil']
    relations = []
    for m in re.finditer(r'[^.!?]+[.!?]?(?:\s|$)', body):
        s = m.group().strip()
        if re.search(r'\b(?:because|therefore|resulted|led to|consequently|due to|as a result|porque|debido|provoc|consecuencia)\b', s, re.I):
            a = body.find(s, m.start())
            relations.append({'tipo': 'oracion_con_conector_no_relacion_validada', 'texto': s,
                              'inicio': offset + a, 'fin': offset + a + len(s)})
    find = lambda words: [x for x in words if re.search(r'\b' + re.escape(normalizar(x)) + r'\b', norm)]
    return {'seccion': bloque['seccion'], 'fecha_publicacion': doc['fecha_publicacion'],
            'periodo_historico': None, 'periodo_estado': 'No inferido: fechas mencionadas no equivalen a cobertura.',
            'fechas_mencionadas': sorted(set(re.findall(r'\b(?:18|19|20)\d{2}\b', body))),
            'territorios_mencionados': find(geo), 'conceptos_mencionados': find(terms),
            'acontecimientos_mencionados': find(events), 'relaciones_extractivas': relations}


def construir(modelo):
    """Reutiliza solo originales verificados; tres representaciones del mismo pool."""
    DATOS.mkdir(parents=True, exist_ok=True); INDICE.mkdir(parents=True, exist_ok=True)
    all_docs = leer(DIR / 'documentos.json'); policy = PoliticaExplicativa()
    docs = [all_docs[i] for i in MUESTRA]; parents = []; children = []; excluded = []
    for doc in docs:
        _, blocks = extraer(doc)
        canonical = '\n\n'.join(b['texto'] for b in blocks)
        if sha(canonical) != doc['archivo_sha256']:
            raise ValueError('Original/canónico incompatible')
        p = policy.documento(doc['archivo_sha256'], doc['documento_id'], 'historico9_' + str(doc['documento_id']))
        if not p or not p.get('llm_local_extractos') or p.get('groq_extractos'):
            raise ValueError('Documento no autorizado para este piloto local')
        offset = 0
        for i, block in enumerate(blocks):
            body = block['texto']; pid = identidad(doc['url'] + '\0' + str(offset))
            meta = metadatos(doc, block, offset)
            parent = {'id': pid, 'documento_id': doc['documento_id'], 'texto': body,
                      'offset_inicio': offset, 'offset_fin': offset + len(body), 'metadatos': meta,
                      'fragmento_id': pid, 'sha256_texto': sha(body), 'seccion': block['seccion'],
                      'titulo': doc['titulo'], 'url': doc['url'], 'licencia': doc['licencia'],
                      'licencia_url': doc['licencia_url'], 'pagina': None,
                      'pagina_estado': 'HTML/XML sin paginación; localizador de bloque original.', 'bloque': i + 1}
            parents.append(parent)
            for a, z in ventanas(body):
                t = body[a:z]
                if not narrativo_propio(t) or not re.search(r'[.!?]$', t):
                    excluded.append({'padre': pid, 'a': a, 'z': z, 'motivo': 'No narrativo o corte sin oración completa; original conservado.'})
                    continue
                # Mantener la cuarentena editorial ya vigente, sin corregir el original.
                if 'Oil prices rose sharply in 1979 as war broke out between Iran and Iraq' in t:
                    excluded.append({'padre': pid, 'a': a, 'z': z, 'motivo': 'Cuarentena editorial previa'}); continue
                fid = identidad(str(pid) + ':' + str(a) + ':' + str(z))
                ref = {'documento_id': doc['documento_id'], 'fuente_id': 'historico9_' + str(doc['documento_id']),
                       'titulo': doc['titulo'], 'institucion': doc['institucion'], 'autor': doc['autor'],
                       'url': doc['url'], 'archivo_sha256': doc['archivo_sha256'], 'sha256_original': doc['sha256'],
                       'fecha_publicacion': doc['fecha_publicacion'], 'pagina_inicio': None, 'pagina_fin': None,
                       'referencia_tipo': 'bloque_html_xml', 'linea_inicio': i + 1, 'linea_fin': i + 1,
                       'offset_canonico_inicio': offset + a, 'offset_canonico_fin': offset + z,
                       'licencia': doc['licencia'], 'licencia_url': doc['licencia_url']}
                parent.setdefault('referencia', dict(ref, offset_canonico_inicio=offset, offset_canonico_fin=offset + len(body)))
                children.append({'fragmento_id': fid, 'documento_id': doc['documento_id'], 'padre_id': pid,
                                 'texto': t, 'sha256_texto': sha(t), 'referencia': ref,
                                 'seccion': block['seccion'], 'metadatos': meta})
            offset += len(body) + 2
    parents_index = [p for p in parents if 'referencia' in p and 'Oil prices rose sharply in 1979 as war broke out between Iran and Iraq' not in p['texto']]
    guardar(DATOS / 'extractos.json', children)
    # El texto completo vive en los padres. Vectores hijos sin truncar se agregan por padre.
    original_rows = [json.loads(s) for s in (DIR / 'unidades.jsonl').read_text(encoding='utf-8').splitlines()]
    selected_ids = {d['documento_id'] for d in docs}
    old = [u for u in original_rows if u['documento_id'] in selected_ids]
    cachepath = INDICE / 'cache.npz'; cache = {}
    previous = RAIZ / 'indexes/historico_fase9/cache.npz'
    if previous.exists():
        with np.load(previous, allow_pickle=False) as a:
            cache.update(zip(a['claves'].tolist(), a['vectores']))
    if cachepath.exists():
        with np.load(cachepath, allow_pickle=False) as a:
            cache = dict(zip(a['claves'].tolist(), a['vectores']))
    manifest = {'documentos': len(docs), 'padres_completos': len(parents), 'hijos': len(children),
                'modelo': modelo.huella, 'muestra': [d['url'] for d in docs], 'modos': {}}
    for mode, rows in [('actuales', old), ('completas', parents_index), ('enriquecidas', parents_index)]:
        entries = []
        for u in rows:
            meta = u.get('metadatos', {})
            prefix = '' if mode == 'completas' else u['referencia']['titulo'] + ' | ' + u.get('seccion', '') + '\n'
            if mode == 'enriquecidas':
                prefix += ' | '.join(', '.join(meta.get(k, [])) for k in ('fechas_mencionadas', 'territorios_mencionados', 'conceptos_mencionados', 'acontecimientos_mencionados')) + '\n'
            # Subventanas solo para embedding. Cada tokenizado se mide; nunca truncar E5.
            pending = [(0, len(u['texto']))]
            while pending:
                a, z = pending.pop(0); rep = 'passage: ' + prefix + u['texto'][a:z]
                nt = len(modelo.tokenizador.encode(rep, add_special_tokens=True))
                if nt > modelo.config['max_tokens_documento']:
                    middle = (a + z) // 2; cut = u['texto'].rfind(' ', a + 1, middle)
                    if cut > a: middle = cut
                    if not a < middle < z:
                        raise ValueError('No se puede dividir sin truncar')
                    pending[:0] = [(a, middle), (middle, z)]; continue
                key = sha(modelo.huella + '\0' + rep)
                entries.append({'id': u['fragmento_id'], 'clave': key, 'representacion': rep, 'tokens': nt})
        missing = {e['clave']: e['representacion'] for e in entries if e['clave'] not in cache}
        pairs = list(missing.items())
        for start in range(0, len(pairs), 16):
            batch = pairs[start:start + 16]; vec = modelo.representar([v for _, v in batch])
            cache.update((k, v) for (k, _), v in zip(batch, vec))
            np.savez(cachepath, claves=np.array(list(cache)), vectores=np.array(list(cache.values()), dtype='float32'))
            print(mode, min(start + 16, len(pairs)), '/', len(pairs), flush=True)
        index = faiss.IndexIDMap2(faiss.IndexFlatIP(384))
        index.add_with_ids(np.array([cache[e['clave']] for e in entries], dtype='float32'), np.array([e['id'] for e in entries], dtype='int64'))
        faiss.serialize_index(index).tofile(INDICE / (mode + '.faiss'))
        guardar(DATOS / (mode + '.json'), rows)
        db = sqlite3.connect(DATOS / (mode + '.sqlite3'))
        db.executescript('CREATE VIRTUAL TABLE IF NOT EXISTS lexical USING fts5(texto); DELETE FROM lexical;')
        for u in rows:
            value = next(e['representacion'] for e in entries if e['id'] == u['fragmento_id'])
            db.execute('INSERT INTO lexical(rowid,texto) VALUES(?,?)', (u['fragmento_id'], value))
        db.commit(); db.close()
        manifest['modos'][mode] = {'filas': len(rows), 'vectores': len(entries), 'nuevos': len(missing),
                                   'tokens_max': max(e['tokens'] for e in entries),
                                   'indice_sha256': hashlib.sha256((INDICE / (mode + '.faiss')).read_bytes()).hexdigest()}
    guardar(DATOS / 'padres.json', parents); guardar(DATOS / 'exclusiones.json', excluded)
    guardar(INDICE / 'manifest.json', manifest)
    return manifest


class RecuperacionExplicativa:
    def __init__(self, modelo, reranker, mode='enriquecidas'):
        self.modelo = modelo; self.reranker = reranker; self.mode = mode
        self.policy = PoliticaExplicativa()
        self.rows = {u['fragmento_id']: u for u in leer(DATOS / (mode + '.json'))}
        manifest = leer(INDICE / 'manifest.json')
        data = (INDICE / (mode + '.faiss')).read_bytes()
        if hashlib.sha256(data).hexdigest() != manifest['modos'][mode]['indice_sha256']:
            raise ValueError('Índice experimental alterado')
        self.extractos = leer(DATOS / 'extractos.json')
        self.index = faiss.deserialize_index(np.frombuffer(data, dtype='uint8'))
        self.db = sqlite3.connect((DATOS / (mode + '.sqlite3')).as_uri() + '?mode=ro', uri=True)
        self.plan = PlanificadorBilingue(RAIZ / 'config/lexico_bilingue_ampliado.json')

    def buscar(self, q):
        start = perf_counter(); plan = self.plan.plan(q); scores = defaultdict(float)
        for query in plan['consultas']:
            _, ids = self.index.search(self.modelo.consulta(query), 32)
            for rank, fid in enumerate(dict.fromkeys(int(i) for i in ids[0] if i > 0)):
                scores[fid] += 1 / (61 + rank)
        expr = expresion_or(plan['grupos'])
        if expr:
            for rank, row in enumerate(self.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT 32', (expr,))):
                scores[row[0]] += 1 / (61 + rank)
        pool = [self.rows[i].copy() for i in sorted(scores, key=lambda k: -scores[k])[:24]]
        ranked, cost = self.reranker.puntuar(q, pool)
        self.policy.recargar(); selected = []; used = Counter()
        context_groups = []
        for parent in ranked:
            if self.mode == 'actuales':
                context_groups.append([parent]); continue
            children = [u for u in self.extractos if u['padre_id'] == parent['fragmento_id']]
            # Un párrafo completo si cabe; si excede el presupuesto, puntuar sus partes,
            # conservando siempre el original y localizadores del padre.
            if sum(len(u['texto']) for u in children) > 1800:
                children, _ = self.reranker.puntuar(q, [u.copy() for u in children])
            context_groups.append(children)
        # Una unidad de cada párrafo antes de ampliar cualquiera de ellos.
        # Evita agotar una obra con un solo párrafo largo.
        context_rows = [group[j] for j in range(max((len(g) for g in context_groups), default=0)) for group in context_groups if j < len(group)]
        for u in context_rows:
            ref = u['referencia']; key = ref['archivo_sha256']; p = self.policy.documento(key, u['documento_id'], ref['fuente_id'])
            if not p or not p.get('llm_local_extractos') or not p['recuperacion_textual']:
                continue
            t = u['texto']
            if any(normalizar(t) in normalizar(e['texto']) or normalizar(e['texto']) in normalizar(t) for e in selected):
                continue
            if used[key] + len(t) > p['max_caracteres_por_consulta'] or sum(len(e['texto']) for e in selected) + len(t) > 3600:
                continue
            if not self.policy.disponible(p, [t]):
                continue
            selected.append({'evidencia_id': 'D' + str(u['fragmento_id']), 'fragmento_id': u['fragmento_id'],
                             'texto': t, 'offset_extracto_inicio': 0, 'offset_extracto_fin': len(t),
                             'referencia': ref, 'permiso': p})
            used[key] += len(t)
            if len(selected) == 4:
                break
        return selected, {'modo': self.mode, 'segundos': perf_counter() - start, 'reranking': cost,
                          'ranking': [{'id': u['fragmento_id'], 'padre_id': u.get('padre_id'), 'score': u['score_reranker']} for u in ranked]}

    def cerrar(self):
        self.db.close()
