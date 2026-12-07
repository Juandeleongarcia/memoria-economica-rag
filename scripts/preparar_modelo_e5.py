"""Descarga explícita de E5 oficial; la recuperación posterior funciona sin red."""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from pathlib import Path

from memoria_economica.rag.ingesta.adquisicion import RAIZ, cliente_publico, guardar_json, huella, ahora

ARCHIVOS = ('config.json', 'modules.json', 'sentence_bert_config.json',
            '1_Pooling/config.json', 'special_tokens_map.json', 'tokenizer_config.json',
            'tokenizer.json', 'sentencepiece.bpe.model', 'model.safetensors')


def preparar():
    t = json.loads((RAIZ/'config/tokenizador_e5.json').read_text(encoding='utf-8'))
    destino = RAIZ/'models/multilingual-e5-small'/t['revision']
    destino.mkdir(parents=True, exist_ok=True)
    with cliente_publico() as cliente:
        info = cliente.get(f"https://huggingface.co/api/models/{t['modelo']}/revision/{t['revision']}", params={'blobs':'true'})
        info.raise_for_status(); info = info.json()
        if info['sha'] != t['revision'] or info.get('cardData',{}).get('license') != 'mit':
            raise ValueError('Revisión o licencia oficial inesperada')
        catalogo = {f['rfilename']:f for f in info['siblings']}; registros = []
        for nombre in ARCHIVOS:
            f = catalogo[nombre]; p = destino/nombre; p.parent.mkdir(parents=True, exist_ok=True)
            esperado = f.get('lfs',{}).get('sha256')
            if nombre == 'tokenizer.json': esperado = t['sha256']
            if not p.exists() and nombre == 'tokenizer.json':
                original = RAIZ/t['ruta_local']
                if original.is_file() and huella(original)==esperado: shutil.copyfile(original,p)
            if not p.is_file() or p.stat().st_size != f['size'] or (esperado and huella(p)!=esperado):
                temporal = p.with_suffix(p.suffix+'.part')
                inicio = temporal.stat().st_size if temporal.exists() else 0
                if inicio > f['size']: raise ValueError('Temporal mayor que el archivo oficial')
                url=f"https://huggingface.co/{t['modelo']}/resolve/{t['revision']}/{nombre}"
                with cliente.stream('GET',url,headers={'Range':f'bytes={inicio}-'} if inicio else {}) as r:
                    r.raise_for_status()
                    continuar = inicio and r.status_code==206
                    if continuar and not r.headers.get('content-range','').startswith(f'bytes {inicio}-'):
                        raise ValueError('Respuesta Range incompatible')
                    with temporal.open('ab' if continuar else 'wb') as out:
                        for bloque in r.iter_bytes(1024*1024): out.write(bloque)
                if temporal.stat().st_size != f['size'] or (esperado and huella(temporal)!=esperado):
                    raise ValueError('Tamaño o SHA256 distinto del archivo oficial')
                temporal.replace(p)
            if not esperado:
                datos=p.read_bytes(); blob=hashlib.sha1(b'blob '+str(len(datos)).encode()+b'\0'+datos).hexdigest()
                if f.get('blobId') and blob!=f['blobId']: raise ValueError('Blob Git distinto de la revisión oficial')
            registros.append({'archivo':nombre,'bytes':p.stat().st_size,'sha256':huella(p),'sha256_oficial_lfs':esperado})
            print('verificado',nombre,p.stat().st_size,flush=True)
    config=json.loads((destino/'config.json').read_text()); pooling=json.loads((destino/'1_Pooling/config.json').read_text())
    if config['hidden_size']!=384 or not pooling['pooling_mode_mean_tokens']: raise ValueError('Arquitectura E5 inesperada')
    modelo={'modelo':t['modelo'],'revision':t['revision'],'licencia':'MIT','licencia_origen':f"https://huggingface.co/{t['modelo']}/tree/{t['revision']}",
            'verificado_utc':ahora(),'ruta_local':destino.relative_to(RAIZ).as_posix(),'dimension':384,'limite_tokens':512,
            'max_tokens_documento':448,'prefijo_consulta':'query: ','prefijo_pasaje':'passage: ',
            'pooling':'mean con attention_mask','normalizacion':'L2','dtype':'float32','dispositivo':'cpu',
            'protocolo':'e5-local-v1-sin-truncar','archivos':registros}
    guardar_json(RAIZ/'config/modelo_e5.json',modelo)
    print('Modelo oficial completo verificado; no se ha generado ningún embedding.')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--descargar',action='store_true');args=p.parse_args()
    if not args.descargar:p.error('La descarga requiere --descargar; no ocurre durante las consultas')
    preparar()
