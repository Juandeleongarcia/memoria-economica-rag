"""Recuperación multietapa local; sin LLM, golds, búsquedas web o respuestas fijas."""
from collections import defaultdict
from dataclasses import replace
import json
import re
import time
from ..ingesta.adquisicion import RAIZ
from .lexico import normalizar,consulta_fts
from .buscador import Filtros,seleccionar_diversos
from .cobertura import enriquecer,elegir,episodios


def expandir(query,ontologia):
    normal=normalizar(query);matches=[]
    for entry in ontologia['conceptos']:
        if any(re.search(r'(?<!\w)'+re.escape(normalizar(alias))+r'(?!\w)',normal) for alias in entry['alias']):matches.append(entry)
    terms=list(dict.fromkeys(t for e in matches for t in e['terminos']))
    expanded=query+' — '+'; '.join(terms) if terms else query
    # Dos cláusulas como máximo; no títulos de documentos inventados por un LLM.
    clauses=[s.strip(' .¿?') for s in re.split(r'(?i)\b(?:y compara|y explica|ademas|por otro lado)\b',query) if len(s.strip())>25]
    # Consultas de facetas bilingües: acontecimientos separados y dimensiones
    # solicitadas, sin nombres de documentos ni respuestas del banco.
    aspectos=[]
    for patron,termino in [('caus|factor|origin','causes factors origins'),('consecuenc|efecto|impact','consequences effects impact'),('politic|medida|combat','policy measures response'),('diferenc|compar|similit','comparison differences'),('financi|deuda','government finance borrowing bonds debt'),('distribut|dependen','distributional effects dependence')]:
        if re.search(patron,normal):aspectos.append(termino)
    facetas=[' '.join([*e['terminos'][:3],*aspectos]) for e in matches[:2]]
    queries=list(dict.fromkeys([query,expanded,*facetas,*clauses[:2]]))[:4]
    # Dos acontecimientos con el sustantivo elíptico compartido: dos focos, no
    # cuatro búsquedas independientes de causas/consecuencias/políticas.
    match=re.search(r'((?:crisis|guerras?|recesiones?|devaluaciones?)[^\d.!?]{0,55})((?:19|20)\d{2})\s*(?:y|frente a|versus)\s*(?:la de |el de )?((?:19|20)\d{2})',normal)
    if episodios(query) and match:
        focused=[match[1].strip()+' '+year for year in (match[2],match[3])]
        queries=list(dict.fromkeys([query,*focused,expanded]))[:4]
    # La puntuación y los signos interrogativos no justifican repetir una búsqueda.
    unique={}
    for q in queries:unique.setdefault(normalizar(q),q)
    return list(unique.values()),[e['id'] for e in matches]


