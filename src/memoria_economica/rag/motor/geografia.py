"""Resolución de nombres y composición explícita; nunca suma países ni inventa regiones."""
import re
import json
from ..almacenamiento.tipos import normalizar_nombre
from ..ingesta.adquisicion import RAIZ

ALIAS = {'espana':'ESP','alemania':'DEU','italia':'ITA','japon':'JPN','rusia':'RUS',
    'egipto':'EGY','reino unido':'GBR','estados unidos':'USA','francia':'FRA','china':'CHN',
    'india':'IND','brasil':'BRA','mexico':'MEX','argentina':'ARG','mundo':'WLD','mundial':'WLD',
    'zona euro':'EUROSTAT:EA','zona del euro':'EUROSTAT:EA','eurozona':'EUROSTAT:EA',
    'union europea':'EUROSTAT:EU27_2020','ue 27':'EUROSTAT:EU27_2020',
    'asia oriental y pacifico':'EAS','asia meridional':'SAS','europa y asia central':'ECS',
    'zona euro de 20 paises':'EUROSTAT:EA20','zona euro de 21 paises':'EUROSTAT:EA21'}
INDEFINIDAS=('europa','asia','africa','america del norte','america latina','oceania')
ALIAS.update({normalizar_nombre(k):v for k,v in json.loads((RAIZ/'config/alias_paises_es.json').read_text(encoding='utf-8'))['alias'].items()})
GENTILICIOS={'ESP':['espanol','espanola','espanoles','espanolas','spanish'],
 'DEU':['aleman','alemana','alemanes','alemanas','german'], 'FRA':['frances','francesa','franceses','francesas','french'],
 'ITA':['italiano','italiana','italianos','italianas','italian'], 'GBR':['britanico','britanica','britanicos','britanicas','british'],
 'USA':['estadounidense','estadounidenses','american'], 'CHN':['chino','china','chinos','chinas','chinese'],
 'JPN':['japones','japonesa','japoneses','japonesas','japanese'], 'IND':['indio','india','indios','indias','indian'],
 'BRA':['brasileno','brasilena','brazilian'], 'MEX':['mexicano','mexicana','mexican'], 'ARG':['argentino','argentina','argentinian']}

# Composición contrastada antes de la ingesta, 10/12/2026, glosario Eurostat y
# cronología oficial BCE. Son metadatos; no se calculan medias de países.
FUENTE_EA='https://www.ecb.europa.eu/euro/intro/html/index.en.html'
COHORTES=[(1999,['Austria','Bélgica','Finlandia','Francia','Alemania','Irlanda','Italia','Luxemburgo','Países Bajos','Portugal','España']),
    (2001,['Grecia']),(2007,['Eslovenia']),(2008,['Chipre','Malta']),(2009,['Eslovaquia']),
    (2011,['Estonia']),(2014,['Letonia']),(2015,['Lituania']),(2023,['Croacia']),(2026,['Bulgaria'])]

def descripcion_agregado(territorio,desde,hasta):
    if territorio not in ('EUROSTAT:EA','EUROSTAT:EA20','EUROSTAT:EA21'):return None
    fijo=2023 if territorio.endswith('EA20') else 2026 if territorio.endswith('EA21') else None
    inicio=int(desde[:4]);fin=int(hasta[:4]);year=fijo or inicio
    if year<1999:return 'Zona euro: serie retrospectiva anterior a su creación; no se infiere composición histórica de este código. Consulte metadatos Eurostat.'
    miembros=[p for y,ps in COHORTES if y<=year for p in ps]
    cambios=[f'{y}: se incorpora '+', '.join(ps) for y,ps in COHORTES if not fijo and inicio<y<=fin]
    return ('Agregado oficial Eurostat '+territorio.split(':')[-1]+(': composición constante. ' if fijo else ': composición variable. ')+
        'Miembros '+('del agregado' if fijo else 'al inicio del intervalo')+': '+', '.join(miembros)+'. '+
        ('Cambios en el intervalo: '+'; '.join(cambios)+'. ' if cambios else '')+
        'Se usa la serie agregada publicada; el programa no promedia tasas ni suma unidades incompatibles. Composición contrastada 10/12/2026: '+FUENTE_EA)

def resolver(pregunta,filas):
    texto=normalizar_nombre(pregunta)
    for institucion in ('banco mundial','world bank','banco de espana','banco de inglaterra','bank of england','banco central europeo','fondo monetario internacional'):
        texto=re.sub(r'(?<!\w)'+institucion+r'(?!\w)',lambda m:' '*len(m.group()),texto)
    disponibles={r['territorio_id'] for r in filas}
    mapa={normalizar_nombre(r['nombre']):r['territorio_id'] for r in filas}
    mapa.update({k:v for k,v in ALIAS.items() if v in disponibles})
    mapa.update({nombre:iso for iso,nombres in GENTILICIOS.items() if iso in disponibles for nombre in nombres})
    # Los nombres ambiguos se comprueban antes que los nativos OWID: que exista
    # una región para emisiones no acredita su composición ni PIB comparable.
    for k in INDEFINIDAS:mapa.pop(k,None)
    ocupados=[];resultado=[]
    for nombre,codigo in sorted(mapa.items(),key=lambda x:-len(x[0])):
        if len(nombre)<3:continue
        for m in re.finditer(r'(?<!\w)'+re.escape(nombre)+r'(?!\w)',texto):
            if any(m.start()<b and m.end()>a for a,b in ocupados):continue
            ocupados.append(m.span())
            if codigo not in resultado:resultado.append(codigo)
    inciertas=[]
    for nombre in INDEFINIDAS:
        for m in re.finditer(r'(?<!\w)'+nombre+r'(?!\w)',texto):
            if not any(m.start()<b and m.end()>a for a,b in ocupados):inciertas.append(nombre)
    return resultado,sorted(set(inciertas))
