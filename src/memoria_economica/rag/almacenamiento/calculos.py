"""Aritmética Decimal, resultados serializables y referencias completas."""
from __future__ import annotations

from decimal import Decimal,localcontext,ROUND_HALF_EVEN
import json
from .consultas import EvidenciaInsuficiente
from .tipos import periodo_original


class SeriesIncompatibles(ValueError):pass

def unidades_eurostat_equivalentes(a,b):
    """Excepción revisada por código nativo, no por parecido del nombre de unidad.

    El normalizador conserva ámbitos territoriales diferentes en unidad_id.
    CLV20 en EUR identifica volumen encadenado con referencia 2020, no PPA.
    No se aplica a moneda nacional, índices, bases distintas u otros proveedores.
    """
    codigos={'eurostat_pib':('nama_10_gdp','CLV20_MEUR'),'eurostat_pib_pc':('nama_10_pc','CLV20_EUR_HAB')}
    if a.get('fuente_id')!=b.get('fuente_id') or a.get('fuente_id') not in codigos:return False
    codigo,unidad=codigos[a['fuente_id']]
    if a.get('codigo_original')!=codigo or b.get('codigo_original')!=codigo:return False
    if any(json.loads(o['dimensiones_json']).get('unit')!=unidad for o in (a,b)):return False
    campos=('unidad','magnitud','moneda_iso','escala_decimal','precios','anio_base','ajuste_ppa','anio_ppa')
    return (all(k in a and k in b and a[k]==b[k] for k in campos)
        and a['moneda_iso']=='EUR' and a['precios']=='encadenados' and a['escala_decimal']==(6 if unidad=='CLV20_MEUR' else 0))


def compatibles(a,b,entre_territorios=False):
    if a.get('calculo_habilitado') is False or b.get('calculo_habilitado') is False:raise SeriesIncompatibles('Unidades pendientes de revisión; no se certifica comparabilidad')
    campos=['fuente_id','indicador_id','unidad_id','frecuencia','ajuste_estacional','metodologia','edicion_id']
    if entre_territorios and unidades_eurostat_equivalentes(a,b):campos.remove('unidad_id')
    if not (entre_territorios and a.get('indicador_normalizado')==b.get('indicador_normalizado')==1):campos.append('codigo_original')
    if not entre_territorios:campos.append('territorio_id')
    diferentes=[k for k in campos if a[k]!=b[k]]
    no_semanticas={'DECIMALS','Decimals','TIME_FORMAT','Time Format'}
    dims=lambda o:{k:v for k,v in json.loads(o['dimensiones_json']).items() if k not in no_semanticas}
    if dims(a)!=dims(b):diferentes.append('dimensiones_json')
    if diferentes:raise SeriesIncompatibles('Series incompatibles en: '+', '.join(diferentes))
    if (a['estado']=='prevision')!=(b['estado']=='prevision'):raise SeriesIncompatibles('Mezcla de previsión y dato no marcado como previsión: requiere resultados separados')
    return True


def referencia(o):
    return {k:o[k] for k in ['observacion_id','serie_id','edicion_id','fuente_id','codigo_original','territorio_id','periodo_original','estado','valor_decimal','valor_original','unidad','escala_decimal','frecuencia','ajuste_estacional','dimensiones_json','metodologia','calculo_habilitado','archivo_sha256','localizador','url_original'] if k in o}


def _valor(o):
    if o['valor_decimal'] is None:raise EvidenciaInsuficiente('valor ausente')
    if o.get('calculo_habilitado') is False:raise SeriesIncompatibles('Unidad o cabeceras complejas pendientes de desambiguación; se conserva el valor y su referencia, sin derivar cálculos')
    if o.get('magnitud')=='otra':raise SeriesIncompatibles('Unidad sin interpretar: consultar y validar el descriptor original antes de calcular')
    return Decimal(o['valor_decimal'])


def variacion(inicial,final,operacion='porcentual'):
    compatibles(inicial,final);a,b=_valor(inicial),_valor(final)
    if inicial['periodo_inicio']>=final['periodo_inicio']:raise ValueError('Los extremos deben estar en orden temporal creciente')
    with localcontext() as ctx:
        ctx.prec=max(50,len(a.as_tuple().digits)+abs(a.adjusted())+20,len(b.as_tuple().digits)+abs(b.adjusted())+20);ctx.rounding=ROUND_HALF_EVEN
        if operacion=='absoluta':v=b-a;unidad=inicial['unidad']
        elif operacion=='puntos_porcentuales':
            if inicial['magnitud']!='porcentaje':raise SeriesIncompatibles('Los puntos porcentuales requieren niveles expresados en porcentaje; una fracción no se multiplica implícitamente')
            v=b-a;unidad='puntos porcentuales'
        elif operacion in {'porcentual','crecimiento','acumulado','cagr'}:
            if a==0:raise EvidenciaInsuficiente('denominador inicial cero')
            if a<0:raise SeriesIncompatibles('Tasa porcentual con base negativa: mostrar diferencia absoluta y contexto')
            ratio=b/a;unidad='%'
            if operacion=='cagr':
                if b<=0:raise SeriesIncompatibles('CAGR real requiere extremos positivos')
                f=inicial['frecuencia']
                if f not in {'A','Q','M'}:raise SeriesIncompatibles('CAGR solo con intervalos anuales, trimestrales o mensuales completos')
                def ordinal(o):
                    y,m=map(int,o['periodo_inicio'][:7].split('-'));return y if f=='A' else y*4+(m-1)//3 if f=='Q' else y*12+m-1
                anios=Decimal(ordinal(final)-ordinal(inicial))/Decimal({'A':1,'Q':4,'M':12}[f]);v=(ctx.power(ratio,Decimal(1)/anios)-1)*100
            else:v=(ratio-1)*100
        else:raise ValueError('Operación no admitida')
        return {'operacion':operacion,'resultado_decimal':str(+v),'unidad':unidad,'precision_decimal':ctx.prec,'redondeo':'ROUND_HALF_EVEN','referencias':[referencia(inicial),referencia(final)],'nota':'Calculado sobre extremos; no afirma disponer de periodos intermedios ni causalidad.'}


