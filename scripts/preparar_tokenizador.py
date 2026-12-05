"""Prepara solo el vocabulario E5, nunca pesos ni embeddings ni datos económicos."""
import argparse
import hashlib
import json
from pathlib import Path

from memoria_economica.rag.ingesta.adquisicion import RAIZ, cliente_publico, guardar_json


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--descargar-tokenizador',action='store_true');a=p.parse_args()
    destino=RAIZ/'models/tokenizers/multilingual-e5-small/tokenizer.json'
    config=RAIZ/'config/tokenizador_e5.json'
    c=json.loads(config.read_text(encoding='utf-8')) if config.exists() else None
    if config.exists() and destino.is_file():
        if hashlib.sha256(destino.read_bytes()).hexdigest()==c['sha256']:
            print('Tokenizador local verificado; sin solicitudes de red.');return
        raise ValueError('Hash distinto: no sobrescribir un tokenizador existente')
    if not a.descargar_tokenizador:p.error('Preparación explícita: --descargar-tokenizador')
    with cliente_publico() as cliente:
        if c:revision=c['revision']
        else:
            info=cliente.get('https://huggingface.co/api/models/intfloat/multilingual-e5-small');info.raise_for_status();revision=info.json()['sha']
        if len(revision)!=40 or any(c not in '0123456789abcdef' for c in revision):raise ValueError('Revisión no válida')
        url=f'https://huggingface.co/intfloat/multilingual-e5-small/resolve/{revision}/tokenizer.json'
        with cliente.stream('GET',url) as r:
            r.raise_for_status();destino.parent.mkdir(parents=True,exist_ok=True)
            temporal=destino.with_suffix('.part');cantidad=0
            with temporal.open('wb') as f:
                for bloque in r.iter_bytes(65536):
                    cantidad+=len(bloque)
                    if cantidad>30*1024**2:raise ValueError('Tokenizador fuera de límite')
                    f.write(bloque)
            from tokenizers import Tokenizer
            t=Tokenizer.from_file(str(temporal));assert len(t.encode('passage: Historia económica').ids)>2
            if c and hashlib.sha256(temporal.read_bytes()).hexdigest()!=c['sha256']:raise ValueError('Descarga distinta del vocabulario fijado; no activar')
            temporal.replace(destino)
    if not c:guardar_json(config,{'modelo':'intfloat/multilingual-e5-small','revision':revision,'ruta_local':destino.relative_to(RAIZ).as_posix(),'sha256':hashlib.sha256(destino.read_bytes()).hexdigest(),'url':url,'licencia':'MIT según ficha del modelo','solo_tokenizador':True,'limite_modelo':512,'max_tokens_fragmento':448,'objetivo_tokens_cuerpo':360,'solapamiento_tokens':48,'contexto_max_tokens':64,'min_tokens_fragmento':64})
    print('Vocabulario E5 preparado y fijado por hash; ningún peso ni embedding generado.')


if __name__=='__main__':main()
