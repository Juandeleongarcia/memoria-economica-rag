"""Índice histórico Qwen independiente; fusión por IDs y respaldo E5 sin escrituras."""
import hashlib
import json
from collections import OrderedDict
from time import monotonic,perf_counter
import faiss
import numpy as np
from ..ingesta.adquisicion import RAIZ
from .modelo_ollama import ModeloQwenEmbedding


def leer(path):return json.loads(path.read_text(encoding='utf-8-sig'))


class ConsultasQwen:
    """Un cliente y una caché para todos los índices del mismo modelo/protocolo."""
    def __init__(self,model,timeout=15):
        self.modelo=model['modelo'];self.cache=OrderedDict();self.reintentar=0
        self.client=ModeloQwenEmbedding(model,timeout=timeout)
        try:self.client.comprobar()
        except Exception:self.client.cerrar();raise

    def vector_consulta(self,pregunta):
        if pregunta in self.cache:
            self.cache.move_to_end(pregunta)
            return self.cache[pregunta]
        if monotonic()<self.reintentar:raise TimeoutError('Rama de embeddings en pausa')
        try:
            if pregunta not in self.cache:
                self.client.comprobar()
                self.cache[pregunta]=self.client.consulta(pregunta)
                while len(self.cache)>64:self.cache.popitem(last=False)
            self.cache.move_to_end(pregunta)
            return self.cache[pregunta]
        except Exception:
            self.reintentar=monotonic()+30
            raise

    def cerrar(self):self.cache.clear();self.client.cerrar()


class RefuerzoQwen(ConsultasQwen):
    def __init__(self,config,recuperador,corpus):
        def path(key):
            p=(RAIZ/config[key]).resolve()
            if not p.is_relative_to(RAIZ.resolve()):raise ValueError('Recurso fuera del proyecto')
            return p
        model=leer(path('config_modelo'));meta=leer(path('metadatos'));plan=leer(path('plan'))
        if model['modelo']!='qwen3-embedding:0.6b' or model['dimension']!=1024:raise ValueError('Modelo de refuerzo incompatible')
        for key in ('modelo','digest','dimension','protocolo'):
            if model[key]!=meta['modelo'][key]:raise ValueError('Modelo e índice incompatibles')
        data=path('indice').read_bytes()
        if hashlib.sha256(data).hexdigest()!=meta['sha256']:raise ValueError('Índice alterado')
        self.index=faiss.deserialize_index(np.frombuffer(data,dtype='uint8'))
        ids=set(map(int,faiss.vector_to_array(self.index.id_map)))
        if self.index.d!=1024 or self.index.ntotal!=meta['vectores'] or len(ids)!=self.index.ntotal:raise ValueError('Dimensión o identificadores incompatibles')
        jobs=path('trabajos');h=hashlib.sha256();jobids=set();docs=set()
        with jobs.open('rb') as f:
            for line in f:h.update(line)
        if h.hexdigest()!=plan['sha256_trabajos']:raise ValueError('Mapa de entradas alterado')
        with jobs.open(encoding='utf-8-sig') as f:
            for line in f:
                row=json.loads(line);i=int(row['id']);did=int(row['documento_id'])
                if i in jobids:raise ValueError('ID duplicado en el mapa')
                if i in corpus.rows:
                    expected=hashlib.sha256(corpus.rows[i]['representacion'].encode()).hexdigest()
                    current=corpus.rows[i]['documento_id']
                else:
                    expected=recuperador.entradas_indice.get(i);current=recuperador._mapa_fragmentos.get(i)
                actual=hashlib.sha256(('passage: '+row['entrada_qwen']).encode()).hexdigest()
                if expected!=actual or current!=did:raise ValueError('Entrada Qwen sin correspondencia canónica vigente')
                jobids.add(i);docs.add(did)
        if jobids!=ids or len(ids)!=plan['trabajos']:raise ValueError('Mapa e índice no coinciden')
        self.ids=ids;self.documentos=len(docs)
        self.ultima={'estado':'listo','activo':True,'candidatos':0}
        super().__init__(model,timeout=config.get('timeout_segundos',15))

    def buscar(self,pregunta,elegibles,limite=100):
        start=perf_counter()
        if monotonic()<self.reintentar:
            self.ultima=self.ultima|{'estado':'respaldo_e5','activo':False,'candidatos':0,'segundos':0}
            return []
        try:
            cached=pregunta in self.cache
            vector=self.vector_consulta(pregunta)
            _,ids=self.index.search(vector,self.index.ntotal)
            found=[int(i) for i in ids[0] if int(i) in elegibles][:limite]
            self.ultima={'estado':'utilizado','activo':True,'candidatos':len(found),'cache_consulta':cached,'segundos':round(perf_counter()-start,4)}
            return found
        except Exception as error:
            # No guardar preguntas, payloads ni mensajes de errores del proveedor.
            self.reintentar=monotonic()+30
            self.ultima={'estado':'respaldo_e5','activo':False,'candidatos':0,'error_tipo':type(error).__name__,'segundos':round(perf_counter()-start,4)}
            return []

    def estado(self):
        return {'modelo':self.modelo,'vectores':self.index.ntotal,'dimension':self.index.d,'documentos':self.documentos,**self.ultima}

    def cerrar(self):self.cache.clear();self.client.cerrar()
