"""Resolución de nombres y composición explícita; nunca suma países ni inventa regiones."""
import re
from ..almacenamiento.tipos import normalizar_nombre

ALIAS = {'espana':'ESP','alemania':'DEU','italia':'ITA','japon':'JPN','rusia':'RUS',
    'egipto':'EGY','reino unido':'GBR','estados unidos':'USA','francia':'FRA','china':'CHN',
    'india':'IND','brasil':'BRA','mexico':'MEX','argentina':'ARG','mundo':'WLD','mundial':'WLD',
    'zona euro':'EUROSTAT:EA','zona del euro':'EUROSTAT:EA','eurozona':'EUROSTAT:EA',
    'union europea':'EUROSTAT:EU27_2020','ue 27':'EUROSTAT:EU27_2020',
    'asia oriental y pacifico':'EAS','asia meridional':'SAS','europa y asia central':'ECS',
    'zona euro de 20 paises':'EUROSTAT:EA20','zona euro de 21 paises':'EUROSTAT:EA21'}
INDEFINIDAS=('europa','asia','africa','america del norte','america latina','oceania')

def resolver(pregunta,filas):
    texto=normalizar_nombre(pregunta);disponibles={r['territorio_id'] for r in filas}
    mapa={normalizar_nombre(r['nombre']):r['territorio_id'] for r in filas}
    mapa.update({k:v for k,v in ALIAS.items() if v in disponibles})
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
