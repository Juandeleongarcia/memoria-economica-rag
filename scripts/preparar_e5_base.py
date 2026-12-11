"""Descarga oficial explícita y reanudable; no altera el modelo ni índice activos."""
import argparse
import hashlib
import json
from preparar_modelo_e5 import ARCHIVOS
from memoria_economica.rag.ingesta.adquisicion import RAIZ, cliente_publico, huella
from memoria_economica.evaluacion.referencias import guardar


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--descargar', action='store_true')
    if not p.parse_args().descargar:
        p.error('La adquisición requiere --descargar; nunca se ejecuta al consultar.')
    model = 'intfloat/multilingual-e5-base'
    config = RAIZ/'config/modelo_e5_base_experimental.json'
    old = json.loads(config.read_text(encoding='utf-8')) if config.exists() else None
    with cliente_publico() as client:
        url = f'https://huggingface.co/api/models/{model}'
        if old:
            url += '/revision/'+old['revision']
        response = client.get(url, params={'blobs': 'true'})
        response.raise_for_status()
        info = response.json()
        if info.get('cardData', {}).get('license') != 'mit':
            raise ValueError('Licencia oficial inesperada')
        revision = info['sha']
        folder = RAIZ/'models/multilingual-e5-base'/revision
        folder.mkdir(parents=True, exist_ok=True)
        siblings = {f['rfilename']: f for f in info['siblings']}
        records = []
        # La revisión queda fijada ANTES de iniciar una descarga larga.
        guardar(config, {'modelo': model, 'revision': revision, 'dimension': 768,
                         'ruta_local': folder.relative_to(RAIZ).as_posix(),
                         'licencia': 'MIT', 'completo': False, 'archivos': []})
        for name in (*ARCHIVOS, 'README.md'):
            meta = siblings[name]
            target = folder/name
            target.parent.mkdir(parents=True, exist_ok=True)
            expected = meta.get('lfs', {}).get('sha256')
            if not target.is_file() or target.stat().st_size != meta['size'] or (expected and huella(target) != expected):
                partial = target.with_suffix(target.suffix+'.part')
                size = partial.stat().st_size if partial.exists() else 0
                if size > meta['size']:
                    raise ValueError('Temporal demasiado grande')
                with client.stream('GET', f'https://huggingface.co/{model}/resolve/{revision}/{name}',
                                   headers={'Range': f'bytes={size}-'} if size else {}) as r:
                    r.raise_for_status()
                    append = size and r.status_code == 206
                    if append and not r.headers.get('content-range', '').startswith(f'bytes {size}-'):
                        raise ValueError('Range inválido')
                    with partial.open('ab' if append else 'wb') as out:
                        for block in r.iter_bytes(1024*1024):
                            out.write(block)
                if partial.stat().st_size != meta['size'] or (expected and huella(partial) != expected):
                    raise ValueError('Archivo distinto del oficial')
                partial.replace(target)
            if not expected:
                data = target.read_bytes()
                blob = hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
                if blob != meta['blobId']:
                    raise ValueError('Blob Git inesperado')
            records.append({'archivo': name, 'bytes': target.stat().st_size, 'sha256': huella(target)})
            print('verificado', name, target.stat().st_size, flush=True)
        architecture = json.loads((folder/'config.json').read_text(encoding='utf-8'))
        if architecture['hidden_size'] != 768:
            raise ValueError('Dimensión inesperada')
        guardar(config, {'modelo': model, 'revision': revision, 'dimension': 768,
                         'ruta_local': folder.relative_to(RAIZ).as_posix(), 'licencia': 'MIT',
                         'licencia_origen': f'https://huggingface.co/{model}/tree/{revision}',
                         'completo': True, 'archivos': records,
                         'limite_tokens': 512, 'max_tokens_documento': 448,
                         'prefijo_consulta': 'query: ', 'prefijo_pasaje': 'passage: ',
                         'normalizacion': 'L2', 'dtype': 'float32'})


if __name__ == '__main__':
    main()
