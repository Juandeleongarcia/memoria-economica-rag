"""XLSX con decimales XML, XLS/DTA con representación reversible del binario."""
from __future__ import annotations

import calendar
import re
from datetime import datetime
from decimal import Decimal
from pathlib import Path

from ..ingesta.adquisicion import RAIZ
from .normalizacion import interpretar_unidad
from .tipos import Registro, decimal_original
from .xlsx_exacto import filas,hojas


JST_UNIDADES={
 'rgdpmad':'Real GDP per capita, PPP 1990 international $',
 'rgdpbarro':'Real GDP per capita index, 2005=100',
 'rconsbarro':'Real consumption per capita index, 2006=100',
 'cpi':'Consumer price index, 1990=100','hpnom':'Nominal house price index, 1990=100',
 'wage':'Nominal wages index, 1990=100','stir':'Percent per year','ltrate':'Percent per year',
 'unemp':'Percent','lev':'Percent','ltd':'Percent','noncore':'Percent',
 'iy':'Investment / GDP ratio','debtgdp':'Public debt / GDP ratio',
 'xrusd':'Local currency / USD',
}
JST_DINERO={'gdp','ca','imports','exports','narrowm','money','revenue','expenditure','tloans','tmort','thh','tbus','bdebt'}
JST_RETORNOS={'eq_tr','housing_tr','bond_tr','bill_rate','housing_capgain','housing_rent_rtn','housing_rent_yd','eq_capgain','eq_dp','bond_rate','eq_div_rtn','capital_tr','risky_tr','safe_tr'}


