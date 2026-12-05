"""Descubre colecciones institucionales seleccionadas; no rastrea la web abierta.

Solo añade enlaces del editor al catálogo; adquirir_fuentes realiza la descarga.
Los años se seleccionan por cambios de régimen/crisis y cobertura entre hitos.
"""
from __future__ import annotations

import argparse
import html
import json
import re
import time
from urllib.parse import urljoin

from memoria_economica.rag.ingesta.adquisicion import RAIZ, ahora, cliente_publico, guardar_json, validar_catalogo

ANIOS_BIS={1931,1932,1933,1934,1936,1939,1942,1945,1947,1950,1953,1956,1959,
           1965,1971,1974,1975,1979,1982,1985,1989,1992,1995,1997,1998,2001,2008,2009,2012,2020,2022,2026}
ANIOS_BDE={1998,1999,2000,2002,2005,2007,2008,2009,2010,2011,2012,2013,2014,2015,2017,2019,2021,2022,2023,2025}
ANIOS_ECB={1999,2000,2002,2005,2008,2009,2010,2011,2012,2013,2014,2015,2017,2019,2020,2021,2022,2023,2024}


def enlaces(texto):
    return list(dict.fromkeys(html.unescape(x) for x in re.findall(r'''href\s*=\s*["']([^"']+)''',texto,re.I)))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--coleccion',choices=['fed','bde','ecb','bis'],required=True)
    p.add_argument('--investigar',action='store_true',help='Autoriza leer índices públicos y ampliar catálogo')
    args=p.parse_args()
    if not args.investigar:
        p.error('La investigación requiere --investigar')
    catalogo=json.loads((RAIZ/'config/fuentes.json').read_text(encoding='utf-8'))
    urls={f['url'] for f in catalogo['fuentes']};ids={f['id'] for f in catalogo['fuentes']}
    registro=[];nuevas=[]
    def fuente(id,inst,titulo,url,formato,periodo,regiones,temas,editor,**extra):
        if id in ids or url in urls:return
        ids.add(id);urls.add(url)
        nuevas.append(dict(id=id,institucion_id=inst,institucion={'fed':'Federal Reserve History','bde':'Banco de España','ecb':'Banco Central Europeo','bis':'Banco de Pagos Internacionales'}[inst],
            nombre=titulo,url=url,formato=formato,archivo=id+'.'+formato.lower(),tipo='documental',
            cobertura_temporal_declarada=f'{periodo[0]}–{periodo[1]}',cobertura_geografica_declarada=', '.join(regiones),
            indicadores=[],unidades='No aplica; cifras del documento requieren contexto original',
            metodologia='Selección editorial de episodios y años; conservar páginas, autor y alcance, sin tratar opiniones como consenso',
            licencia_id=inst,perfil='',eventos=[],lote='ampliacion_02_'+args.coleccion,
            url_editor=editor,fecha_descubrimiento_utc=ahora(),
            matriz={'periodo':periodo,'regiones':regiones,'temas':temas},**extra))
    with cliente_publico() as c:
        def pagina(url):
            time.sleep(0.6)
            try:
                r=c.get(url);registro.append({'url':url,'http':r.status_code,'fecha':ahora()})
                return r.text if r.status_code==200 else ''
            except Exception as e:
                registro.append({'url':url,'error':type(e).__name__,'fecha':ahora()});return ''
        if args.coleccion=='fed':
            for periodo,slug in [((1900,1928),'feds-formative-years'),((1929,1941),'great-depression'),
              ((1941,1951),'wwii-and-after'),((1951,1965),'after-the-accord'),((1965,1982),'great-inflation'),
              ((1982,2007),'great-moderation'),((2007,2026),'great-recession-and-after')]:
                editor='https://www.federalreservehistory.org/time-period/'+slug
                for link in enlaces(pagina(editor)):
                    if not link.startswith('/essays/'):continue
                    nombre=link.rsplit('/',1)[1];titulo=nombre.replace('-',' ').capitalize()
                    regiones=['EEUU'];temas=['actividad','politica_monetaria','sistema_financiero']
                    if any(x in nombre for x in ['inflation','oil','volcker']):temas+=['precios','energia']
                    if any(x in nombre for x in ['war','wwi','accord']):temas+=['guerras_reconstruccion','finanzas_publicas']
                    if any(x in nombre for x in ['asian','latin','bretton','international']):regiones+=['Mundo'];temas+=['comercio']
                    fuente('fed_'+nombre.replace('-','_'),'fed',titulo,'https://www.federalreservehistory.org'+link,'HTML',periodo,regiones,list(dict.fromkeys(temas)),editor,extraer_txt='main')
        if args.coleccion=='ecb':
            editor='https://www.ecb.europa.eu/press/annual-reports-financial-statements/annual/html/all-releases.en.html'
            links=enlaces(pagina(editor));candidatos={}
            for link in links:
                if '/pub/pdf/annrep/' not in link or not link.endswith('.en.pdf'):continue
                m=re.search(r'(?:ar|ar_)(\d{4})',link)
                if m and int(m[1]) in ANIOS_ECB:candidatos[int(m[1])]=urljoin(editor,link)
            # Los informes anteriores utilizan arYYYYen.pdf, también anunciados en el índice.
            for link in links:
                m=re.search(r'/pub/pdf/annrep/ar(\d{4})en\.pdf$',link)
                if m and int(m[1]) in ANIOS_ECB:candidatos[int(m[1])]=urljoin(editor,link)
            for y,url in sorted(candidatos.items()):
                fuente(f'ecb_anual_{y}','ecb',f'ECB Annual Report {y}',url,'PDF',(y-1,y),['Europa','España'],
                       ['actividad','precios','politica_monetaria','sistema_financiero','finanzas_publicas','comercio'],editor)
        if args.coleccion=='bde':
            for y in sorted(ANIOS_BDE):
                editor=f'https://www.bde.es/wbe/es/publicaciones/informes-memorias-anuales/informe-anual/informe-anual-{y}.html'
                links=enlaces(pagina(editor))
                pdfs=[urljoin(editor,l) for l in links if re.search(rf'(?:inf{y}|InfAnual_{y})\.pdf$',l,re.I)]
                if pdfs:fuente(f'bde_anual_{y}','bde',f'Informe Anual del Banco de España {y}',pdfs[0],'PDF',(y-1,y),['España','Europa'],
                       ['actividad','precios','empleo_salarios','finanzas_publicas','politica_monetaria','sistema_financiero','comercio'],editor)
        if args.coleccion=='bis':
            editores=['https://www.bis.org/about/annual-report','https://www.bis.org/publications/aer']
            candidatos={}
            for editor in editores:
                for link in enlaces(pagina(editor)):
                    m=re.search(r'/publications/(?:annual-report|aer)-(\d{4})$',link)
                    if m and int(m[1]) in ANIOS_BIS:
                        y=int(m[1])
                        if y<1997 or '/aer-' in link:candidatos[y]=urljoin(editor,link)
            for y,editor in sorted(candidatos.items()):
                links=enlaces(pagina(editor));base=editor.rsplit('/',1)[1]
                pdfs=[urljoin(editor,l) for l in links if l.endswith('/'+base+'.pdf')]
                if pdfs:fuente(f'bis_anual_{y}','bis',f'BIS informe económico anual {y}',pdfs[0],'PDF',(y-1,y),['Mundo','Europa','EEUU'],
                       ['actividad','precios','politica_monetaria','sistema_financiero','finanzas_publicas','comercio'],editor)
    catalogo['fuentes'].extend(nuevas);validar_catalogo(catalogo);guardar_json(RAIZ/'config/fuentes.json',catalogo)
    guardar_json(RAIZ/f'docs/descubrimiento_{args.coleccion}.json',{'fecha_utc':ahora(),'seleccion':'Colección institucional curada, no búsqueda sistemática exhaustiva','peticiones':registro,'recursos_incorporados':[f['id'] for f in nuevas]})
    print('Colección',args.coleccion,':',len(nuevas),'enlaces incorporados. Todavía no son descargas.')


if __name__=='__main__':main()
