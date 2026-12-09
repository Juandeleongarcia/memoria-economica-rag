"""Descarga oficial explícita y reanudable de un clasificador, no un LLM generativo."""
import argparse
import hashlib
from memoria_economica.rag.ingesta.adquisicion import RAIZ, cliente_publico, huella, guardar_json, ahora

MODELO='cross-encoder/mmarco-mMiniLMv2-L12-H384-v1'
REVISION='1427fd652930e4ba29e8149678df786c240d8825'
ARCHIVOS=('README.md','config.json','model.safetensors','sentencepiece.bpe.model','special_tokens_map.json','tokenizer.json','tokenizer_config.json')


def main():
    p=argparse.ArgumentParser();p.add_argument('--descargar',action='store_true')
    if not p.parse_args().descargar:p.error('Requiere --descargar; jamás se descarga al consultar.')
    folder=RAIZ/'models/reranker'/REVISION;folder.mkdir(parents=True,exist_ok=True);records=[]
    with cliente_publico() as client:
        response=client.get(f'https://huggingface.co/api/models/{MODELO}/revision/{REVISION}',params={'blobs':'true'});response.raise_for_status();info=response.json()
        if info['sha']!=REVISION or info.get('cardData',{}).get('license')!='apache-2.0':raise ValueError('Revisión/licencia inesperada')
        files={f['rfilename']:f for f in info['siblings']}
        for name in ARCHIVOS:
            f=files[name];path=folder/name;digest=f.get('lfs',{}).get('sha256')
            if not path.exists() or path.stat().st_size!=f['size'] or digest and huella(path)!=digest:
                temp=path.with_suffix(path.suffix+'.part');start=temp.stat().st_size if temp.exists() else 0
                if start>f['size']:raise ValueError('Temporal demasiado grande')
                with client.stream('GET',f'https://huggingface.co/{MODELO}/resolve/{REVISION}/{name}',headers={'Range':f'bytes={start}-'} if start else {}) as r:
                    r.raise_for_status();append=start and r.status_code==206
                    if append and not r.headers.get('content-range','').startswith(f'bytes {start}-'):raise ValueError('Range no corresponde')
                    with temp.open('ab' if append else 'wb') as out:
                        for block in r.iter_bytes(1024**2):out.write(block)
                if temp.stat().st_size!=f['size'] or digest and huella(temp)!=digest:raise ValueError('Archivo no corresponde al oficial')
                temp.replace(path)
            if not digest:
                raw=path.read_bytes()
                if hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=f['blobId']:raise ValueError('Blob no corresponde')
            records.append({'archivo':name,'sha256':huella(path),'bytes':path.stat().st_size});print('verificado',name,path.stat().st_size,flush=True)
    guardar_json(RAIZ/'config/reranker.json',{'modelo':MODELO,'revision':REVISION,'licencia':'Apache-2.0',
        'url_oficial':f'https://huggingface.co/{MODELO}/tree/{REVISION}','ruta_local':folder.relative_to(RAIZ).as_posix(),
        'archivos':records,'verificado_utc':ahora(),'tipo':'clasificador_cross_encoder_no_generativo','activo':False})


if __name__=='__main__':main()
