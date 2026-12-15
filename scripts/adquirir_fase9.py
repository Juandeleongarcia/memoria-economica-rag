"""Adquisición previa y acotada; nunca se importa durante una consulta."""
import json,re,ssl,hashlib
from pathlib import Path
from urllib.parse import urljoin
import httpx,truststore
from memoria_economica.evaluacion.referencias import RAIZ,guardar

RAW=RAIZ/'data/raw/fase9'

def main():
    RAW.mkdir(parents=True,exist_ok=True)
    client=httpx.Client(verify=truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT),timeout=45,follow_redirects=True)
    records=[]
    def get(url,name):
        p=RAW/name
        if not p.exists():
            r=client.get(url);r.raise_for_status();p.write_bytes(r.content)
        data=p.read_bytes()
        if b'<Error>' in data or b'403 ERROR' in data:raise ValueError('Respuesta no documental')
        return data
    selections={
      'text_principles-of-macroeconomics-v2.0':[
        'The Great Depression and Keynesian Economics','Keynesian Economics in the 1960s and 1970s',
        'Macroeconomics for the 21st Century','Exchange Rate Systems','Economies in Transition: China and Russia',
        'Keys to Economic Development','The Nature and Challenge of Economic Development','The Use of Fiscal Policy to Stabilize the Economy'],
      'text_world-regional-geography-people-places-and-globalization':[
        'Globalization and Development','Historical Development Patterns','The European Union and Supranationalism',
        'Emerging China','Japan and Korea (North and South)','Human Geography of Subsaharan Africa',
        'Brazil','The Southern Cone','Arabs, Islam, and Oil','India']}
    for book,titles in selections.items():
        base='https://saylordotorg.github.io/'+book+'/'
        toc=get(base,book+'_indice.html').decode('utf-8')
        licenseurl=base+'s00-license.html';legal=get(licenseurl,book+'_licencia.html').decode('utf-8')
        assert 'creativecommons.org/licenses/by-nc-sa/3.0' in legal
        links={re.sub('<[^>]+>','',t).strip():urljoin(base,h) for h,t in re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',toc,re.S)}
        for title in titles:
            url=links[title];name=book+'_'+url.rsplit('/',1)[1];data=get(url,name)
            records.append({'url':url,'ruta':str((RAW/name).relative_to(RAIZ)).replace('\\','/'),
                'sha256':hashlib.sha256(data).hexdigest(),'titulo':title,'coleccion':book,'licencia':'CC BY-NC-SA 3.0',
                'licencia_url':licenseurl,'autor':'Royal Berglee' if 'world-regional' in book else None,
                'institucion':'Saylor Academy','fecha_publicacion':'2012','idioma':'en','tipo':'manual',
                'condicion':'Uso académico no comercial. Citar Saylor Academy, título, URL y licencia CC BY-NC-SA 3.0. Síntesis/traducción propia, sin aval; adaptaciones bajo igual licencia. Excluir terceros. Autor original de Macroeconomics omitido por petición del licenciante.'})
    base='https://descargas.intef.es/recursos_educativos/It_didac/Geo_Hist_ESO/4/11/02_Consolidacion_regimen_desarrollismo/'
    data=get(base+'las_medidas_econmicas_del_burro_al_600.html','intef_las_medidas_econmicas_del_burro_al_600.html')
    credits=get(base+'crditos.html','intef_crditos.html').decode('utf-8')
    assert 'Guillermo Balmori Abella' in credits and 'creativecommons.org/licenses/by-sa/4.0' in credits
    records.append({'url':base+'las_medidas_econmicas_del_burro_al_600.html','ruta':'data/raw/fase9/intef_las_medidas_econmicas_del_burro_al_600.html',
        'sha256':hashlib.sha256(data).hexdigest(),'titulo':'Las medidas económicas: del burro al 600',
        'coleccion':'La consolidación del régimen y el desarrollismo','autor':'Guillermo Balmori Abella',
        'institucion':'INTEF','fecha_publicacion':'2021','idioma':'es','tipo':'recurso educativo',
        'licencia':'CC BY-SA 4.0','licencia_url':base+'crditos.html',
        'condicion':'Citar Guillermo Balmori Abella, INTEF, 2021, título y enlace. Adaptación/traducción propia bajo CC BY-SA 4.0 sin aval institucional. Solo texto educativo original, sin imágenes, vídeos, ejercicios ni sus respuestas.'})
    # Selección editorial económica por artículos completos, independiente de preguntas/golds.
    chosen={'1914-1920':['wwi','paris-peace'], '1921-1936':['dawes','great-depression','protectionism','export-import-bank'],
       '1937-1945':['mexican-oil','bretton-woods'], '1945-1952':['japan-reconstruction','marshall-plan','asia-and-africa'],
       '1953-1960':['bandung-conf'], '1961-1968':['congo-decolonization'],
       '1969-1976':['nixon-shock','oil-embargo','allende','rapprochement-china'],
       '1977-1980':['north-south-dialogue'], '1989-1992':['apec','collapse-soviet-union']}
    revision=json.loads((RAIZ/'outputs/fase9/arbol_state.json').read_text())['sha']
    legalurl=f'https://raw.githubusercontent.com/HistoryAtState/milestones/{revision}/LICENSE.md'
    legal=get(legalurl,'state_LICENSE.md').decode('utf-8');assert 'CC0' in legal
    for chapter,articles in chosen.items():
        url=f'https://raw.githubusercontent.com/HistoryAtState/milestones/{revision}/chapters/{chapter}.xml'
        data=get(url,chapter+'.xml')
        for article in articles:records.append({'url':'https://history.state.gov/milestones/'+chapter+'/'+article,
            'url_descarga':url,'ruta':'data/raw/fase9/'+chapter+'.xml','sha256':hashlib.sha256(data).hexdigest(),
            'articulo_id':article,'coleccion':'Milestones '+chapter,'revision':revision,
            'institucion':'Office of the Historian, U.S. Department of State','autor':None,
            'fecha_publicacion':None,'idioma':'en','tipo':'artículo histórico institucional',
            'licencia':'CC0 1.0','licencia_url':legalurl,
            'condicion':'Colección textual oficial CC0, sin imágenes, citas ni objetos de terceros. Atribuir título, institución y URL. Síntesis/traducción propia sin aval institucional. Colección retirada/no actualizada y perspectiva diplomática estadounidense, no historia mundial exhaustiva.'})
    guardar(RAIZ/'config/fuentes_fase9.json',{'fecha_consulta':'2026-12-15','fuentes':records,
        'excluidas':[{'fuente':'OpenStax actual','motivo':'Prohibición expresa de incorporación a ofertas generativas sin permiso escrito','url':'https://openstax.org/books/world-history-volume-2/pages/index'},
                     {'fuente':'UMN descarga directa','motivo':'403 y manual geográfico retirado; se usa versión Saylor con licencia propia verificable'}]})
    print('Representaciones/documentos seleccionados:',len(records),'Manual:',18,'INTEF:',1,'Milestones:',20)
    client.close()

if __name__=='__main__':main()
