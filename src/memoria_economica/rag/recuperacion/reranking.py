"""Clasificador local de relevancia; no genera texto ni descarga al consultar."""
import hashlib
import json
import sqlite3
import time
from ..ingesta.adquisicion import RAIZ,huella


class Reranker:
    def __init__(self):
        config=json.loads((RAIZ/'config/reranker.json').read_text(encoding='utf-8'));folder=RAIZ/config['ruta_local']
        if not folder.resolve().is_relative_to((RAIZ/'models').resolve()):raise ValueError('Ruta de modelo inválida')
        for f in config['archivos']:
            if huella(folder/f['archivo'])!=f['sha256']:raise ValueError('Reranker local alterado')
        import torch
        from sentence_transformers import CrossEncoder
        torch.set_num_threads(8)
        self.model=CrossEncoder(str(folder),device='cpu',max_length=512,local_files_only=True,trust_remote_code=False,token=False)
        self.model.model.eval();self.tokenizer=self.model.tokenizer;self.revision=config['revision']
        (RAIZ/'.cache').mkdir(exist_ok=True)
        self.cache=sqlite3.connect(RAIZ/'.cache/reranking.sqlite3')
        self.cache.execute('CREATE TABLE IF NOT EXISTS scores(clave TEXT PRIMARY KEY,score REAL NOT NULL,ventanas INTEGER NOT NULL)')

    def puntuar(self,query,rows):
        start=time.perf_counter();pairs=[];owners=[];scores={};windows={}
        qtokens=self.tokenizer.encode(query,add_special_tokens=False)
        if len(qtokens)>256:raise ValueError('Consulta demasiado larga para reranking sin truncación')
        budget=512-len(qtokens)-4
        keys={}
        for row in rows:
            fid=row['fragmento_id'];text=row['referencia']['titulo']+'\n'+row['texto']
            key=hashlib.sha256((self.revision+'\0'+query+'\0'+text).encode()).hexdigest();keys[fid]=key
            old=self.cache.execute('SELECT score,ventanas FROM scores WHERE clave=?',(key,)).fetchone()
            if old:scores[fid]=old[0];windows[fid]=old[1];continue
            tokens=self.tokenizer.encode(text,add_special_tokens=False);windows[fid]=0
            for offset in range(0,len(tokens),budget-48):
                # Ventanas exhaustivas solapadas SOLO para puntuar. El texto y las
                # referencias canónicas que se enviarán al generador no se alteran.
                window=self.tokenizer.decode(tokens[offset:offset+budget],skip_special_tokens=True)
                pairs.append((query,window));owners.append(fid);windows[fid]+=1
                if offset+budget>=len(tokens):break
        if pairs:
            values=self.model.predict(pairs,batch_size=8,show_progress_bar=False,convert_to_numpy=True)
            for fid,value in zip(owners,values):scores[fid]=max(scores.get(fid,float('-inf')),float(value))
            for fid in set(owners):self.cache.execute('INSERT OR REPLACE INTO scores VALUES(?,?,?)',(keys[fid],scores[fid],windows[fid]))
            self.cache.commit()
        for row in rows:
            row['score_reranker']=scores[row['fragmento_id']];row['ventanas_reranking']=windows[row['fragmento_id']]
        return sorted(rows,key=lambda r:(-r['score_reranker'],-r.get('score_fusion_avanzada',0),r['fragmento_id'])),{'pares_nuevos':len(pairs),'segundos':round(time.perf_counter()-start,4),'modelo':self.revision}
