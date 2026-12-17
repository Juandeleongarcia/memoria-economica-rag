"""Adaptador de solo lectura del corpus e índice Wikipedia preparados externamente."""
import hashlib
import json
import re
import sqlite3
from time import perf_counter
from urllib.parse import urlparse,parse_qs
import faiss
import numpy as np
from ..ingesta.adquisicion import RAIZ
from .refuerzo_qwen import ConsultasQwen,leer


def sha(data):return hashlib.sha256(data).hexdigest()


class CorpusWikipedia:
    def __init__(self,config,recuperador,corpus,consultas=None):
        def path(key):
            p=(RAIZ/config[key]).resolve()
            if not p.is_relative_to(RAIZ.resolve()):raise ValueError('Recurso fuera del proyecto')
            return p
        model=leer(RAIZ/'config/modelo_qwen_embedding_06b.json');meta=leer(path('metadatos'))
        if model['modelo']!='qwen3-embedding:0.6b' or model['dimension']!=1024:raise ValueError('Modelo Wikipedia incompatible')
        for key in ('modelo','digest','dimension','protocolo','normalizacion','truncate'):
            if model[key]!=meta['modelo'][key]:raise ValueError('Protocolo Wikipedia incompatible')
        data=path('indice').read_bytes();content=path('corpus').read_bytes()
        if sha(data)!=meta['sha256'] or sha(content)!=meta['sha256_corpus']:raise ValueError('Hash Wikipedia incorrecto')
        self.index=faiss.deserialize_index(np.frombuffer(data,dtype='uint8'))
        ids=set(map(int,faiss.vector_to_array(self.index.id_map)))
        if self.index.d!=1024 or self.index.ntotal!=meta['vectores'] or len(ids)!=self.index.ntotal:raise ValueError('Índice Wikipedia incompatible')
        if ids&(set(recuperador._mapa_fragmentos)|set(corpus.rows)):raise ValueError('Colisión de fragmentos Wikipedia')
        # Los documentos reciben una identidad numérica estable; los IDs FAISS no cambian.
        rawdocs={};rows={};permissions={};dids=set();originales=path('originales')
        olddocs={d['documento_id'] for d in corpus.policy.documentos.values()}|set(recuperador.documentos)
        for line in content.decode('utf-8-sig').splitlines():
            u=json.loads(line);fid=u['id'];key=u['documento_id'];ref=u['referencia'];text=u['texto']
            if not re.fullmatch(r'wikipedia_(es|en)_[0-9]+',key) or type(fid) is not int or fid<=0 or fid in rows:raise ValueError('Identidad Wikipedia inválida')
            if key not in rawdocs:
                original=originales/(key.removeprefix('wikipedia_')+'.json');raw=original.read_bytes();doc=json.loads(raw)
                rawdocs[key]=(doc,sha(raw),re.sub(r'\s+',' ',doc['texto']).strip())
            doc,fingerprint,canonical=rawdocs[key]
            if key!=f"wikipedia_{doc['idioma']}_{doc['pageid']}" or u['titulo']!=ref['titulo']:raise ValueError('Artículo Wikipedia inconsistente')
            for name in ('titulo','url','url_revision','revision_id','revision_fecha','licencia','atribucion'):
                if str(ref[name])!=str(doc[name]):raise ValueError('Referencia Wikipedia distinta del original')
            url=urlparse(ref['url_revision']);article=urlparse(ref['url'])
            if url.scheme!='https' or url.hostname not in ('es.wikipedia.org','en.wikipedia.org') or article.hostname!=url.hostname or parse_qs(url.query).get('oldid')!=[str(ref['revision_id'])]:raise ValueError('Revisión Wikipedia inválida')
            license=ref['licencia'];license_url=urlparse(license['url'])
            if license_url.scheme!='https' or license_url.hostname!='creativecommons.org' or not license_url.path.startswith('/licenses/by-sa/4.0/') or not ref['atribucion'].strip():raise ValueError('Licencia Wikipedia no admitida')
            if not text.strip() or text not in canonical or u['entrada_qwen']!=f"Titulo: {u['titulo']}\nSeccion: {u['seccion']}\n{text}":raise ValueError('Texto Wikipedia no corresponde al original')
            did=int(sha(('wikipedia:'+key+':'+str(ref['revision_id'])).encode())[:15],16)+1
            if did in olddocs:raise ValueError('Colisión de documento Wikipedia')
            dids.add(did);source=key
            condition=(f"{ref['atribucion']}. Artículo: {ref['titulo']}. {ref['url']}. "
                f"Revisión {ref['revision_id']} ({ref['revision_fecha']}): {ref['url_revision']}. "
                f"Licencia {license['text']}: {license['url']}. Extracto del texto, sin imágenes. "
                'La respuesta puede incluir síntesis o traducción; conservar atribución e indicar cambios y aplicar compartir igual cuando corresponda. Sin aval de Wikipedia.')
            p={'archivo_sha256':fingerprint,'documento_id':did,'fuente_id':source,'titulo':ref['titulo'],
               'institucion':'Wikipedia','url_original':ref['url_revision'],'licencia':license['text'],'condicion':condition,
               'justificacion':'Registro de licencia y revisión aportado con el corpus, contrastado con el original local; uso de extractos con atribución.',
               'perfil_verificado':'wikipedia_cc_by_sa_4_local','groq_extractos':False,'local_extractos':True,
               'llm_local_extractos':True,'recuperacion_textual':True,'max_caracteres_por_consulta':1800,
               'palabras_obra':len(doc['texto'].split()),'avisos_respuesta':[condition]}
            if fingerprint in corpus.policy.documentos:raise ValueError('No sobrescribir permiso existente')
            if fingerprint in permissions and permissions[fingerprint]!=p:raise ValueError('Documento Wikipedia inconsistente')
            permissions[fingerprint]=p
            reference={**ref,'documento_id':did,'documento_id_original':key,'fuente_id':source,'archivo_sha256':fingerprint,
                       'institucion':'Wikipedia','autor':f"{ref['atribucion']} · revisión {ref['revision_id']} · {license['text']}",
                       'url_articulo':ref['url'],'url':ref['url_revision'],'url_original':ref['url'],
                       'licencia':license['text'],'licencia_url':license['url'],'fecha_publicacion':ref['revision_fecha'],
                       'pagina_inicio':None,'pagina_fin':None,'referencia_tipo':'articulo_wikipedia_revision'}
            rows[fid]={'fragmento_id':fid,'documento_id':did,'texto':text,'sha256_texto':sha(text.encode()),
                       'seccion':u['seccion'],'referencia':reference}
        if set(rows)!=ids or len(dids)!=meta['documentos'] or len(permissions)!=len(dids):raise ValueError('Mapa Wikipedia incompleto o documentos duplicados')
        for start in range(0,self.index.ntotal,512):
            v=self.index.index.reconstruct_n(start,min(512,self.index.ntotal-start))
            if not np.isfinite(v).all() or not np.allclose(np.linalg.norm(v,axis=1),1,atol=2e-5):raise ValueError('Vectores Wikipedia inválidos')
        self.rows=rows;self.permisos=permissions;self.documentos=len(dids);self.ids=ids;self.propias=consultas is None
        # FTS5 efímero: no altera ninguna SQLite ni índice persistente existente.
        self.db=sqlite3.connect(':memory:')
        try:
            self.db.execute('CREATE VIRTUAL TABLE lexical USING fts5(texto)')
            self.db.executemany('INSERT INTO lexical(rowid,texto) VALUES (?,?)',((i,r['referencia']['titulo']+' '+r['seccion']+' '+r['texto']) for i,r in rows.items()))
            self.consultas=consultas or ConsultasQwen(model,timeout=config.get('timeout_segundos',15))
        except Exception:self.db.close();raise
        self.ultima={'estado':'listo','activo':True,'candidatos':0}

    def buscar(self,pregunta,elegibles,limite=100):
        start=perf_counter()
        try:
            vector=self.consultas.vector_consulta(pregunta)
            _,ids=self.index.search(vector,self.index.ntotal)
            found=[int(i) for i in ids[0] if int(i) in elegibles][:limite]
            self.ultima={'estado':'utilizado','activo':True,'candidatos':len(found),'segundos':round(perf_counter()-start,4)}
            return found
        except Exception as error:
            self.ultima={'estado':'respaldo_e5_fts5','activo':False,'candidatos':0,'error_tipo':type(error).__name__}
            return []

    def lexical(self,expresion,elegibles,limite=100):
        try:return [r[0] for r in self.db.execute('SELECT rowid FROM lexical WHERE lexical MATCH ? ORDER BY bm25(lexical) LIMIT ?',(expresion,limite)) if r[0] in elegibles]
        except sqlite3.Error:return []

    def estado(self):
        return {'modelo':'qwen3-embedding:0.6b','vectores':self.index.ntotal,'dimension':self.index.d,
                'documentos':self.documentos,'permisos_registrados':len(self.permisos),'fts5':'memoria',**self.ultima}

    def cerrar(self):
        self.db.close()
        if self.propias:self.consultas.cerrar()
