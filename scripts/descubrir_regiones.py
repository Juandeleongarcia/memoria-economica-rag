"""Selección curada en repositorios regionales; registra enlaces antes de descargarlos."""
import argparse
import html
import json
import re
import time
from urllib.parse import urljoin

from memoria_economica.rag.ingesta.adquisicion import RAIZ, ahora, cliente_publico, guardar_json, validar_catalogo

AFRICA = [
 ('african-economic-growth-1900-50-historical-national-accounts-for-british-colonial-africa',(1900,1950)),
 ('empires-of-grain-state-building-and-market-integration-in-french-west-africa-1915-1950',(1915,1950)),
 ('the-political-economy-of-maize-in-east-africa-1900-2020-how-cheap-food-turned-expensive',(1900,2020)),
 ('colonialism-on-the-cheap-the-french-empire-1830-1962',(1900,1962)),
 ('the-nexus-between-growth-inequality-and-poverty-lessons-from-long-term-trends-in-tanzania-1961-2017',(1961,2017)),
 ('the-fruits-of-the-boom-real-wages-and-housing-costs-in-dakar-senegal-1914-1960',(1914,1960)),
 ('income-inequality-under-colonial-rule-evidence-from-french-algeria-cameroon-tunisia-and-vietnam-and-comparisons-with-british-colonies-1920-1960',(1920,1960)),
 ('labour-capital-and-property-rights-in-a-land-abundant-peasant-economy-explaining-the-relative-success-of-native-purchase-farmers-in-southern-rhodesia-c-1930-1960',(1930,1960)),
 ('the-fiscal-state-in-africa-evidence-from-a-century-of-growth',(1900,2015)),
 ('welfare-experiences-of-portuguese-angolan-miners-a-longitudinal-comparative-study-1918-1974',(1918,1974)),
 ('mining-paternalism-and-the-spread-of-education-in-the-congo-since-1920',(1920,1980)),
 ('racial-disparities-in-human-capital-numeracy-in-south-africa-1850-1980',(1900,1980)),
]
CEPAL = [
 ('dc78086c-d5cb-4d05-bd60-5bd8504fbc93',(1900,1950)),
 ('790a5340-75b1-49a7-ad36-55dc76f5babc',(1949,1950)),
 ('014d8619-eb23-4a5f-afaa-85706a5ffa80',(1988,1990)),
 ('664d182d-c266-4b58-bef2-e695005069c3',(1995,1997)),
 ('a84e8d95-4359-4553-bd9d-b4bbf54e56b2',(1999,2001)),
 ('6c14ff6b-e038-491d-98d9-dca92299d746',(2023,2025)),
 ('68bfc732-eb15-4937-ac28-f934258e8b94',(1980,1991)),
 ('33201994-ed80-492e-b61e-ccf7a4a240f7',(1990,1998)),
 ('16dffd5d-61f8-422f-82b1-b7a5157c2cdc',(2000,2007)),
 ('9d411cff-7444-44e2-9beb-78eadac6c633',(2008,2015)),
 ('07c88de1-adf6-4de8-80a1-054eb4c44f1a',(2010,2019)),
 ('61652648-a144-413a-bab4-1eae639b3ecf',(2010,2020)),
 ('02b15e43-607b-489f-bdb0-d835623985d9',(1960,1980)),
 ('b3e149b0-3d81-4899-847a-1eccd5e23d6f',(1930,1983)),
 ('dba84ced-f86d-493b-aa7d-8ff5d62b49bb',(1960,1975)),
 ('e553f566-9451-4ece-9894-3a7b0cef717a',(1970,1990)),
 ('ddc21aa1-59dd-46ae-813d-962157664087',(1980,2017)),
 ('e2e594df-8b3e-4756-8cf7-2e5bb81df860',(1950,2008)),
]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--coleccion',choices=['africa','cepal','rbi','asia','fraser'],required=True)
    p.add_argument('--investigar',action='store_true');args=p.parse_args()
    if not args.investigar:p.error('Requiere --investigar')
    cata=json.loads((RAIZ/'config/fuentes.json').read_text(encoding='utf-8'));ids={f['id'] for f in cata['fuentes']};urls={f['url'] for f in cata['fuentes']}
    licencias={
      'aehn':('African Economic History Network, working papers; derechos del autor','https://aehnetwork.org/working-papers/','Lectura académica local; son documentos de trabajo y no siempre publicaciones revisadas por pares. Citar versión/autor, no redistribuir sin comprobar aviso.'),
      'cepal':('Naciones Unidas/CEPAL, aviso de cada publicación','https://www.cepal.org/es/derechos-y-permisos','Acceso público para estudio; algunas obras exigen autorización para reproducción. No redistribuir los originales.'),
      'adb':('Asian Development Bank, aviso por publicación','https://www.adb.org/terms-use','Frecuente CC BY 3.0 IGO, pero verificar cada edición y contenido de terceros; conservar cita y no publicar originales en esta fase.'),
      'boj':('Bank of Japan, política de copyright','https://www.boj.or.jp/en/about/services/koho/copyright.htm','Consultar aviso del documento; opiniones de autores no necesariamente del banco. Uso académico local, sin redistribución.'),
      'fraser':('FRASER y titular original del documento','https://fraser.stlouisfed.org/terms-of-use','Usar páginas y descargas públicas, sin API que exija clave. Citar edición, institución original y FRASER; revisar derechos por obra.')}
    for k,(n,u,t) in licencias.items():cata['licencias'][k]={'nombre':n,'url':u,'condiciones':t}
    log=[];nuevas=[]
    def add(id,inst,name,url,period,regions,topics,editor,**extra):
        url=html.unescape(url).replace('http://','https://',1)
        if id in ids or url in urls:return
        ids.add(id);urls.add(url)
        nuevas.append(dict(id=id,institucion_id=inst,institucion={'aehn':'African Economic History Network / autores de cada estudio','cepal':'Comisión Económica para América Latina y el Caribe, Naciones Unidas','rbi':'Reserve Bank of India','adb':'Asian Development Bank','boj':'Bank of Japan / autores','wb':'Banco Mundial / autores','fraser':'Federal Reserve Board / FRASER, St. Louis Fed'}[inst],
            nombre=name,url=url,formato='PDF',archivo=id+'.pdf',tipo='documental',
            cobertura_temporal_declarada=f'{period[0]}–{period[1]}',cobertura_geografica_declarada=', '.join(regions),indicadores=[],unidades='Ver cuadros y metodología del documento',
            metodologia='Selección académica/institucional; conservar autor, estado de publicación y contexto. No convertir tablas PDF en cifras exactas sin revisión.',licencia_id=inst,perfil='',eventos=[],
            lote='ampliacion_03_'+args.coleccion,url_editor=editor,fecha_descubrimiento_utc=ahora(),matriz={'periodo':period,'regiones':regions,'temas':topics},**extra))
    with cliente_publico() as client:
        def get(url):
            time.sleep(0.7)
            try:
                r=client.get(url);log.append({'url':url,'http':r.status_code,'fecha':ahora()});return r if r.status_code==200 else None
            except Exception as e:log.append({'url':url,'error':type(e).__name__});return None
        def links(text):return list(dict.fromkeys(html.unescape(x) for x in re.findall(r'''href\s*=\s*["']([^"']+)''',text,re.I)))
        if args.coleccion=='africa':
            for slug,period in AFRICA:
                editor='https://aehnetwork.org/working-papers/'+slug+'/'
                r=get(editor)
                if r is None:continue
                pdf=[x for x in links(r.text) if '.pdf' in x.lower() and '/wp-content/uploads/' in x]
                if not pdf:continue
                title=re.search(r'<h1[^>]*>(.*?)</h1>',r.text,re.S|re.I)
                name=html.unescape(re.sub('<[^>]+>',' ',title[1])).strip() if title else slug.replace('-',' ')
                add('aehn_'+re.search(r'([^/]+)\.pdf',pdf[0],re.I)[1].lower().replace('-','_'),'aehn',name,pdf[0],period,['África'],
                    ['actividad','desarrollo','desigualdad_pobreza','empleo_salarios','finanzas_publicas','comercio'],editor,estado_publicacion='working_paper')
        if args.coleccion=='cepal':
            seleccion=CEPAL[:]
            for handle,period in [('1003',(1948,1949)),('1014',(1955,1960))]:
                r=get(f'https://repositorio.cepal.org/server/api/pid/find?id=https://hdl.handle.net/11362/{handle}')
                if r is not None and r.json().get('uuid'):seleccion.append((r.json()['uuid'],period))
            for uuid,period in seleccion:
                editor='https://repositorio.cepal.org/entities/publication/'+uuid
                item=get('https://repositorio.cepal.org/server/api/core/items/'+uuid)
                if item is None:continue
                obj=item.json();name=obj.get('name') or obj['metadata']['dc.title'][0]['value']
                rb=get(f'https://repositorio.cepal.org/server/api/core/items/{uuid}/bundles?size=30')
                if rb is None:continue
                bundle=next((x for x in rb.json().get('_embedded',{}).get('bundles',[]) if x['name']=='ORIGINAL'),None)
                if not bundle:continue
                rf=get(f"https://repositorio.cepal.org/server/api/core/bundles/{bundle['uuid']}/bitstreams?size=100")
                if rf is None:continue
                files=[x for x in rf.json().get('_embedded',{}).get('bitstreams',[]) if x['name'].lower().endswith('.pdf')]
                # Un PDF principal, no traducciones ni notas nacionales del mismo informe.
                spanish=[x for x in files if re.search(r'(?:_es|v1_es|esp)\.pdf$',x['name'],re.I)]
                principales=[x for x in spanish if not re.search(r'EEE\d{4}_|argentina|brasil|mexico|chile',x['name'],re.I)]
                candidatos=principales or spanish or files
                if not candidatos:continue
                file=max(candidatos,key=lambda x:x.get('sizeBytes',0))
                add('cepal_'+uuid[:8],'cepal',name,f"https://repositorio.cepal.org/server/api/core/bitstreams/{file['uuid']}/content",period,['América Latina'],
                    ['actividad','desarrollo','comercio','finanzas_publicas','desigualdad_pobreza','empleo_salarios'],editor,nombre_editorial_archivo=file['name'])
        if args.coleccion=='rbi':
            editor='https://rbi.org.in/Scripts/RHvol-1.aspx';r=get(editor)
            if r is not None:
                pairs=re.findall(r'''<a[^>]+href\s*=\s*["']([^"']+\.pdf)["'][^>]*>(.*?)</a>''',r.text,re.I|re.S)
                for url,label in pairs:
                    name=html.unescape(re.sub('<[^>]+>',' ',label)).strip()
                    if not re.match(r'Chapter\s*-\s*\d+',name):continue
                    n=int(re.search(r'Chapter\s*-\s*(\d+)',name)[1])
                    if n in {9,24,25}:continue  # Organización/empleador/epílogo no añaden contexto prioritario.
                    add(f'rbi_historia_vol1_cap{n:02}','rbi','History of RBI, Volume I — '+name,url,(1900,1951),['India'],
                        ['politica_monetaria','sistema_financiero','finanzas_publicas','comercio','guerras_reconstruccion'],editor,
                        obra_id='rbi_historia_vol1',parte_de_obra=True)
        if args.coleccion=='asia':
            paginas=[('https://www.adb.org/publications/asian-development-outlook-1997-1998',(1995,1998)),
                     ('https://www.adb.org/publications/asian-development-outlook-2015-financing-asias-future-growth',(2010,2015)),
                     ('https://www.adb.org/publications/asian-development-outlook-2020-innovation-asia',(2018,2020)),
                     ('https://www.adb.org/publications/asian-development-outlook-april-2025',(2023,2025)),
                     ('https://www.adb.org/publications/asian-development-outlook-april-2026',(2024,2026))]
            for editor,period in paginas:
                r=get(editor)
                if r is None:continue
                pdfs=[x for x in links(r.text) if '.pdf' in x and '/sites/default/files/publication/' in x]
                if pdfs:
                    add('adb_ado_'+str(period[1]),'adb','Asian Development Outlook '+str(period[1]),urljoin(editor,pdfs[0]),period,['China','India','Mundo'],
                        ['actividad','desarrollo','comercio','precios','finanzas_publicas'],editor)
            for id,inst,name,url,period,regions in [
              ('boj_entreguerras','boj','The Japanese Economy during the Interwar Period','https://www.boj.or.jp/en/research/wps_rev/rev_2009/data/rev09e02.pdf',(1914,1939),['Japón']),
              ('boj_politica_entreguerras','boj','Monetary policy and monetary regimes in interwar Japan','https://www.imes.boj.or.jp/research/papers/english/02-E-07.pdf',(1914,1939),['Japón']),
              ('wb_china_pobreza','wb','Four Decades of Poverty Reduction in China','https://thedocs.worldbank.org/en/doc/bdadc16a4f5c1c88a839c0f905cde802-0070012022/original/Poverty-Synthesis-Report-final.pdf',(1978,2021),['China']),
              ('wb_china_reformas','wb','Lessons from China’s economic reform','https://documents1.worldbank.org/curated/en/169101468914762305/pdf/Lessons-from-Chinas-economic-reform.pdf',(1978,1992),['China'])]:
                add(id,inst,name,url,period,regions,['actividad','desarrollo','politica_monetaria','sistema_financiero','desigualdad_pobreza'],url)
        if args.coleccion=='fraser':
            for y in [1914,1918,1920,1929,1931,1933,1937,1945,1951,1965]:
                dec=(y//10)*10;url=f'https://fraser.stlouisfed.org/docs/publications/arfr/{dec}s/arfr_{y}.pdf'
                add(f'fraser_fed_{y}','fraser',f'Annual Report of the Federal Reserve Board {y}',url,(y-1,y),['EEUU'],
                    ['actividad','politica_monetaria','sistema_financiero','finanzas_publicas','comercio'],
                    'https://fraser.stlouisfed.org/title/annual-report-board-governors-federal-reserve-system-117')
    cata['fuentes'].extend(nuevas);validar_catalogo(cata);guardar_json(RAIZ/'config/fuentes.json',cata)
    guardar_json(RAIZ/f'docs/descubrimiento_{args.coleccion}.json',{'fecha_utc':ahora(),'peticiones':log,'seleccionados':[f['id'] for f in nuevas]})
    print(args.coleccion,':',len(nuevas),'recursos seleccionados; aún no descargados.')


if __name__=='__main__':main()
