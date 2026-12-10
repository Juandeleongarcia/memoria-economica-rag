"""Lote explicativo curado; adquisición separada del asistente, sin respuestas prefabricadas."""
import json
from memoria_economica.rag.ingesta.adquisicion import RAIZ, guardar_json

LOTE = 'historia_explicativa_20261210'
OWID = [
 ('trade-and-globalization','Trade and Globalization',['comercio','globalizacion']),
 ('what-is-economic-growth','What is economic growth? And why is it so important?',['crecimiento','metodologia']),
 ('the-history-of-global-economic-inequality','The history of global economic inequality',['desigualdad','desarrollo']),
 ('economic-inequality','Economic Inequality',['desigualdad','metodologia']),
 ('poverty','Poverty',['pobreza','desarrollo']),
 ('working-more-than-ever','Are we working more than ever?',['empleo','industrializacion']),
 ('measure-working-hours','How are working hours measured and what can we learn from the data?',['empleo','metodologia']),
 ('breaking-the-malthusian-trap','Breaking out of the Malthusian trap',['industrializacion','crecimiento']),
]

def main():
    p=RAIZ/'config/fuentes.json';c=json.loads(p.read_text(encoding='utf-8'));known={s['url'] for s in c['fuentes']}
    c['licencias']['owid_texto']={'nombre':'CC BY 4.0, únicamente escritura propia OWID','url':'https://ourworldindata.org/faqs','condiciones':'Atribuir autores, título y URL; citas literales y traducción local identificada sin aval. No republicar artículos editados. Excluir terceros, gráficos y código Grapher. No implica licencia de datos de terceros.'}
    c['licencias']['ec_2009']={'nombre':'Reproducción autorizada con reconocimiento de fuente','url':'https://ec.europa.eu/economy_finance/publications/pages/publication15887_en.pdf','condiciones':'Aviso expreso página PDF 2. Atribuir Comisión Europea, 2009, DOI 10.2765/84540. Excluir citas e imágenes de terceros; proyecciones de 2009 no son datos observados.'}
    c['licencias']['ice_ncsa']={'nombre':'CC BY-NC-SA 4.0','url':'https://www.revistasice.com/index.php/ICE/article/view/842','condiciones':'Uso no comercial, atribución Fuentes Quintana, ICE 826 (2005), compartir adaptaciones bajo CC BY-NC-SA 4.0, sin aval; excluir terceros.'}
    c['licencias']['adb_igo']={'nombre':'CC BY 3.0 IGO','url':'https://www.adb.org/publications/sustainable-economic-growth-peoples-republic-china','condiciones':'Atribuir Hepburn y Stern (2019), ADB, DOI 10.22617/WPS190459-2. Marcar traducciones/adaptaciones como propias, sin aval ADB; excluir terceros.'}
    sources=[]
    def add(sid,inst,title,url,fmt,lic,topics,regions,period,**extra):
        if url in known:return
        sources.append({'id':sid,'institucion_id':inst,'institucion':{'owid':'Our World in Data / Global Change Data Lab','ec':'Comisión Europea, DG ECFIN','ice':'Información Comercial Española','adb':'Asian Development Bank','state':'Office of the Historian, U.S. Department of State'}[inst],
            'nombre':title,'url':url,'formato':fmt,'archivo':sid+'.'+fmt.lower(),'tipo':'documental','licencia_id':lic,'perfil':'',
            'indicadores':[],'unidades':'Narrativa documental; no cifras habilitadas para cálculos','metodologia':'Texto explicativo original, perspectiva atribuida. Terceros identificables excluidos. Cobertura editorial orientativa no exhaustiva, no fecha de publicación.',
            'cobertura_temporal_declarada':f'{period[0]}–{period[1]}','cobertura_geografica_declarada':'; '.join(regions),'eventos':topics,'lote':LOTE,
            'matriz':{'periodo':period,'regiones':regions,'temas':topics},'aporte_nuevo':'Mecanismos, contexto y limitaciones metodológicas de historia económica; selección independiente de las preguntas de evaluación.',**extra});known.add(url)
    for slug,title,topics in OWID:
        add('owid_texto_'+slug.replace('-','_'),'owid',title,'https://ourworldindata.org/'+slug,'HTML','owid_texto',topics,['Internacional'],[0,0],extraer_txt='article',idioma='en')
    ice=RAIZ/'config/fuentes_ice_fase4.json'
    if ice.exists():
        for r in json.loads(ice.read_text(encoding='utf-8'))['articulos']:
            if not any('/by-nc-sa/4.0/' in u for u in r['licencia_comprobada']):raise ValueError('Licencia individual no comprobada')
            add(r['id'],'ice',r['nombre'],r['url'],'PDF','ice_ncsa',['historia_espana','transformacion_economica'],['España','Europa'],[1900,2005],fecha_publicacion=r['fecha_publicacion'],autores=r['autores'],idioma='es',url_editor=r['pagina'])
    add('ec_crisis_europe_2009','ec','Economic Crisis in Europe: Causes, Consequences and Responses','https://ec.europa.eu/economy_finance/publications/pages/publication15887_en.pdf','PDF','ec_2009',['crisis_financiera','gran_depresion','politica_fiscal','politica_monetaria'],['Europa','Internacional'],[1929,2009],fecha_publicacion='2009',autores=['European Commission, Directorate-General for Economic and Financial Affairs'],idioma='en')
    add('ice_moncloa_cee_2005','ice','De los Pactos de la Moncloa a la entrada en la Comunidad Económica Europea (1977–1986)','https://www.revistasice.com/index.php/ICE/article/download/842/842','PDF','ice_ncsa',['transicion','pactos_moncloa','integracion_europea'],['España','Europa'],[1977,1986],fecha_publicacion='2005-11-01',autores=['Enrique Fuentes Quintana'],idioma='es')
    add('adb_china_sustainable_2019','adb','Driving Investments Toward Sustainable Economic Growth in the People’s Republic of China','https://www.adb.org/sites/default/files/publication/536291/eawp-016-prc-sustainable-economic-growth.pdf','PDF','adb_igo',['china_reformas','inversion','desarrollo'],['China','Asia'],[1978,2019],fecha_publicacion='2019-09',autores=['Cameron Hepburn','Nicholas Stern'],idioma='en')
    for slug,period,title,regions,topics in [
        ('hay-and-china','1899-1913','Secretary of State John Hay and the Open Door in China, 1899–1900',['China','Asia'],['comercio','imperialismo']),
        ('export-import-bank','1921-1936','New Deal Trade Policy: The Export-Import Bank and the Reciprocal Trade Agreements Act, 1934',['EEUU','Internacional'],['new_deal','comercio']),
        ('allende','1969-1976','The Allende Years and the Pinochet Coup, 1969–1973',['Chile','América Latina'],['transformacion_economica','nacionalizacion']),
        ('china-policy','1977-1980','China Policy',['China','Asia'],['china_reformas','comercio']),
    ]:
        add('state_'+slug.replace('-','_'),'state',title,f'https://history.state.gov/milestones/{period}/{slug}','HTML','state_milestones_cc0',topics,regions,[int(period[:4]),int(period[-4:])],extraer_txt='div#'+slug,idioma='en')
    c['fuentes'].extend(sources)
    for s in c['fuentes']:
        if s.get('lote')==LOTE and s['id'].startswith('owid_texto_'):
            s['matriz']['periodo']=[0,0];s['cobertura_temporal_declarada']='Sin delimitación temporal exhaustiva confirmada; artículo histórico/métodológico, no inferir cobertura de fechas bibliográficas.'
    guardar_json(p,c)
    guardar_json(RAIZ/'config/ampliacion_fase4.json',{'version':1,'fecha':'2026-12-10','lote':LOTE,'fuentes':[s['id'] for s in c['fuentes'] if s.get('lote')==LOTE],
        'descartes':[{'url':'https://recyt.fecyt.es/index.php/Hyp/article/view/41325','motivo':'CC BY-NC-ND: mantener referencia candidata; no habilitar síntesis local sin resolver condición ND.'},{'url':'https://ourworldindata.org/rich-poor-working-hours','motivo':'Marcado como desactualizado por la fuente; preferir artículo metodológico y revisión histórica.'}],
        'nota':'Cada versión descargada exige revisión individual SHA antes de uso generativo local. No habilita Groq ni redistribución de originales.'})
    print(json.dumps({'nuevas':len(sources),'lote':LOTE}))

if __name__=='__main__':main()
