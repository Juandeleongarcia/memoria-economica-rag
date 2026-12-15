"""Recuperación global y por título; artefacto adicional, corpus/FAISS originales intactos."""
from collections import defaultdict,Counter
import hashlib
import json
from time import perf_counter
import numpy as np
import faiss
from ..ingesta.adquisicion import RAIZ
from ..motor.simple import ContextoSimple
from ..motor.fundamentado import ventanas_explicativas
from ..motor.permisos import PoliticaPermisos
from .bilingue import PlanificadorBilingue,expresion_or
from .lexico import normalizar
from .cobertura import perfil

ART=RAIZ/'indexes/jerarquico_fase8'

def elegibles(r,p):
    from .buscador import fuentes_sin_recuperacion
    p.recargar();out={};blocked=fuentes_sin_recuperacion()
    for did,d in r.documentos.items():
        a=p.documento(d['archivo_sha256'],did,d['fuente_id'])
        if a and d['fuente_id'] not in blocked and a['recuperacion_textual'] and a['local_extractos'] and a.get('llm_local_extractos',a['groq_extractos']) and not a.get('saldo_previo_no_certificado'):out[did]=d
    return out

def construir_titulos(r):
    r.preparar();docs=elegibles(r,PoliticaPermisos());ART.mkdir(parents=True,exist_ok=True)
    ids=sorted(docs);texts=['passage: '+docs[i]['bibliografia']['titulo'] for i in ids]
    vectors=[]
    for start in range(0,len(ids),8):vectors.append(r.modelo.representar(texts[start:start+8],tipo='pasaje'))
    np.savez(ART/'titulos.npz',ids=np.array(ids,dtype=np.int64),vectores=np.concatenate(vectors))
    manifest={'version':1,'modelo':r.modelo.huella,'documentos':[{'id':i,'archivo_sha256':docs[i]['archivo_sha256'],'titulo':docs[i]['bibliografia']['titulo']} for i in ids],
        'sha256':hashlib.sha256((ART/'titulos.npz').read_bytes()).hexdigest(),'uso':'índice adicional de títulos reales; sin resúmenes ni datos de evaluación'}
    (ART/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    return manifest

class RecuperacionJerarquica:
    def __init__(self,r,config_lexico=None,seleccion_conceptual=False):
        self.r=r;self.p=PoliticaPermisos();self.planificador=PlanificadorBilingue(config_lexico);self.ctx=ContextoSimple(r)
        self.seleccion_conceptual=seleccion_conceptual
        manifest=json.loads((ART/'manifest.json').read_text(encoding='utf-8'))
        if hashlib.sha256((ART/'titulos.npz').read_bytes()).hexdigest()!=manifest['sha256']:raise ValueError('Índice de títulos alterado')
        self.manifest=manifest
        with np.load(ART/'titulos.npz',allow_pickle=False) as a:self.ids=a['ids'].copy();self.vectors=a['vectores'].copy()
        for d in manifest['documentos']:
            real=r.documentos.get(d['id'])
            if real is None or real['archivo_sha256']!=d['archivo_sha256'] or real['bibliografia']['titulo']!=d['titulo']:raise ValueError('Actualizar explícitamente índice de títulos')
        self.ultimo=None

    def buscar(self,q,rerank=True,jerarquia=True):
        start=perf_counter();docs=elegibles(self.r,self.p);plan=self.planificador.plan(q);self.r.preparar()
        idsmap=self.r._mapa_fragmentos;pool={};scores=defaultdict(float);branches=[];title_ranks=[]
        def add(name,ids,weight):
            unique=list(dict.fromkeys(map(int,ids)));branches.append({'rama':name,'ids':unique})
            for rank,fid in enumerate(unique,1):scores[fid]+=weight/(60+rank)
        for qi,query in enumerate(plan['consultas']):
            vector=self.r.modelo.consulta(query)
            values,ids=self.r.indice.search(vector,self.r.indice.ntotal)
            pairs=[(int(fid),float(v)) for fid,v in zip(ids[0],values[0]) if idsmap.get(int(fid)) in docs]
            add('semantica_'+str(qi),[fid for fid,_ in pairs[:96]],1/len(plan['consultas']))
            if jerarquia:
                cos=self.vectors@vector[0];order=np.argsort(-cos)
                selected=[int(self.ids[i]) for i in order if int(self.ids[i]) in docs][:8]
                title_ranks.append({'consulta':query,'documentos':selected})
                count=Counter();hier=[]
                for fid,_ in pairs:
                    did=idsmap[fid]
                    if did in selected and count[did]<3:hier.append(fid);count[did]+=1
                    if len(hier)>=len(selected)*3:break
                add('titulos_'+str(qi),hier,.85/len(plan['consultas']))
        expr=expresion_or(plan['grupos']);lex=[]
        if expr and docs:
            marks=','.join('?'*len(docs))
            lex=[row[0] for row in self.r.db.execute(f'''SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid
                WHERE fragmentos_fts MATCH ? AND f.documento_id IN ({marks}) ORDER BY bm25(fragmentos_fts),f.fragmento_id LIMIT 160''',[expr,*docs])]
        add('lexica_bilingue_or',lex,1.)
        ranked=sorted(scores,key=lambda fid:(-scores[fid],fid));fused=list(ranked)
        # Mantener representantes de la rama jerárquica antes de recortar por RRF.
        keep=list(ranked[:48])
        if jerarquia:
            for branch in branches:
                if branch['rama'].startswith('titulos_'):
                    per=Counter()
                    for fid in branch['ids']:
                        if per[idsmap[fid]]>=1:continue
                        if fid not in keep:keep.append(fid)
                        per[idsmap[fid]]+=1
        keep=keep[:80];rows=self.r._filas(list(dict.fromkeys(ranked[:100]+keep)))
        for fid in rows:rows[fid]['score_fusion_avanzada']=scores[fid]
        classification={}
        ordered=[rows[fid] for fid in keep]
        if rerank:ordered,classification=self.ctx.puntuar(q,ordered)
        # No confundir rango de fragmento con elección del extracto literal final.
        units=[]
        for f in ordered[:20]:
            for a,b in ventanas_explicativas(f['texto']):
                units.append({'fragmento_id':f"{f['fragmento_id']}:{a}:{b}",'original_id':f['fragmento_id'],'documento_id':f['documento_id'],
                    'texto':f['texto'][a:b],'referencia':f['referencia'],'inicio':a,'fin':b,'score_fusion_avanzada':scores[f['fragmento_id']]})
        if units:
            units,unitcost=self.ctx.puntuar(q,units)
        else:unitcost={}
        selected=[];rest=list(units);total=0;books=Counter();events=set();aspects=set()
        while rest and len(selected)<4:
            choices=[]
            for rank,u in enumerate(rest):
                if any(u['original_id']==s['original_id'] or normalizar(u['texto']) in normalizar(s['texto']) or normalizar(s['texto']) in normalizar(u['texto']) for s in selected):continue
                ref=u['referencia'];d=self.p.documento(ref['archivo_sha256'],u['documento_id'],ref['fuente_id'])
                if not d or total+len(u['texto'])>3200 or books[ref['archivo_sha256']]+len(u['texto'])>d['max_caracteres_por_consulta']:continue
                if not self.p.disponible(d,[*[s['texto'] for s in selected if s['referencia']['archivo_sha256']==ref['archivo_sha256']],u['texto']]):continue
                ts,es,asp=perfil(q,u['texto']);value=1/(1+rank/8)+.4*len(es-events)+.25*len(asp-aspects)
                choices.append((value,u,es,asp))
            if not choices:break
            _,best,es,asp=max(choices,key=lambda v:v[0]);selected.append(best);rest.remove(best)
            total+=len(best['texto']);books[best['referencia']['archivo_sha256']]+=len(best['texto']);events|=es;aspects|=asp
        if self.seleccion_conceptual:
            from .seleccion_conceptual import elegir_por_conceptos
            selected=elegir_por_conceptos(units,q,plan,self.r,self.p)
        evidence=[{'evidencia_id':'D'+str(u['original_id']),'fragmento_id':u['original_id'],'texto':u['texto'],
            'offset_extracto_inicio':u['inicio'],'offset_extracto_fin':u['fin'],'referencia':u['referencia'],
            'permiso':self.p.documento(u['referencia']['archivo_sha256'],u['documento_id'],u['referencia']['fuente_id'])} for u in selected]
        diag={'plan':plan,'ramas':branches,'documentos_titulos':title_ranks,'fusion':fused,'antes_reranking':keep,
              'despues_reranking':[f['fragmento_id'] for f in ordered],'unidades':[dict(u) for u in units],
              'reranking':classification,'reranking_unidades':unitcost,'segundos':perf_counter()-start,'caracteres_contexto':sum(len(e['texto']) for e in evidence),'seleccion_conceptual':self.seleccion_conceptual}
        self.ultimo=diag
        return evidence,diag,ordered,rows