def tabla_simple(f):
    a=f['archivos'][0];fid=f['id'];hoja='Full data' if fid=='mpd_2023' else 'Sheet1' if fid=='jst_r6' else 'Data'
    it=filas(RAIZ/a['ruta_local'],hoja);_,cab=next(it)
    for n,row in it:
        r=dict(zip(cab,row));t=r.get('countrycode') or r.get('iso') or r.get('cnt');p=r.get('year')
        if not t or not p or not re.fullmatch(r'\d{1,4}',p):continue
        variables=['gdppc','pop'] if fid=='mpd_2023' else [k for k in cab if k not in {'year','country','iso','ifs','peg_type','peg_base'}] if fid=='jst_r6' else [k for k in cab[4:] if k and k!='War flag']
        for codigo in variables:
            dims={};flags={};estado='no_clasificado';nombre=codigo
            if fid=='mpd_2023':
                etiqueta='Real GDP per capita, PPP 2011 international $' if codigo=='gdppc' else 'Population, thousands of persons'
                # MPD combina reconstrucciones y estadísticas modernas; no existe
                # flag por celda. La antigüedad no prueba cómo se estimó un valor.
                estado='no_clasificado';dims={};nombre='PIB real por habitante' if codigo=='gdppc' else 'Población'
            elif fid=='jst_r6':
                etiqueta=JST_UNIDADES.get(codigo,'Nominal millions of local currency (consult country notes)' if codigo in JST_DINERO else 'Nominal return as fraction (ratio)' if codigo in JST_RETORNOS else 'Binary event / flag' if codigo in {'peg','peg_strict','crisisJST','crisisJST_old'} or codigo.endswith(('_ipolated','_interp')) else 'No suministrada; JST documentation pages 6–7 and country notes')
                flags={k:r.get(k) for k in ['peg_type','peg_base','rent_ipolated','housing_capgain_ipolated','eq_capgain_interp','eq_tr_interp','eq_dp_interp']};dims={'metodo_fronteras':'Consultar notas específicas del país; sin homogeneización propia'}
                if codigo in JST_RETORNOS and any(r.get(k)=='1' for k in ['housing_capgain_ipolated' if codigo.startswith('housing') else 'eq_tr_interp' if codigo.startswith('eq') else '_']):estado='estimado'
            else:
                variable=r['var'];dims={'sector':codigo};flags={'War flag':r.get('War flag')};nombre=variable+' | '+codigo
                etiqueta={'VA':'Value added, millions of current local currency','VA_Q15':'Value added, millions of constant 2015 local currency','EMP':'Employment, thousands of persons'}.get(variable,'No suministrada: '+variable)
                codigo=variable;estado='no_clasificado'
            valor=r.get(nombre.split(' | ')[-1] if fid=='etd_2023' else codigo)
            u=interpretar_unidad(etiqueta)
            if fid=='mpd_2023' and codigo=='gdppc':u.update(precios='constantes',anio_base=2011,anio_ppa=2011)
            etiqueta_nativa={'VA':'Gross value added at current basic prices','VA_Q15':'Gross value added at constant 2015 prices','EMP':'Number of persons engaged'}.get(codigo,nombre)
            yield Registro(t,p,codigo,valor,a['ruta_local'],{'hoja':hoja,'fila':n,'columna':nombre.split(' | ')[-1] if fid=='etd_2023' else codigo},nombre=etiqueta_nativa if fid=='etd_2023' else nombre,nombre_territorio=r.get('country',''),unidad=u,dimensiones=dims,flags=flags,estado=estado,metadatos={'referencia_metodologia':'mpd_metadatos' if fid=='mpd_2023' else 'jst_documentacion; páginas 6–7 y notas por país' if fid=='jst_r6' else 'ETD Notes, metadata rows 19–21; native values, no conversion'})
    if fid=='mpd_2023':
        it=filas(RAIZ/a['ruta_local'],'Regional data');next(it);_,cab=next(it)
        ugdp=interpretar_unidad('Real GDP per capita, PPP 2011 international $',precios='constantes',anio_base=2011,anio_ppa=2011)
        upop=interpretar_unidad('Population, thousands of persons')
        for n,row in it:
            if not row or not row[0] or not re.fullmatch(r'\d{4}',row[0]):continue
            for c in list(range(1,10))+list(range(11,20)):
                if c>=len(row) or row[c] is None:continue
                es_pop=c>=11;world=c in {9,19};codigo='pop' if es_pop else 'gdppc'
                # La hoja presenta PIBpc y población en bloques horizontales.
                # Una cabecera regional repetida no convierte población en PIBpc.
                nombre='World' if world else cab[c-10] if es_pop else cab[c]
                yield Registro('WLD' if world else 'MPD_REGION:'+nombre,row[0],codigo,row[c],a['ruta_local'],{'hoja':'Regional data','fila':n,'columna':c+1},nombre='Población' if es_pop else 'PIB real por habitante',nombre_territorio='World' if world else cab[c],unidad=upop if es_pop else ugdp,dimensiones={'agregacion':'Based on all available estimates, native MPD'},estado='no_clasificado',metadatos={'bloque':'Regional Population' if es_pop else 'Regional GDPpc','cabecera_original':cab[c] if c<len(cab) else None,'referencia':'Regional data, rows 1–2'})


def hfs(f):
    a=f['archivos'][0];p=RAIZ/a['ruta_local']
    for hoja in ['Annual data before 1800','Annual data 1800 onward','Monthly data']:
        it=filas(p,hoja);cab=None
        for n,row in it:
            if 'Country' in row and 'Series' in row:cab=row;continue
            if not cab or len(row)<10 or not row[0] or not row[2]:continue
            md={str(cab[i]):row[i] for i in range(min(10,len(row)))}
            codigo='|'.join(str(md.get(k) or '') for k in ['Category','Series'])
            dims={k:md.get(k) for k in ['Scale','Time','Source','Notes']};dims['hoja']=hoja;dims['variante_fila']=n
            u=interpretar_unidad(str(md.get('Unit') or 'No suministrada'),escala_decimal={'Thousands':3,'Millions':6,'Billions':9,'Units':0}.get(md.get('Scale'),0))
            for col in range(10,min(len(cab),len(row))):
                periodo=cab[col]
                if not periodo or not re.fullmatch(r'\d{1,4}(?:M\d{2})?',periodo):continue
                # Fuera de Start/End las celdas vacías son matriz estructural, no observaciones ausentes.
                valor=row[col]
                if valor is None:continue
                yield Registro(row[0],periodo,codigo,valor,a['ruta_local'],{'hoja':hoja,'fila':n,'columna':col+1},nombre=codigo,nombre_territorio=row[0],frecuencia='M' if hoja=='Monthly data' else 'A',unidad=u,dimensiones=dims,metadatos=md)


