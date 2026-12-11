"""Tras corrección v3, copiar solo bloques completos verificables desde v2.

No modifica v2, no infiere y no acepta compatibilidad por ID solamente:
revisión del modelo y cadena exacta de entrada deben coincidir.
"""
import hashlib
import json
import numpy as np
from experimento_fase5b import OUT, leer_jsonl
from memoria_economica.evaluacion.referencias import RAIZ, guardar


def main():
    old = RAIZ/'outputs/fase5b/v2'
    reused = {}
    for code in 'ABCD':
        strategy = 'actual' if code in 'AC' else 'contextual'
        name = 'small' if code in 'AB' else 'base'
        meta = json.loads((old/(name+'_modelo.json')).read_text(encoding='utf-8'))
        config = json.loads((RAIZ/('config/modelo_e5.json' if name == 'small' else 'config/modelo_e5_base_experimental.json')).read_text(encoding='utf-8'))
        if meta['revision'] != config['revision'] or meta['dimension'] != config['dimension']:
            raise ValueError('Modelo incompatible para reutilizar')
        source = leer_jsonl(old/(strategy+'.jsonl'))
        target = leer_jsonl(OUT/(strategy+'.jsonl'))
        vectors = {}
        for offset in range(0, len(source), 8):
            block = source[offset:offset+8]
            p = old/('bloques_'+code)/f'{offset:07}.npz'
            with np.load(p, allow_pickle=False) as data:
                fingerprint = hashlib.sha256(json.dumps([meta['revision'], [r['entrada_e5'] for r in block]], ensure_ascii=False).encode()).hexdigest()
                if str(data['sha']) != fingerprint:
                    raise ValueError('Bloque anterior distinto de sus entradas')
                for row, v in zip(block, data['vectores']):
                    vectors[row['entrada_e5']] = v.copy()
        folder = OUT/('bloques_'+code)
        folder.mkdir(parents=True, exist_ok=True)
        copied = 0
        for offset in range(0, len(target), 8):
            block = target[offset:offset+8]
            if not all(r['entrada_e5'] in vectors for r in block):
                continue
            p = folder/f'{offset:07}.npz'
            if p.exists():
                continue
            fingerprint = hashlib.sha256(json.dumps([meta['revision'], [r['entrada_e5'] for r in block]], ensure_ascii=False).encode()).hexdigest()
            temporary = p.with_suffix('.tmp')
            with temporary.open('wb') as f:
                np.savez(f, vectores=np.asarray([vectors[r['entrada_e5']] for r in block]), sha=fingerprint)
            temporary.replace(p)
            copied += len(block)
        reused[code] = {'vectores_bloques_completos_reutilizados': copied, 'total': len(target)}
    guardar(OUT/'reutilizacion.json', reused)
    print(json.dumps(reused))


if __name__ == '__main__':
    main()
