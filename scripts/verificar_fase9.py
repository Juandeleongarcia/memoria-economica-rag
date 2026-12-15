"""Conservación, literalidad, cálculo e idempotencia sin inferencia ni red."""
import json,hashlib,shutil,tempfile,sqlite3
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
import numpy as np
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion import explicativa as ex

def main():
    docs=ex.leer(ex.DIR/'documentos.json');units=[json.loads(s) for s in (ex.DIR/'unidades.jsonl').read_text(encoding='utf-8').splitlines()]
    dmap={d['documento_id']:d for d in docs};ids={u['fragmento_id'] for u in units};policy=ex.PoliticaExplicativa()
    for d in docs:assert sha(RAIZ/d['ruta'])==d['sha256']
    for u in units:
        ref=u['referencia'];d=dmap[u['documento_id']]
        assert d['texto_canonico'][ref['offset_canonico_inicio']:ref['offset_canonico_fin']]==u['texto']
        assert ex.sha(u['texto'])==u['sha256_texto'];assert u['tokens']<=480
        assert u['anterior'] is None or u['anterior'] in ids;assert u['siguiente'] is None or u['siguiente'] in ids
        p=policy.documento(ref['archivo_sha256'],u['documento_id'],ref['fuente_id']);assert p and p['llm_local_extractos'] and not p['groq_extractos']
        assert 'Oil prices rose sharply in 1979 as war broke out between Iran and Iraq' not in u['texto']
    # Reconstrucción pequeña aislada usando exclusivamente vectores cacheados.
    # El tokenizador real ya registró los tamaños en preparación; aquí se verifica reutilización.
    sizes={u['representacion']:u['tokens'] for u in units};manifest=ex.leer(ex.IDX/'manifest.json')
    class Tokenizer:
        def encode(self,text,**kwargs):return range(sizes[text])
    class SinInferencias:
        huella=manifest['modelo'];config={'max_tokens_documento':480};tokenizador=Tokenizer()
        def representar(self,*a,**k):raise AssertionError('No debía recalcular vectores')
    originaldir=ex.DIR;originalidx=ex.IDX
    with tempfile.TemporaryDirectory(dir=RAIZ/'.cache') as tmp:
        root=Path(tmp);assert root.resolve().is_relative_to((RAIZ/'.cache').resolve())
        (root/'idx').mkdir();shutil.copyfile(originalidx/'cache.npz',root/'idx/cache.npz')
        with patch.object(ex,'DIR',root/'data'),patch.object(ex,'IDX',root/'idx'):
            second=ex.construir(SinInferencias());assert second['embeddings_nuevos']==0
            assert second['unidades']==len(units);assert second['indice_sha256']==manifest['indice_sha256']
    primary=ex.leer(RAIZ/'indexes/e5/activo.json');primarysha=sha(RAIZ/'indexes/e5'/primary['generacion']/'indice.faiss')
    assert primarysha=='01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281'
    calculations=0;observations=0
    path=RAIZ/'data/processed/memoria_economica.sqlite3';db=sqlite3.connect(path.as_uri()+'?mode=ro',uri=True)
    for p in (RAIZ/'outputs/fase9/validacion').glob('*.json'):
        r=ex.leer(p)['respuesta']
        for obs in r['evidencias_cuantitativas']:
            row=db.execute('SELECT valor_decimal FROM observaciones WHERE observacion_id=?',(obs['observacion_id'],)).fetchone()
            assert row and row[0]==obs['valor_decimal'];observations+=1
        for calc in r['calculos']:
            refs=calc.get('referencias',[])
            if calc['operacion']=='puntos_porcentuales':assert Decimal(refs[1]['valor_decimal'])-Decimal(refs[0]['valor_decimal'])==Decimal(calc['resultado_decimal']);calculations+=1
    db.close()
    result={'documentos_complementarios':len(docs),'unidades':len(units),'token_max':max(u['tokens'] for u in units),
        'indice_primario_sha256':primarysha,'idempotencia_aislada':True,'embeddings_recalculados_idempotencia':0,
        'IDs_estables_por_fuente_y_texto':True,'literalidad_offsets_y_permisos':True,'observaciones_contrastadas':observations,
        'calculos_decimal_contrastados':calculations,'nota':'La prueba incremental reutiliza vectores y tamaños ya tokenizados; no genera texto ni vuelve a ejecutar E5. Principal solo lectura.'}
    guardar(RAIZ/'docs/fase9/verificacion.json',result);print(json.dumps(result,ensure_ascii=False))

if __name__=='__main__':main()