def etd_dta(f):
    import pandas as pd
    a=next(x for x in f['archivos'] if x['formato']=='DTA')
    with pd.read_stata(RAIZ/a['ruta_local'],convert_categoricals=False,chunksize=2000) as lector:
        n=0
        for frame in lector:
            for row in frame.itertuples(index=False,name=None):
                n+=1;r=dict(zip(frame.columns,row));var=r['Variable']
                for col in frame.columns[3:]:
                    valor=r[col]
                    etiqueta={'VA':'Millions of current local currency','VA_Q15':'Millions of constant 2015 local currency','EMP':'Thousands of persons employed'}.get(var,'No suministrada: '+var)
                    yield Registro(str(r['Country']),str(int(r['Year'])),var,repr(valor) if isinstance(valor,float) else valor,a['ruta_local'],{'fila_stata':n,'variable':col},nombre=var,unidad=interpretar_unidad(etiqueta),dimensiones={'sector':col},metadatos={'precision':'repr binario Stata; no redondeo adicional'})


def bde(f):
    import xlrd
    for a in f['archivos']:
        if a['formato']!='XLS':continue
        libro=xlrd.open_workbook(RAIZ/a['ruta_local'],on_demand=True)
        try:
            for h in libro.sheets():
                top=[h.row_values(n) for n in range(min(15,h.nrows))]
                hits=[(n,c) for n,r in enumerate(top) for c,v in enumerate(r) if str(v).strip().lower()=='years']
                if not hits:continue
                hr,yc=hits[0];metacab=top[:hr+1]
                for n in range(hr+1,h.nrows):
                    r=h.row_values(n);y=r[yc]
                    if not isinstance(y,(int,float)) or not y.is_integer() or not 1<=y<=2100:continue
                    for c,v in enumerate(r):
                        if c==yc or v=='':continue
                        etiquetas=[str(x[c]).strip() for x in metacab if c<len(x) and x[c]!='']
                        nombre=' | '.join(etiquetas) or h.name+f' columna {c+1}'
                        codigo=Path(a['ruta_local']).name+'|'+h.name+f'|col_{c+1}'
                        yield Registro('ESP',str(int(y)),codigo,repr(v) if isinstance(v,float) else v,a['ruta_local'],{'hoja':h.name,'fila':n+1,'columna':c+1},nombre=nombre,unidad=interpretar_unidad(' | '.join(str(v) for r in metacab for v in r if v!='')),metadatos={'cabeceras':metacab,'precision':'repr binario XLS; unidad global y cabeceras nativas, revisar variantes'})
        finally:libro.release_resources()


MESES={s.lower():i for i,s in enumerate(calendar.month_abbr) if s}


def periodo_boe(row,freq,anio):
    """Columnas temporales declaradas del libro, nunca inferidas de valores económicos."""
    def v(i):return row[i] if i<len(row) else None
    if freq=='A':
        for c in (0,1):
            if v(c) and re.fullmatch(r'\d{4}',v(c)) and 1000<=int(v(c))<=2100:return v(c),int(v(c)),c
    elif freq in {'Q','M'}:
        if v(0) and re.fullmatch(r'\d{5}(?:\.0)?',v(0)):
            from openpyxl.utils.datetime import from_excel
            fecha=from_excel(float(v(0)))
            return (f'{fecha.year}Q{(fecha.month-1)//3+1}' if freq=='Q' else f'{fecha.year}-{fecha.month:02}'),fecha.year,0
        if v(0) and re.fullmatch(r'\d{4}[- ]?Q[1-4]',v(0)):return v(0),int(v(0)[:4]),0
        if v(0) and re.fullmatch(r'\d{4}',v(0)):anio=int(v(0))
        sub=v(1)
        if anio and sub:
            if freq=='Q' and re.fullmatch(r'Q[1-4]',sub):return str(anio)+sub,anio,1
            if freq=='M':
                m=MESES.get(sub[:3].lower()) or (int(sub) if sub.isdigit() and 1<=int(sub)<=12 else None)
                if m:return f'{anio}-{m:02}',anio,1
    else:
        s=v(0)
        if s:
            if re.fullmatch(r'\d{1,2}/\d{1,2}/\d{4}',s):return datetime.strptime(s,'%d/%m/%Y').date().isoformat(),anio,0
            if re.fullmatch(r'\d{5}(?:\.0)?',s):
                from openpyxl.utils.datetime import from_excel
                return from_excel(float(s)).date().isoformat(),anio,0
    return None,anio,None


