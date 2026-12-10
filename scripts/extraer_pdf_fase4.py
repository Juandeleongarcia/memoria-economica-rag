"""Herramienta aislada AGPL: comparar PDF y revisar solo la extracción EC 2009.

Preparación opcional: pip install --target .cache/herramientas_pdf --no-deps PyMuPDF==1.26.7
No forma parte del backend, no ejecuta layout ML ni descarga modelos.
"""
import json,re,sys,time
from pathlib import Path
from memoria_economica.rag.ingesta.adquisicion import RAIZ,guardar_json,huella,registro_archivo
from memoria_economica.rag.ingesta.validacion import validar

def main():
    sys.path.insert(0,str(RAIZ/'.cache/herramientas_pdf'))
    import pymupdf
    if pymupdf.__version__!='1.26.7':raise ValueError('Usar la versión experimental fijada 1.26.7 sin layout ML')
    from pypdf import PdfReader
    path=RAIZ/'data/manifests/fuentes.json';manifest=json.loads(path.read_text(encoding='utf-8'));rows=[]
    for sid,nums in [('ec_crisis_europe_2009',[9,26,63]),('ice_moncloa_cee_2005',[2,10,20]),('adb_china_sustainable_2019',[5,12,22])]:
        f=next(x for x in manifest['fuentes'] if x['id']==sid);a=next(x for x in f['archivos'] if x['papel']=='original_descargado')
        if huella(RAIZ/a['ruta_local'])!=a['sha256']:raise ValueError('Original alterado')
        pdf=pymupdf.open(RAIZ/a['ruta_local']);reader=PdfReader(RAIZ/a['ruta_local'])
        for n in nums:
            texts={};metrics={}
            for name,extract in [('pypdf',lambda:reader.pages[n-1].extract_text() or ''),('pymupdf_orden_interno',lambda:pdf[n-1].get_text('text',sort=False)),('pymupdf_orden_coordenadas',lambda:pdf[n-1].get_text('text',sort=True))]:
                t=time.perf_counter();s=extract();texts[name]=s;metrics[name]={'segundos':time.perf_counter()-t,'caracteres':len(s),'guiones_salto':len(re.findall(r'-\s*\n',s))}
                out=RAIZ/'outputs/fase4/extractores';out.mkdir(parents=True,exist_ok=True);(out/f'{sid}_{n}_{name}.txt').write_text(s,encoding='utf-8')
            words=lambda t:set(re.findall(r'\w+',t.casefold()))
            p,q=words(texts['pypdf']),words(texts['pymupdf_orden_interno'])
            rows.append({'fuente_id':sid,'pagina_pdf':n,'sha256_original':a['sha256'],'metricas':metrics,'jaccard_palabras':len(p&q)/len(p|q)})
        if sid=='ec_crisis_europe_2009':
            if a['sha256']!='6ded4b294147c68561f4d5fe52f6c34e6a21c917005852718433d070dd55ee69':raise ValueError('Edición sin revisar')
            pages=[{'pagina_pdf':i+1,'texto':p.get_text('text',sort=False)} for i,p in enumerate(pdf)]
            folder=RAIZ/'data/processed/alternativo'/sid/a['sha256'][:16]/'pymupdf_1_26_7';folder.mkdir(parents=True,exist_ok=True)
            txt=folder/'completo.txt';txt.write_text('\n\n'.join(p['texto'] for p in pages),encoding='utf-8')
            meta=folder/'paginas.json';guardar_json(meta,{'original_sha256':a['sha256'],'motor':'PyMuPDF 1.26.7, text sort=False, sin OCR ni layout ML','paginas':pages})
            v=validar(txt,'TXT');v.update(alternativa_revisada=True,texto_util=True,requiere_ocr=False,paginas=len(pages),motor='PyMuPDF 1.26.7',versiones_motor={'pymupdf':'1.26.7'},revision_muestras=[9,26,63])
            f['archivos']=[x for x in f['archivos'] if x['papel'] not in ('texto_alternativo_revisado','paginas_texto_alternativo')]
            f['archivos'] += [registro_archivo(txt,'TXT',v,'texto_alternativo_revisado',a['sha256']),registro_archivo(meta,'JSON',validar(meta,'JSON'),'paginas_texto_alternativo',a['sha256'])]
        pdf.close()
    guardar_json(path,manifest)
    guardar_json(RAIZ/'docs/fase4/extractores.json',{'versiones':{'pypdf':'7.1.1','pymupdf':pymupdf.__version__},'muestra':rows,'decision':'Mantener pypdf. Excepción individual EC 2009: espacios internos de palabras en pypdf; PyMuPDF sort=False conserva columnas de la muestra mejor que sort=True. Original, caché anterior y páginas conservados. No extraer cifras automáticamente de tablas.','licencia':'PyMuPDF AGPL, herramienta de ingesta experimental aislada no distribuida ni integrada en el backend. Requiere respetar AGPL al redistribuirla.','limite':'Nueve páginas, inspección textual asistida, sin adjudicación visual independiente. No prueba mejora global ni reconstruye el corpus previo.'})
    print('Comparadas nueve páginas; extracción revisada únicamente EC 2009. Manifest actualizado.')

if __name__=='__main__':main()
