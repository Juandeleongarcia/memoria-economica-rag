"""Catálogo dirigido a lagunas, URLs oficiales y permisos explícitos por colección.

No descarga, no autoriza automáticamente contexto y no duplica URLs existentes.
"""
import json
from memoria_economica.evaluacion.referencias import RAIZ,guardar

SOURCES=[
 ('dollar-diplo','1899-1913','Dollar Diplomacy, 1909–1913',[1900,1913],['Internacional'],'financiacion'),
 ('dawes','1921-1936','The Dawes Plan, the Young Plan, German Reparations, and Inter-allied War Debts',[1918,1936],['Europa','EEUU'],'deuda_reparaciones'),
 ('great-depression','1921-1936','The Great Depression and U.S. Foreign Policy',[1929,1939],['Internacional'],'gran_depresion'),
 ('protectionism','1921-1936','Protectionism in the Interwar Period',[1921,1936],['Internacional'],'comercio'),
 ('lend-lease','1937-1945','Lend-Lease and Military Aid to the Allies in the Early Years of World War II',[1939,1945],['Internacional'],'segunda_guerra_mundial'),
 ('bretton-woods','1937-1945','Bretton Woods-GATT, 1941–1947',[1941,1947],['Internacional'],'bretton_woods'),
 ('japan-reconstruction','1945-1952','Occupation and Reconstruction of Japan, 1945–52',[1945,1952],['Japón'],'reconstruccion'),
 ('marshall-plan','1945-1952','Marshall Plan, 1948',[1945,1952],['Europa'],'plan_marshall'),
 ('korean-war','1945-1952','Korean War and Japan’s Recovery',[1950,1953],['Japón','Asia'],'reconstruccion'),
 ('nixon-shock','1969-1976','Nixon and the End of the Bretton Woods System, 1971–1973',[1971,1973],['Internacional'],'bretton_woods'),
 ('oil-embargo','1969-1976','Oil Embargo, 1973–1974',[1973,1974],['Internacional'],'crisis_petroleo'),
 ('collapse-soviet-union','1989-1992','The Collapse of the Soviet Union',[1989,1992],['URSS','Europa'],'transicion_sovietica'),
 ('apec','1989-1992','Asia Pacific Economic Cooperation (APEC), 1989',[1989,1992],['Asia'],'integracion_comercial'),
 ('north-south-dialogue','1977-1980','The North-South Dialogue and Economic Diplomacy',[1977,1980],['Internacional'],'desarrollo'),
 ('mexican-oil','1937-1945','Mexican Expropriation of Foreign Oil, 1938',[1937,1945],['México'],'recursos_naturales'),
]


def main():
    path=RAIZ/'config/fuentes.json';catalog=json.loads(path.read_text(encoding='utf-8'));known={s['url'] for s in catalog['fuentes']};added=[]
    license_url='https://github.com/HistoryAtState/milestones/blob/master/LICENSE.md'
    catalog['licencias']['state_milestones_cc0']={'nombre':'Milestones: CC0 1.0, repositorio oficial HistoryAtState',
        'url':license_url,'condiciones':'Dedicación mundial CC0 de esta colección. No implica aval institucional; imágenes y material de terceros fuera del corpus. Colección retirada/no actualizada; contrastar interpretaciones con otras fuentes.'}
    for slug,period,title,years,regions,event in SOURCES:
        url=f'https://history.state.gov/milestones/{period}/{slug}'
        if url in known:continue
        sid='state_'+slug.replace('-','_')
        catalog['fuentes'].append({'id':sid,'institucion_id':'state','institucion':'Office of the Historian, U.S. Department of State',
            'nombre':title,'url':url,'formato':'HTML','archivo':sid+'.html','tipo':'documental','licencia_id':'state_milestones_cc0','perfil':'',
            'extraer_txt':'div#'+slug,'indicadores':[],'unidades':'Contexto documental; no datos armonizados',
            'metodologia':'Texto editorial institucional CC0 de Milestones. Colección retirada: conservar perspectiva/limitaciones; no asumir consenso histórico ni actualidad. No descargar imágenes.',
            'cobertura_temporal_declarada':str(years[0])+'–'+str(years[1]),'cobertura_geografica_declarada':'; '.join(regions),
            'eventos':[event],'lote':'optimizacion_estrategica_20261209','matriz':{'periodo':years,'regiones':regions,'temas':[event]},
            'aporte_nuevo':'Síntesis específica del episodio: complementar informes extensos existentes con mecanismos y cronología directamente localizables.',
            'permiso_origen':license_url})
        known.add(url);added.append(sid)
    pdf='https://www.ecb.europa.eu/pub/pdf/other/mopo_strat_art1.pdf'
    if pdf not in known:
        sid='ecb_great_inflation_2010'
        catalog['fuentes'].append({'id':sid,'institucion_id':'ecb','institucion':'Banco Central Europeo','nombre':'The Great Inflation: lessons for monetary policy',
            'url':pdf,'formato':'PDF','archivo':sid+'.pdf','tipo':'documental','licencia_id':'ecb','perfil':'',
            'indicadores':[],'unidades':'Contexto original, sin cálculos desde PDF','metodologia':'Artículo institucional del Monthly Bulletin, mayo 2010. Comprobar primera página y excepciones de terceros antes del permiso remoto.',
            'cobertura_temporal_declarada':'1965–1985','cobertura_geografica_declarada':'Internacional','eventos':['estanflacion','crisis_petroleo','politica_monetaria'],
            'lote':'optimizacion_estrategica_20261209','matriz':{'periodo':[1965,1985],'regiones':['Internacional'],'temas':['inflacion','politica_monetaria']},
            'aporte_nuevo':'Análisis dirigido de mecanismos de la Gran Inflación, oferta, política monetaria y diferencias entre países.'});added.append(sid)
    guardar(path,catalog);guardar(RAIZ/'config/ampliacion_estrategica.json',{'version':1,'lote':'optimizacion_estrategica_20261209',
        'fuentes':[s['id'] for s in catalog['fuentes'] if s.get('lote')=='optimizacion_estrategica_20261209'],
        'nota':'Adquisición independiente del asistente. Registro de contexto requiere revisión individual posterior a descarga; ninguna autorización por esta lista.'})
    print(json.dumps({'nuevas_entradas':added,'total_catalogo':len(catalog['fuentes'])},ensure_ascii=False))


if __name__=='__main__':main()