def boe(f):
    a=f['archivos'][0];p=RAIZ/a['ruta_local']
    for hoja in hojas(p):
        if not re.match(r'^[AQMWD]\d',hoja):continue
        freq=hoja[0];encabezados=[];anio=None;inicio=None;columnas={};atributos={};ultimo_periodo=None;bloque=1;intermedio=[]
        for n,row in filas(p,hoja):
            periodo,anio,yc=periodo_boe(row,freq,anio)
            if periodo is None:
                if inicio is None:encabezados.append((n,row))
                else:intermedio.append((n,row));intermedio=intermedio[-20:]
                continue
            if ultimo_periodo and periodo<=ultimo_periodo:
                bloque+=1
                if intermedio:encabezados=intermedio;columnas={};atributos={};inicio=None
            ultimo_periodo=periodo;intermedio=[]
            if inicio is None:
                inicio=n
                # Solo cabeceras antes de los datos. Se conservan filas completas para revisión.
                for hn,hr in encabezados:
                    for c,v in enumerate(hr):
                        if c>yc and v:
                            columnas.setdefault(c,[]).append(v)
            for c,valor in enumerate(row):
                if c<=yc or valor is None:continue
                # D1 incluye códigos de mes/año/día auxiliares, que no son tipos de interés.
                if hoja.startswith('D1.') and c!=2:continue
                if c not in atributos:
                    cab=columnas.get(c,[]);nombre=(' | '.join(cab) or hoja+f' columna {c+1}')[-2500:]
                    utexto=' | '.join(v for _,hr in encabezados for i,v in enumerate(hr) if v and (i==c or i==0 and any(x in v.lower() for x in ('£','units','million'))))
                    if hoja.startswith('D1.'):utexto='Percent per year; Bank Rate definition in sheet D1'
                    u=interpretar_unidad(utexto or 'Unidad sin desambiguar; consultar hoja y cabeceras');texto=nombre.lower();t='BOE:geografia_segun_cabeceras'
                    if 'england' in texto and 'uk' not in texto:t='BOE:England'
                    elif 'great britain' in texto and 'uk' not in texto:t='BOE:Great Britain'
                    elif any(x in texto for x in ('uk','sterling','bank rate')) or hoja.startswith(('Q','M','D','W')):t='GBR'
                    md={'cabeceras_columna':[(hn,hr[c]) for hn,hr in encabezados if c<len(hr) and hr[c]],'contexto_hoja':[(hn,hr[:2]) for hn,hr in encabezados[:3]],'fronteras':'Ver cabeceras; no homogeneizadas','unidad_desambiguada':False}
                    atributos[c]=(nombre,u,t,md)
                nombre,u,t,md=atributos[c]
                yield Registro(t,periodo,hoja+f'|col_{c+1}',valor,a['ruta_local'],{'hoja':hoja,'fila':n,'columna':c+1},nombre=nombre,frecuencia='D' if freq in {'W','D'} else freq,unidad=u,dimensiones={'hoja':hoja,'columna':c+1,'bloque_nativo':bloque,'frecuencia_nativa':freq,'calendario':'fecha observada; sin rellenar fines de semana' if freq in {'W','D'} else 'periodo de la hoja; revisar notas fiscales'},metadatos=md,estado='no_clasificado')


def leer_libro(f,fuentes):
    if f['id'] in {'mpd_2023','jst_r6','etd_2023'}:yield from tabla_simple(f)
    elif f['id']=='hfs_general':yield from hfs(f)
    elif f['id']=='etd_historico_enlazado':yield from etd_dta(f)
    elif f.get('perfil')=='bde_monetario':yield from bde(f)
    elif f['id']=='boe_millennium':yield from boe(f)
    else:raise ValueError('Perfil tabular no implementado: '+f['id'])
