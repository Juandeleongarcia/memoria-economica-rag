"""Adaptadores locales de CSV/JSON; generan registros, no consultan servicios."""
from __future__ import annotations

import csv
import json
import math
import re
from decimal import Decimal
from pathlib import Path

from ..ingesta.adquisicion import RAIZ
from .normalizacion import interpretar_unidad
from .tipos import Registro

csv.field_size_limit(16*1024*1024)


def csv_filas(a,separador=',',saltar_wb=False):
    with (RAIZ/a['ruta_local']).open(encoding='utf-8-sig',newline='') as s:
        lector=csv.reader(s,delimiter=separador)
        cab=next(lector)
        if saltar_wb:
            while 'Country Code' not in cab:cab=next(lector)
        for fila in lector:
            if fila:yield lector.line_num,dict(zip(cab,fila))


def objeto(a):
    return json.loads((RAIZ/a['ruta_local']).read_text(encoding='utf-8-sig'),parse_float=Decimal)


def auxiliar(fuentes,ident):
    f=fuentes.get(ident)
    return f['archivos'][0] if f and f['estado']=='descargada' else None


def leer(f,fuentes):
    perfil=f.get('perfil');fid=f['id']
    a=f['archivos'][0]
    if perfil=='banco_mundial_zip':
        a=next(x for x in f['archivos'] if x['formato']=='CSV' and Path(x['ruta_local']).name.startswith('API_'))
        meta=next((x for x in f['archivos'] if x['formato']=='CSV' and Path(x['ruta_local']).name.startswith('Metadata_Indicator')),None)
        md=next(iter(csv_filas(meta)),(0,{}))[1] if meta else {}
        unidades={}
        for n,r in csv_filas(a,saltar_wb=True):
            codigo=r['Indicator Code']
            if codigo not in unidades:unidades[codigo]=interpretar_unidad('persons' if codigo=='SP.POP.TOTL' else r['Indicator Name'])
            for periodo,valor in r.items():
                if re.fullmatch(r'\d{4}',periodo):
                    u=unidades[codigo]
                    yield Registro(r['Country Code'],periodo,r['Indicator Code'],valor,a['ruta_local'],{'fila_csv':n,'columna':periodo},nombre=r['Indicator Name'],nombre_territorio=r['Country Name'],unidad=u,definicion=md.get('Indicator Description',''),metadatos=md,estado='estimado' if 'modeled ILO estimate' in r['Indicator Name'] or 'modelled ILO estimate' in r['Indicator Name'] else 'no_clasificado')
    elif perfil=='gmd':
        meta={r['variables']:r for _,r in csv_filas(auxiliar(fuentes,'gmd_variables'))}
        excluidos={'countryname','ISO3','id','year','income_group'};unidades={}
        for n,r in csv_filas(a):
            for codigo,valor in r.items():
                if codigo in excluidos or codigo.startswith('forecast_'):continue
                md=meta.get(codigo,{})
                flag=r.get('forecast_'+codigo)
                if codigo not in unidades:
                    u=interpretar_unidad(md.get('units','Indicador binario de crisis' if 'Crisis' in codigo else 'No suministrada'))
                    if codigo=='pop':u.update(magnitud='personas',precios='no_aplica',ajuste_ppa='no')
                    if codigo.startswith(('nGDP','rGDP')):
                        u.update(magnitud='moneda_por_persona' if '_pc' in codigo else 'moneda',precios='constantes' if codigo.startswith('rGDP') else 'corrientes',ajuste_ppa='no')
                        u['base_no_suministrada']='No se presupone año base común de las series reales'
                    unidades[codigo]=u
                u=unidades[codigo]
                yield Registro(r['ISO3'],r['year'],codigo,valor,a['ruta_local'],{'fila_csv':n,'columna':codigo},nombre=md.get('definition',codigo),nombre_territorio=r['countryname'],unidad=u,estado='prevision' if flag in {'1','1.0'} else 'no_clasificado',flags={'forecast':flag,'income_group':r.get('income_group')},definicion=md.get('definition',''),metadatos=md)
    elif perfil=='wid':
        ma=auxiliar(fuentes,fid+'_meta');meta={}
        if ma:
            for _,r in csv_filas(ma,';'):meta[(r['variable'],r.get('age'),r.get('pop'))]=r
        unidades={}
        for n,r in csv_filas(a,';'):
            clave=(r['variable'],r.get('age'),r.get('pop'));md=meta.get(clave,{})
            if clave not in unidades:unidades[clave]=interpretar_unidad(md.get('unit','No suministrada'))
            yield Registro(r['country'],r['year'],r['variable'],r['value'],a['ruta_local'],{'fila_csv':n,'columna':'value'},nombre=md.get('shortname',r['variable']),unidad=unidades[clave],dimensiones={k:r.get(k) for k in ('percentile','age','pop')},flags={'data_quality':r.get('data_quality')},definicion=md.get('technicaldes',''),metadatos=md)
    elif perfil=='owid':
        ma=auxiliar(fuentes,fid+'_meta');meta=objeto(ma) if ma else {}
        unidades={}
        for n,r in csv_filas(a):
            for codigo,valor in r.items():
                if codigo in {'Entity','Code','Year'}:continue
                md=meta.get('columns',{}).get(codigo,{})
                if codigo not in unidades:unidades[codigo]=interpretar_unidad(md.get('unit','No suministrada'))
                yield Registro(r.get('Code') or 'OWID:'+r['Entity'],r['Year'],codigo,valor,a['ruta_local'],{'fila_csv':n,'columna':codigo},nombre=codigo,nombre_territorio=r['Entity'],unidad=unidades[codigo],definicion=str(md.get('descriptionShort','')),metadatos=md)
    elif perfil in {'ilostat','ocde','ecb_csv','fred'} or fid=='ine_paro':
        for n,r in csv_filas(a,';' if fid=='ine_paro' else ','):
            flags={};estado='no_clasificado';ajuste='DESCONOCIDO';dims={};md={}
            if perfil=='ilostat':
                territorio,periodo,codigo,valor=r['ref_area'],r['time'],r['indicator'],r['obs_value'];nombre=codigo;tn='';fr='A'
                dims={k:v for k,v in r.items() if k in {'source','sex','classif1','classif2'}}
                flags={k:v for k,v in r.items() if k.startswith('note_') or k=='obs_status'}
                u=interpretar_unidad('Percent' if codigo.endswith('_RT') else 'No suministrada; consultar código ILOSTAT')
            elif perfil=='ocde':
                territorio,periodo,codigo,valor=r['REF_AREA'],r['TIME_PERIOD'],r['MEASURE'],r['OBS_VALUE'];nombre=r.get('Measure',codigo);tn=r.get('Reference area','');fr=r['FREQ']
                dims={k:r.get(k) for k in ['METHODOLOGY','EXPENDITURE','ADJUSTMENT','TRANSFORMATION','DURABILITY','BASE_PER']};flags={'OBS_STATUS':r.get('OBS_STATUS')}
                u=interpretar_unidad(r.get('Unit of measure') or r['UNIT_MEASURE'],escala_decimal=int(r.get('UNIT_MULT') or 0));ajuste={'N':'NSA','Y':'SA'}.get(r.get('ADJUSTMENT'),'DESCONOCIDO')
            elif perfil=='ecb_csv':
                territorio,periodo,codigo,valor='ECB:EA',r['TIME_PERIOD'],r['KEY'],r['OBS_VALUE'];nombre=r.get('TITLE') or codigo;tn='Zona del euro (serie BCE)';fr=r['FREQ']
                dims={k:r.get(k) for k in ['CURRENCY','CURRENCY_DENOM','EXR_TYPE','EXR_SUFFIX','DATA_TYPE','FM_PROVIDER','FM_DATA_TYPE'] if k in r};flags={'OBS_STATUS':r.get('OBS_STATUS')}
                u=interpretar_unidad(r.get('UNIT') or f['unidades'],escala_decimal=int(r.get('UNIT_MULT') or 0));md={k:r.get(k) for k in ['TITLE','TITLE_COMPL','UNIT','UNIT_INDEX_BASE','DECIMALS','COMPILATION'] if k in r}
            elif perfil=='fred':
                codigo=f['indicadores'][0];territorio='USA';periodo=r['observation_date'];valor=r[codigo];nombre=codigo;tn='United States';fr='Q' if codigo in {'GDP','GDPC1','GFDEGDQ188S'} else 'M' if codigo in {'CPIAUCSL','UNRATE','M0892AUSM156SNBR'} else 'D'
                if fr=='Q':periodo=periodo[:4]+'Q'+str((int(periodo[5:7])-1)//3+1)
                elif fr=='M':periodo=periodo[:7]
                u=interpretar_unidad(f['unidades']);flags={'fecha_csv':r['observation_date']};ajuste='SAAR' if codigo in {'GDP','GDPC1'} else 'SA' if codigo in {'CPIAUCSL','UNRATE'} else 'DESCONOCIDO'
            else:
                territorio='ESP' if r['Comunidades y Ciudades Autónomas']=='Total Nacional' else 'INE:'+r['Comunidades y Ciudades Autónomas'];periodo=r['Periodo'];codigo='paro';valor=r['Total'];nombre='Tasa de paro';tn=r['Comunidades y Ciudades Autónomas'];fr='Q';u=interpretar_unidad('Percent');dims={'Sexo':r['Sexo'],'Edad':r['Edad']};ajuste='NSA'
            status=flags.get('OBS_STATUS') or flags.get('obs_status') or ''
            estado={'E':'estimado','P':'provisional','A':'observado','F':'prevision'}.get(status,estado)
            yield Registro(territorio,periodo,codigo,valor,a['ruta_local'],{'fila_csv':n,'columna':'Total' if fid=='ine_paro' else 'obs_value' if perfil=='ilostat' else 'OBS_VALUE' if perfil!='fred' else codigo},nombre=nombre,nombre_territorio=tn,frecuencia=fr,unidad=u,dimensiones=dims,flags=flags,estado=estado,ajuste=ajuste,metadatos=md,locale='es' if fid=='ine_paro' else 'en')
    elif perfil=='imf_serie':
        o=objeto(a)
        for codigo,paises in o['values'].items():
            if not isinstance(paises,dict):continue
            md=o['indicators'][codigo];p=md.get('projection-year')
            for t,periodos in paises.items():
                for periodo,valor in periodos.items():
                    yield Registro(t,periodo,codigo,valor,a['ruta_local'],{'puntero_json':f'/values/{codigo}/{t}/{periodo}'},nombre=md['label'],unidad=interpretar_unidad(md['unit']),definicion=md.get('description',''),metadatos=md,estado='prevision' if p and int(periodo)>=int(p) else 'no_clasificado',flags={'projection-year':p,'dataset':md.get('dataset')})
    elif perfil=='eurostat':
        o=objeto(a);ids=o['id'];size=o['size'];codigos={};labels={}
        for d in ids:
            cat=o['dimension'][d]['category'];idx=cat['index'];codigos[d]={int(v):k for k,v in idx.items()} if isinstance(idx,dict) else dict(enumerate(idx));labels[d]=cat.get('label',{})
        valores=o['value'];pares=valores.items() if isinstance(valores,dict) else enumerate(valores)
        statuses=o.get('status',{})
        for offset,valor in pares:
            dims={d:codigos[d][(int(offset)//math.prod(size[i+1:]))%size[i]] for i,d in enumerate(ids)}
            t=dims.pop('geo');periodo=dims.pop('time');fr=dims.get('freq','A');uc=dims.get('unit','?');st=statuses.get(str(offset),'') if isinstance(statuses,dict) else statuses[int(offset)] if int(offset)<len(statuses) else ''
            yield Registro(t,periodo,f['indicadores'][0],valor,a['ruta_local'],{'offset_json_stat':int(offset),'dimensiones':{**dims,'geo':t,'time':periodo}},nombre=o['label'],nombre_territorio=labels['geo'].get(t,t),frecuencia=fr,unidad=interpretar_unidad(labels.get('unit',{}).get(uc,uc)),dimensiones=dims,estado='prevision' if 'f' in st else 'estimado' if 'e' in st else 'provisional' if 'p' in st else 'no_clasificado',flags={'status':st},metadatos={'updated':o.get('updated'),'labels_dimensiones':{d:labels[d] for d in ids if d not in {'geo','time'}}})
    elif perfil=='bis_bulk':
        a=next(x for x in f['archivos'] if x['formato']=='CSV')
        for n,r in csv_filas(a):
            periodos={k:v for k,v in r.items() if re.fullmatch(r'\d{4}(?:[-QM0-9]+)?',k)};md={k:v for k,v in r.items() if k not in periodos}
            t=r.get('REF_AREA') or r.get('BORROWERS_CTY');fr=r['FREQ'];codigo=r.get('Series') or fid
            dims={k:v for k,v in md.items() if k not in {'REF_AREA','Reference area','BORROWERS_CTY','Borrowers country','TITLE','Series','FREQ','Frequency','COMPILATION','SOURCE_REF','SUPP_INFO_BREAKS'}}
            u=interpretar_unidad('Percent' if fid in {'bis_ws_cbpol','bis_ws_dsr'} else r.get('Unit of measure') or r.get('UNIT_MEASURE','No suministrada'))
            for periodo,valor in periodos.items():
                # La matriz contiene una unión de fechas de otras frecuencias; no son huecos de esta serie.
                pf='D' if len(periodo)==10 else 'Q' if 'Q' in periodo else 'M' if len(periodo)==7 else 'A'
                if pf!=fr:continue
                yield Registro(t,periodo,codigo,valor,a['ruta_local'],{'fila_csv':n,'columna':periodo},nombre=r.get('TITLE') or codigo,nombre_territorio=r.get('Reference area',''),frecuencia=fr,unidad=u,dimensiones=dims,metadatos=md)
    else:
        from .lectores_libros import leer_libro
        yield from leer_libro(f,fuentes)
