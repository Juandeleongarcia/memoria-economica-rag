"""Añade selecciones económicas complementarias, sin hacer solicitudes de red."""
import argparse
import json

from memoria_economica.rag.ingesta.adquisicion import RAIZ, guardar_json, validar_catalogo

GRAFICOS = ['energy-mix','per-capita-energy-use','annual-co2-emissions-per-country',
            'share-electricity-renewables','oil-production-by-country','coal-production-by-country',
            'gas-production-by-country','crude-oil-prices','natural-gas-prices','coal-prices',
            'labor-productivity-per-hour-pennworldtable','life-expectancy','child-mortality',
            'gini-coefficient','share-of-population-living-in-extreme-poverty']


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--incorporar',action='store_true');args=p.parse_args()
    c=json.loads((RAIZ/'config/fuentes.json').read_text(encoding='utf-8'));ids={f['id'] for f in c['fuentes']};urls={f['url'] for f in c['fuentes']};nuevas=[]
    c['licencias'].update({
      'owid':{'nombre':'OWID y proveedor original; licencia por columna','url':'https://ourworldindata.org/how-to-use-our-world-in-data','condiciones':'Preservar archivo .metadata.json, atribuciones, transformaciones y derechos originales por indicador. No redistribuir originales en esta fase.'},
      'wid':{'nombre':'WID.world, condiciones y citas de cada serie','url':'https://wid.world/graphs-faq/','condiciones':'Datos y metadatos ofrecidos públicamente para investigación; conservar bibliografía nacional y metodología. No se presume licencia CC general ni autorización para republicar la base.'},
      'ilo':{'nombre':'OIT/ILOSTAT, aviso por publicación y datos','url':'https://ilostat.ilo.org/about/terms-of-use/','condiciones':'Uso académico con atribución y conservación de definiciones, flags, fuentes nacionales y revisiones. No redistribuir originales sin revisión expresa.'}})
    def add(id,inst,name,url,fmt='CSV',typ='cuantitativa',profile='',ind=None,**extra):
        if id in ids or url in urls:return
        ids.add(id);urls.add(url)
        nuevas.append(dict(id=id,institucion_id=inst,institucion={'owid':'Our World in Data / proveedor original','wid':'World Inequality Database / World Inequality Lab','ilo':'Organización Internacional del Trabajo / ILOSTAT','ecb':'Banco Central Europeo','bis':'Banco de Pagos Internacionales','boe':'Bank of England'}[inst],
            nombre=name,url=url,formato=fmt,archivo=id+'.'+fmt.lower(),tipo=typ,cobertura_temporal_declarada='Todo el histórico ofrecido; medir valores reales desde 1900',cobertura_geografica_declarada='Según códigos de la fuente y filtros explícitos de URL',
            indicadores=ind or [],unidades='Conservar unidad, escala, precios y clasificación originales; ver metadatos',metodologia='No armonizar ni agregar en adquisición. Conservar periodo, fuente primaria, flags, variantes y metodología.',licencia_id=inst,perfil=profile,eventos=[],lote='ampliacion_04_datos',**extra))
    for slug in GRAFICOS:
        stem='owid_'+slug.replace('-','_')
        add(stem,'owid',slug+' — datos','https://ourworldindata.org/grapher/'+slug+'.csv',profile='owid',ind=[slug])
        add(stem+'_meta','owid',slug+' — metadatos','https://ourworldindata.org/grapher/'+slug+'.metadata.json',fmt='JSON',typ='metadatos',perfil_metadatos_de=stem)
    for country in ['ES','US','CN','IN','BR','ZA','JP']:
        add('wid_'+country.lower(),'wid','Distribución de ingresos y riqueza — '+country,'https://wid.world/bulk_download/WID_data_'+country+'.csv',profile='wid',
            ind=['sptinc992j','shweal992j','aptinc992j','ahweal992j'],pais_original=country)
        add('wid_'+country.lower()+'_meta','wid','Metadatos y bibliografía WID — '+country,'https://wid.world/bulk_download/WID_metadata_'+country+'.csv',typ='metadatos')
    for moneda in ['USD','GBP','JPY','CNY','INR','BRL','ZAR']:
        add('ecb_cambio_'+moneda.lower(),'ecb','Tipo de cambio medio anual '+moneda+'/EUR',f'https://data-api.ecb.europa.eu/service/data/EXR/A.{moneda}.EUR.SP00.A?format=csvdata',profile='ecb_csv',ind=['EXR.'+moneda+'.EUR'])
    add('ecb_deposito','ecb','Tipo de la facilidad de depósito BCE','https://data-api.ecb.europa.eu/service/data/FM/B.U2.EUR.4F.KR.DFR.LEV?format=csvdata',profile='ecb_csv',ind=['FM.DFR'])
    for country in ['ESP','USA','CHN','JPN','IND','BRA','ZAF']:
        for code in ['UNE_DEAP_SEX_AGE_RT','SDG_0851_SEX_OCU_NB','SDG_0831_SEX_ECO_RT']:
            add('ilo_'+country.lower()+'_'+code.lower(),'ilo',code+' — '+country,
                f'https://rplumber.ilo.org/data/indicator/?id={code}&ref_area={country}&sex=SEX_T&timefrom=1900',profile='ilostat',ind=[code])
    # Rutas anunciadas en la página BIS; solo se considerarán disponibles si devuelven ZIP válidos.
    for flow in ['WS_CBPOL','WS_LONG_CPI','WS_DSR']:
        add('bis_'+flow.lower(),'bis',flow+' — estadísticas históricas BIS','https://www.bis.org/static/bulk/'+flow+'_csv_col.zip',fmt='ZIP',ind=[flow])
    c['licencias']['boe']={'nombre':'Bank of England research datasets','url':'https://www.bankofengland.co.uk/legal','condiciones':'Consulta académica del conjunto anunciado por el editor; verificar condiciones de cada fuente, no eludir restricciones ni redistribuir originales.'}
    add('boe_millennium','boe','A millennium of macroeconomic data for the UK','https://www.bankofengland.co.uk/-/media/boe/files/statistics/research-datasets/a-millennium-of-macroeconomic-data-for-the-uk.xlsx',fmt='XLSX')
    print('Selecciones nuevas:',len(nuevas),'; no se ha consultado Internet.')
    if args.incorporar:
        c['fuentes'].extend(nuevas);validar_catalogo(c);guardar_json(RAIZ/'config/fuentes.json',c)


if __name__=='__main__':main()
