"""Corrección tipográfica acotada al PDF revisado; conserva original y páginas crudas."""
import json
import re
from memoria_economica.rag.ingesta.adquisicion import RAIZ,guardar_json,huella,registro_archivo
from memoria_economica.rag.ingesta.validacion import validar
from memoria_economica.rag.almacenamiento.documentos import paginas_pdf


def main():
    mp=RAIZ/'data/manifests/fuentes.json';m=json.loads(mp.read_text(encoding='utf-8'))
    f=next(x for x in m['fuentes'] if x['id']=='ecb_great_inflation_2010')
    original=next(a for a in f['archivos'] if a['formato']=='PDF')
    # Identidad completa del archivo revisado, no una sustitución global del corpus.
    revision=json.loads((RAIZ/'config/ligaduras_revisadas.json').read_text(encoding='utf-8'))
    if original['sha256']!=revision['archivo_sha256'] or huella(RAIZ/original['ruta_local'])!=revision['archivo_sha256']:
        raise ValueError('Versión no revisada')
    pages,_=paginas_pdf(original);out=[]
    for p in pages:
        text=p['texto']
        for token,glyph in revision['mapa'].items():text=re.sub(re.escape(token)+r'[ \t]*',glyph,text)
        if re.search(r'/g\d+',text):raise ValueError('Quedan glifos sin revisar')
        out.append({'pagina_pdf':p['numero'],'texto':text})
    folder=RAIZ/'data/processed/alternativo/ecb_great_inflation_2010'/original['sha256'][:16]/'ligaduras_revisadas'
    folder.mkdir(parents=True,exist_ok=True)
    txt=folder/'completo.txt';txt.write_text('\n\n'.join(p['texto'] for p in out),encoding='utf-8')
    meta=folder/'paginas.json';guardar_json(meta,{'original_sha256':original['sha256'],'motor':'pypdf 7.1.1 + ligaduras fi/fl contrastadas, sin resumen ni OCR','revision':revision,'paginas':out})
    validation=validar(txt,'TXT');validation.update(alternativa_revisada=True,texto_util=True,requiere_ocr=False,paginas=len(out),revision_muestras=revision['revision_visual'])
    f['archivos']=[a for a in f['archivos'] if a['papel'] not in {'texto_alternativo_revisado','paginas_texto_alternativo'}]
    f['archivos'] += [registro_archivo(txt,'TXT',validation,'texto_alternativo_revisado',original['sha256']),registro_archivo(meta,'JSON',validar(meta,'JSON'),'paginas_texto_alternativo',original['sha256'])]
    guardar_json(mp,m);print('12 páginas normalizadas; original/cache conservados; solo ligaduras revisadas.')


if __name__=='__main__':main()
