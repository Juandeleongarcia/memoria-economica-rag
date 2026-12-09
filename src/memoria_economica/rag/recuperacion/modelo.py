"""E5 en CPU, sin red, sin credenciales y sin truncación implícita."""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
from pathlib import Path

import numpy as np

from ..ingesta.adquisicion import RAIZ, huella
from ..almacenamiento.tipos import identidad


def memoria_proceso():
    """Working set y pico del proceso; no memoria total del ordenador."""
    if os.name == 'nt':
        class Contadores(ctypes.Structure):
            _fields_ = [('cb',ctypes.c_ulong),('PageFaultCount',ctypes.c_ulong)] + [
                (n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize',
                'QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage',
                'QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        datos=Contadores();datos.cb=ctypes.sizeof(datos)
        if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(-1),ctypes.byref(datos),datos.cb):
            return {'rss_bytes':datos.WorkingSetSize,'pico_rss_bytes':datos.PeakWorkingSetSize}
    return {'rss_bytes':None,'pico_rss_bytes':None}


def configuracion_modelo(ruta=None):
    c=json.loads(Path(ruta or RAIZ/'config/modelo_e5.json').read_text(encoding='utf-8'))
    t=json.loads((RAIZ/'config/tokenizador_e5.json').read_text(encoding='utf-8'))
    if (c['modelo']!=t['modelo'] or c['revision']!=t['revision'] or c['dimension']!=384
            or c['limite_tokens']!=512 or c['max_tokens_documento']!=t['max_tokens_fragmento']
            or c['prefijo_consulta']!='query: ' or c['prefijo_pasaje']!='passage: '
            or c['normalizacion']!='L2' or c['dtype']!='float32'):
        raise ValueError('Configuración incompatible con el contrato E5 y la fragmentación vigente')
    if not (RAIZ/c['ruta_local']).resolve().is_relative_to((RAIZ/'models').resolve()):
        raise ValueError('El modelo debe estar en el directorio privado models')
    # La fecha, la ubicación física y los parámetros de rendimiento no alteran la función de embedding.
    semantica={k:v for k,v in c.items() if k not in ('verificado_utc','ruta_local','licencia_origen')}
    return c,identidad('embeddings-v1',semantica)


def sha_entrada(texto):
    return hashlib.sha256(texto.encode('utf-8')).hexdigest()


def validar_vector(v,dimension=384):
    a=np.asarray(v)
    if a.shape!=(dimension,) or a.dtype!=np.float32 or not np.isfinite(a).all():
        raise ValueError('Vector de dimensión, dtype o componentes inválidos')
    if not np.isclose(np.linalg.norm(a),1.0,atol=2e-5,rtol=0):
        raise ValueError('Vector no normalizado o nulo')
    return np.ascontiguousarray(a)


class ModeloE5:
    def __init__(self,hilos=4):
        if not 1<=hilos<=16:raise ValueError('Número de hilos fuera de rango')
        self.config,self.huella=configuracion_modelo()
        ruta=RAIZ/self.config['ruta_local']
        for f in self.config['archivos']:
            p=ruta/f['archivo']
            if not p.is_file() or huella(p)!=f['sha256']:raise ValueError('Modelo local ausente o alterado; preparar explícitamente')
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        os.environ['HF_HUB_DISABLE_PROGRESS_BARS']='1';os.environ['TOKENIZERS_PARALLELISM']='false'
        import torch
        from sentence_transformers import SentenceTransformer
        self.torch=torch;torch.set_num_threads(hilos)
        self.modelo=SentenceTransformer(str(ruta),device='cpu',local_files_only=True,
            trust_remote_code=False,token=False,model_kwargs={'attn_implementation':'sdpa'})
        self.modelo.float().eval();self.tokenizador=self.modelo.tokenizer
        if self.modelo.get_embedding_dimension()!=384:raise ValueError('Dimensión inesperada')
        if self.modelo.max_seq_length!=512:raise ValueError('Límite del modelo inesperado')

    def representar(self,textos,tipo='pasaje',tokens_esperados=None):
        if tipo not in ('pasaje','consulta'):raise ValueError('Tipo de entrada desconocido')
        if not textos: return np.empty((0,384),dtype=np.float32)
        prefijo='passage: ' if tipo=='pasaje' else 'query: '
        if any(not isinstance(s,str) or not s.startswith(prefijo) or not s[len(prefijo):].strip() for s in textos):
            raise ValueError('Prefijo E5 o contenido inválido')
        limite=self.config['max_tokens_documento'] if tipo=='pasaje' else self.config['limite_tokens']
        # Tokenización única y explícita; se evita SentenceTransformer.tokenize, que trunca por defecto.
        features=self.tokenizador(textos,padding=True,truncation=False,return_tensors='pt',verbose=False)
        longitudes=features['attention_mask'].sum(dim=1).tolist()
        if max(longitudes)>limite:raise ValueError('Entrada excesiva; no se trunca ni se fragmenta silenciosamente')
        if tokens_esperados is not None and longitudes!=list(tokens_esperados):
            raise ValueError('Tokens del modelo distintos de los registrados en SQLite')
        with self.torch.inference_mode():
            vectores=self.modelo(features)['sentence_embedding']
            vectores=self.torch.nn.functional.normalize(vectores,p=2,dim=1).cpu().numpy().astype('float32',copy=False)
        for v in vectores:validar_vector(v)
        return np.ascontiguousarray(vectores)

    def consulta(self,texto):
        if not isinstance(texto,str) or not texto.strip():raise ValueError('Consulta vacía')
        from collections import OrderedDict
        if not hasattr(self,'_cache_consultas'):self._cache_consultas=OrderedDict()
        key=texto.strip()
        if key not in self._cache_consultas:
            self._cache_consultas[key]=self.representar(['query: '+key],tipo='consulta')
        self._cache_consultas.move_to_end(key)
        while len(self._cache_consultas)>64:self._cache_consultas.popitem(last=False)
        return self._cache_consultas[key].copy()