class RecuperacionAvanzada:
    def __init__(self,retriever,config=None):
        self.r=retriever;self.config=config or json.loads((RAIZ/'config/recuperacion_avanzada.json').read_text(encoding='utf-8'))
        self.ontology=json.loads((RAIZ/'config/ontologia_economica.json').read_text(encoding='utf-8'));self.reranker=None

    def buscar(self,query,top_k=8,filtros=None):
        self.r.db.execute('BEGIN')
        try:return self._buscar(query,top_k,filtros)
        finally:self.r.db.rollback()

    def _buscar(self,query,top_k=8,filtros=None):
        if not self.config.get('activo',False):return self.r.buscar(query,top_k=top_k,filtros=filtros)
        start=time.perf_counter();filtros=filtros or Filtros();queries,concepts=expandir(query,self.ontology)
        pool={};scores=defaultdict(float);searches=[]
        n=self.config.get('candidatos',120)
        for subquery in queries:
            result=self.r.buscar(subquery,top_k=min(n,100),candidatos=n,filtros=filtros,diversidad=False);searches.append(result['tiempos_ms'])
            for rank,row in enumerate(result['resultados'],1):
                fid=row['fragmento_id'];pool.setdefault(fid,row);scores[fid]+=1/(60+rank)
        # Ampliar candidatos desde el periodo del acontecimiento. Es una rama
        # adicional, no un filtro que descarte explicaciones retrospectivas.
        periodos=[e['periodo'] for e in self.ontology['conceptos'] if e['id'] in concepts and e.get('periodo')]
        temporal=None
        if periodos and not episodios(query) and self.config.get('rama_temporal',True):
            low=min(p[0] for p in periodos);high=max(p[1] for p in periodos)
            if filtros.desde is not None:low=max(low,filtros.desde)
            if filtros.hasta is not None:high=min(high,filtros.hasta)
            if low<=high:
                temporal=[low,high]
                scoped=self.r.buscar(query,top_k=32,candidatos=80,filtros=replace(filtros,desde=low,hasta=high),diversidad=False)
                searches.append(scoped['tiempos_ms'])
                for rank,row in enumerate(scoped['resultados'],1):
                    fid=row['fragmento_id'];pool.setdefault(fid,row)['candidato_temporal']=True;scores[fid]+=.7/(60+rank)
        # Metadatos de título/etiquetas, si el índice auxiliar ha sido construido.
        if self.config.get('metadatos') and self.r.db.execute("SELECT 1 FROM sqlite_master WHERE name='metadatos_documentos_fts'").fetchone():
            expression,_=consulta_fts(queries[-1])
            docids=[r[0] for r in self.r.db.execute('SELECT rowid FROM metadatos_documentos_fts WHERE metadatos_documentos_fts MATCH ? ORDER BY bm25(metadatos_documentos_fts) LIMIT 8',(expression,))] if expression else []
            sources=tuple(dict.fromkeys(self.r.documentos[d]['fuente_id'] for d in docids if d in self.r.documentos))
            if sources:
                if filtros.fuentes:sources=tuple(s for s in sources if s in filtros.fuentes)
                if sources:
                    result=self.r.buscar(queries[-1],top_k=50,candidatos=100,filtros=replace(filtros,fuentes=sources),diversidad=False)
                    for rank,row in enumerate(result['resultados'],1):
                        fid=row['fragmento_id'];pool.setdefault(fid,row)['candidato_metadatos']=True;scores[fid]+=.7/(60+rank)
        rows=list(pool.values())
        for row in rows:row['score_fusion_avanzada']=scores[row['fragmento_id']]
        rows.sort(key=lambda r:(-r['score_fusion_avanzada'],r['fragmento_id']))
        if self.config.get('vecinos'):
            ids=[]
            for row in rows[:8]:
                for direction,op,order in ((-1,'<','DESC'),(1,'>','ASC')):
                    other=self.r.db.execute(f'SELECT fragmento_id FROM fragmentos_vigentes WHERE documento_id=? AND offset_inicio {op} ? ORDER BY offset_inicio {order} LIMIT 1',(row['documento_id'],row['offset_inicio'])).fetchone()
                    if other:ids.append(other[0])
            for fid,row in self.r._filas(list(dict.fromkeys(ids))).items():
                if fid not in pool:row['score_fusion_avanzada']=0.;row['vecino_contextual']=True;rows.append(row)
        rerank={}
        if self.config.get('reranker'):
            if self.reranker is None:
                from .reranking import Reranker
                self.reranker=Reranker()
            limit=self.config.get('max_rerank',64)
            neighbours=[r for r in rows if r.get('vecino_contextual')][:min(16,limit//4)]
            metadata=[r for r in rows if r.get('candidato_metadatos')][:min(16,limit//4)]
            temporales=[r for r in rows if r.get('candidato_temporal')][:min(16,limit//4)]
            initial=[r for r in rows if not r.get('vecino_contextual')][:max(0,limit-len(neighbours)-len(metadata)-len(temporales))]
            candidates=list({r['fragmento_id']:r for r in initial+metadata+temporales+neighbours}.values())
            for row in rows:
                if len(candidates)>=limit:break
                if row['fragmento_id'] not in {r['fragmento_id'] for r in candidates}:candidates.append(row)
            scoring_query=enriquecer(query) if self.config.get('rerank_enriquecido',False) else queries[1] if self.config.get('rerank_query')=='expandida' and len(queries)>1 else query
            rows,rerank=self.reranker.puntuar(scoring_query,candidates)
        selected=elegir(query,rows,top_k) if self.config.get('cobertura',False) else seleccionar_diversos(rows,top_k,max_por_documento=self.config.get('max_por_documento',2),solapamiento_maximo=.35)
        has_metadata=bool(self.r.db.execute("SELECT 1 FROM sqlite_master WHERE name='metadatos_documentos'").fetchone())
        for row in selected:
            doc=self.r.db.execute('SELECT contenido_json FROM metadatos_documentos WHERE documento_id=? AND archivo_sha256=?',(row['documento_id'],row['referencia']['archivo_sha256'])).fetchone() if has_metadata else None
            row['metadata_versionado']={'version':1,'fragmento_id':str(row['fragmento_id']),'documento_id':str(row['documento_id']),'pagina':{'inicio':row['pagina_inicio'],'fin':row['pagina_fin']},'seccion':row.get('seccion'),'idioma':row['idioma'],'documento':json.loads(doc[0]) if doc else None}
        return {'ruta':'documental','consulta':query,'metodo':'hibrida_avanzada','resultados':selected,
            'tiempos_ms':{'total_ms':round((time.perf_counter()-start)*1000,3),
                **{k:round(sum(s.get(k,0) for s in searches),3) for k in ('embedding_consulta_ms','faiss_ms','fts5_ms','fusion_referencias_diversidad_ms')},
                'reranking_ms':round(rerank.get('segundos',0)*1000,3)},
            'diagnostico':{'consultas':queries,'conceptos':concepts,'rama_temporal':temporal,'candidatos_unicos':len(pool),'reranking':rerank,'suficiencia_factual':'no certificada; requiere validación'},'indice_id':self.r.meta['indice_id']}
