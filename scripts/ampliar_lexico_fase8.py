"""Diccionario general completo en sentido inverso. No usa corpus ni preguntas."""
import hashlib
import json
import re
import tarfile
import io
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.recuperacion.lexico import normalizar

def main():
    config=RAIZ/'config/lexico_bilingue_ampliado.json'
    existing=json.loads(config.read_text(encoding='utf-8')) if config.exists() else None
    if existing and (RAIZ/existing['ruta']).exists():
        if hashlib.sha256((RAIZ/existing['ruta']).read_bytes()).hexdigest()!=existing['sha256_indice']:raise ValueError('Recurso ampliado alterado')
        print('Recurso ampliado conservado.');return
    if existing:url=existing['url']
    else:
        with urllib.request.urlopen('https://freedict.org/downloads/',timeout=40) as f:page=f.read(4_000_000).decode()
        urls=re.findall(r'href=[\"\x27]([^\"\x27]+eng-spa[^\"\x27]+src[^\"\x27]+)[\"\x27]',page)
        if not urls:raise ValueError('No se encuentra fuente oficial eng-spa')
        url=urllib.parse.urljoin('https://freedict.org/downloads/',urls[0])
    if not url.startswith('https://download.freedict.org/dictionaries/eng-spa/'):raise ValueError('Origen no previsto')
    with urllib.request.urlopen(url,timeout=60) as f:data=f.read(30_000_000)
    if existing and hashlib.sha256(data).hexdigest()!=existing['sha256_fuente']:raise ValueError('Fuente distinta de la versión fijada')
    with tarfile.open(fileobj=io.BytesIO(data),mode='r:*') as archive:
        member=next(m for m in archive.getmembers() if m.name.endswith('/eng-spa.tei') or m.name=='eng-spa.tei')
        raw=archive.extractfile(member).read(80_000_000)
    root=ET.fromstring(raw);ns={'t':'http://www.tei-c.org/ns/1.0'}
    license_text=' '.join(root.find('.//t:availability',ns).itertext())
    if not any(w in license_text.casefold() for w in ('creative commons','general public license')):raise ValueError('Licencia no determinada')
    base=json.loads((RAIZ/'data/processed/linguistica/spa-eng.json').read_text(encoding='utf-8'))
    count=0
    for entry in root.findall('.//t:entry',ns):
        heads=[normalizar(''.join(n.itertext())) for n in entry.findall('./t:form/t:orth',ns)]
        translations=[normalizar(''.join(n.itertext())) for n in entry.findall('.//t:cit/t:quote',ns)]
        for translation in translations:
            if not translation:continue
            base[translation]=list(dict.fromkeys(base.get(translation,[])+heads))
        count+=1
    folder=RAIZ/'data/processed/linguistica';(folder/'eng-spa.src.tar.xz').write_bytes(data);(folder/'eng-spa.tei').write_bytes(raw)
    guardar(folder/'bilingue_ampliado.json',base)
    guardar(config,{'version':2,'recurso':'FreeDict spa-eng completo + inversión completa de eng-spa',
        'url':url,'revision':url.split('/')[-2],'ruta':'data/processed/linguistica/bilingue_ampliado.json',
        'licencia':'Conservar las licencias y atribuciones originales de ambos recursos; derivados no publicados en Git',
        'aviso_original_eng_spa':license_text,'sha256_fuente':hashlib.sha256(data).hexdigest(),
        'sha256_indice':hashlib.sha256((folder/'bilingue_ampliado.json').read_bytes()).hexdigest(),
        'entradas_eng_spa':count,'lemas_es':len(base),'uso':'Expansión general de búsqueda, no hechos económicos ni traducción de respuestas.'})
    print('Entradas eng-spa:',count,'lemas inversos:',len(base),'bytes descargados:',len(data))

if __name__=='__main__':main()
