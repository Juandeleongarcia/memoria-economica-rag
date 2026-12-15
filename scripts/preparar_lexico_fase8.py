"""Adquisición previa de vocabulario general FreeDict; nunca se llama al consultar."""
import json
import hashlib
import urllib.request
import xml.etree.ElementTree as ET
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.recuperacion.lexico import normalizar

def main():
    out=RAIZ/'data/processed/linguistica';out.mkdir(parents=True,exist_ok=True)
    config_path=RAIZ/'config/lexico_bilingue.json'
    existing=json.loads(config_path.read_text(encoding='utf-8')) if config_path.exists() else None
    if (out/'spa-eng.json').exists():
        if existing and hashlib.sha256((out/'spa-eng.json').read_bytes()).hexdigest()!=existing['sha256_indice']:raise ValueError('Índice lingüístico alterado')
        print('Recurso ya preparado; no se descarga de nuevo.');return
    if existing:revision=existing['revision'];url=existing['url']
    else:
        api='https://api.github.com/repos/freedict/fd-dictionaries/commits?path=spa-eng/spa-eng.tei&per_page=1'
        req=urllib.request.Request(api,headers={'User-Agent':'MemoriaEconomica-Acquisition/1'})
        with urllib.request.urlopen(req,timeout=30) as f:revision=json.load(f)[0]['sha']
        url=f'https://raw.githubusercontent.com/freedict/fd-dictionaries/{revision}/spa-eng/spa-eng.tei'
    with urllib.request.urlopen(url,timeout=45) as f:data=f.read(8_000_000)
    if existing and hashlib.sha256(data).hexdigest()!=existing['sha256_fuente']:raise ValueError('Fuente distinta de la versión fijada')
    root=ET.fromstring(data);ns={'t':'http://www.tei-c.org/ns/1.0'};entries={}
    for entry in root.findall('.//t:entry',ns):
        heads=[normalizar(''.join(n.itertext())) for n in entry.findall('./t:form/t:orth',ns)]
        values=[' '.join(''.join(n.itertext()).split()) for n in entry.findall('.//t:cit/t:quote',ns)]
        for head in heads:
            if head and values:entries[head]=list(dict.fromkeys(entries.get(head,[])+values))
    license_text=' '.join(root.find('.//t:availability',ns).itertext())
    if 'General Public License' not in license_text:raise ValueError('Licencia no verificada')
    (out/'spa-eng.tei').write_bytes(data)
    guardar(out/'spa-eng.json',entries)
    guardar(config_path,{'version':1,'recurso':'FreeDict Spanish-English completo','revision':revision,
        'url':url,'licencia':'GPL-2.0-or-later; conservar fuente y avisos si se redistribuye el recurso derivado',
        'aviso_original':license_text,'ruta':'data/processed/linguistica/spa-eng.json',
        'sha256_fuente':hashlib.sha256(data).hexdigest(),'sha256_indice':hashlib.sha256((out/'spa-eng.json').read_bytes()).hexdigest(),
        'lemas':len(entries),'uso':'Solo expansión léxica de búsqueda, no fuente de hechos económicos. No se redistribuyen datos derivados en Git.'})
    print('Lemas:',len(entries),'bytes:',len(data),'revisión:',revision)

if __name__=='__main__':main()