def resumen(observaciones):
    if not observaciones:raise EvidenciaInsuficiente('serie vacía')
    datos=sorted((o for o in observaciones if o['valor_decimal'] is not None),key=lambda o:o['periodo_inicio'])
    if not datos:raise EvidenciaInsuficiente('no hay valores numéricos')
    for o in datos[1:]:compatibles(datos[0],o)
    with localcontext() as ctx:
        ctx.rounding=ROUND_HALF_EVEN
        ctx.prec=max(50,max(len(_valor(o).as_tuple().digits)+abs(_valor(o).adjusted()) for o in datos)+len(str(len(datos)))+20)
        minimo=min(datos,key=_valor);maximo=max(datos,key=_valor);media=sum((_valor(o) for o in datos),Decimal(0))/len(datos)
        return {'n':len(datos),'inicial':referencia(datos[0]),'final':referencia(datos[-1]),'minimo':referencia(minimo),'maximo':referencia(maximo),'media_decimal':str(media),'unidad':datos[0]['unidad'],'precision_decimal':ctx.prec,'referencias':[referencia(o) for o in datos],'advertencia':'Media aritmética no ponderada de observaciones; no es una agregación territorial ni temporal.'}


def periodos_ausentes(observaciones,desde,hasta,frecuencia):
    if frecuencia not in {'A','Q','M'}:raise ValueError('No se inventa calendario diario; indicar calendario de publicación para D/IRREGULAR')
    _,a,_,_=periodo_original(desde,frecuencia);_,_,b,_=periodo_original(hasta,frecuencia)
    presentes={o['periodo_inicio'] for o in observaciones if o['valor_decimal'] is not None};y,m=map(int,a[:7].split('-'));resultado=[]
    while f'{y:04}-{m:02}-01'<=b:
        p=str(y) if frecuencia=='A' else f'{y}Q{(m-1)//3+1}' if frecuencia=='Q' else f'{y}-{m:02}'
        if periodo_original(p,frecuencia)[1] not in presentes:resultado.append(p)
        m+={'A':12,'Q':3,'M':1}[frecuencia]
        while m>12:m-=12;y+=1
    return resultado


def capitalizar_tasas(observaciones):
    """Componer tasas de periodos consecutivos, no sumar porcentajes."""
    if not observaciones:raise EvidenciaInsuficiente('sin tasas')
    observaciones=sorted(observaciones,key=lambda o:o['periodo_inicio'])
    if len({o['periodo_inicio'] for o in observaciones})!=len(observaciones):raise SeriesIncompatibles('Periodos duplicados')
    for o in observaciones[1:]:compatibles(observaciones[0],o)
    if observaciones[0]['magnitud']!='porcentaje':raise SeriesIncompatibles('Se requieren tasas en porcentaje y su definición de intervalo')
    if observaciones[0]['indicador_id'] not in {'pib_crecimiento','inflacion'}:raise SeriesIncompatibles('Solo variaciones anuales de PIB o IPC con equivalencia explícita; no capitalizar niveles porcentuales')
    f=observaciones[0]['frecuencia']
    if f!='A':raise SeriesIncompatibles('Composición inicial restringida a tasas anuales; no capitalizar variaciones interanuales mensuales')
    if periodos_ausentes(observaciones,observaciones[0]['periodo_original'],observaciones[-1]['periodo_original'],f):raise EvidenciaInsuficiente('faltan tasas intermedias')
    with localcontext() as ctx:
        ctx.prec=80;ctx.rounding=ROUND_HALF_EVEN;producto=Decimal(1)
        for o in observaciones:
            v=_valor(o)
            if v < -100:raise SeriesIncompatibles('Tasa inferior a -100%')
            producto*=1+v/100
        return {'operacion':'capitalizar_tasas_anuales','resultado_decimal':str((producto-1)*100),'unidad':'%','precision_decimal':80,'referencias':[referencia(o) for o in observaciones]}
