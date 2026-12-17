"""Embeddings Qwen3 locales: endpoint de embeddings, nunca de generación."""
import json
from time import perf_counter
import httpx
import numpy as np
from ..ingesta.adquisicion import RAIZ

INSTRUCCION='Given a question about economic history, retrieve passages containing evidence that answers the question.'


class ModeloQwenEmbedding:
    def __init__(self,config=None,*,transporte=None,timeout=240):
        self.config=config or json.loads((RAIZ/'config/modelo_qwen_embedding.json').read_text(encoding='utf-8'))
        self.http=httpx.Client(base_url='http://127.0.0.1:11434',trust_env=False,timeout=timeout,transport=transporte)
        self.ultima_metrica={}

    def comprobar(self):
        models=self.http.get('/api/tags');models.raise_for_status()
        found=next((m for m in models.json()['models'] if m['name']==self.config['modelo']),None)
        if not found or found['digest']!=self.config['digest']:raise ValueError('Modelo de embeddings ausente o revisión distinta; no se descarga ni sustituye.')
        return found

    def representar(self,textos,tipo='pasaje'):
        if tipo not in ('pasaje','consulta'):raise ValueError('Tipo inválido')
        if not textos:return np.empty((0,self.config['dimension']),dtype='float32')
        if any(not isinstance(s,str) or not s.strip() for s in textos):raise ValueError('Entrada vacía')
        values=[f'Instruct: {INSTRUCCION}\nQuery: {s}' for s in textos] if tipo=='consulta' else textos
        start=perf_counter()
        response=self.http.post('/api/embed',json={'model':self.config['modelo'],'input':values,'truncate':False,
              'keep_alive':-1})
        response.raise_for_status();body=response.json();v=np.array(body['embeddings'],dtype='float32')
        if v.shape!=(len(values),self.config['dimension']) or not np.isfinite(v).all():raise ValueError('Dimensión o valores de embeddings incorrectos')
        norms=np.linalg.norm(v,axis=1,keepdims=True)
        if np.any(norms<1e-8):raise ValueError('Vector nulo')
        v/=norms
        self.ultima_metrica={'segundos':perf_counter()-start,'textos':len(values),'tokens':body.get('prompt_eval_count'),
            'carga_segundos':body.get('load_duration',0)/1e9,'servidor_segundos':body.get('total_duration',0)/1e9,
            'norma_previa_min':float(norms.min()),'norma_previa_max':float(norms.max())}
        return np.ascontiguousarray(v)

    def consulta(self,texto):return self.representar([texto],tipo='consulta')
    def cerrar(self):self.http.close()
