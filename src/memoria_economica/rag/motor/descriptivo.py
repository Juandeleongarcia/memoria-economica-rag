"""Descripción estadística con Decimal y referencias; no interpreta causalidad."""
from decimal import Decimal,localcontext
import re
from ..almacenamiento.calculos import compatibles,referencia,periodos_ausentes

NOMBRES={'ESP':'España','DEU':'Alemania','FRA':'Francia','ITA':'Italia','GBR':'Reino Unido','USA':'Estados Unidos','CHN':'China','JPN':'Japón','IND':'India','BRA':'Brasil','MEX':'México','ARG':'Argentina','WLD':'Mundo','EUROSTAT:EA':'Zona euro (composición variable)'}

def mostrar(valor):
    v=Decimal(valor)
    if v and abs(v)<Decimal('.005'):return ('−' if v<0 else '')+'menos de 0,01'
    return f'{v:,.2f}'.replace(',','_').replace('.',',').replace('_','.')

def _calculo(op,valor,unidad,datos,formula):
    return {'operacion':op,'resultado_decimal':str(valor),'unidad':unidad,'referencias':[referencia(o) for o in datos],'formula':formula,'precision_decimal':50,'nota':'Descripción de valores disponibles, sin inferir causas ni completar huecos.'}

def unidad_legible(o):
    if o['magnitud']=='porcentaje':
        return '% (estimación modelizada de la OIT)' if 'modeled ilo estimate' in o['unidad'].lower() else '%'
    return o['unidad']


def frase_valor(o,pais,indicador):
    """Redacción determinista; denominador y procedencia solo si constan en la serie."""
    nombre=re.sub(r'(?i)\b(?:tasa de\s+){2,}','tasa de ',indicador).strip()
    if not nombre.split()[0].isupper():nombre=nombre[:1].lower()+nombre[1:]
    unit=unidad_legible(o);raw=o.get('unidad','').lower()
    if 'labor force' in raw and '%' in raw:unit='% de la población activa'
    elif 'of gdp' in raw and '%' in raw:unit='% del PIB'
    if 'modeled ilo estimate' in raw:
        fuente='las estimaciones modelizadas de la Organización Internacional del Trabajo'
    else:fuente=o.get('fuente_nombre') or o.get('fuente_id') or 'la fuente indicada en las referencias'
    articulo='la' if nombre.startswith(('tasa','inflación','inflacion','población','poblacion','deuda','productividad','pobreza','cuenta','balanza','inversión','inversion')) else 'el'
    preposicion='del' if unit.startswith('%') else 'de'
    return f'En {o["periodo_original"]}, {articulo} {nombre} en {pais} fue {preposicion} {mostrar(o["valor_decimal"])} {unit}, según {fuente} [O{o["observacion_id"]}].'


def sintetizar(grupos,catalogo,plan,nombres=None):
    """Presentación conjunta; solo valores y relaciones calculados, sin causas."""
    texto=[]
    for indicador,grupo in zip(plan.indicadores,grupos):
        if not grupo:continue
        nombre=getattr(catalogo,'conceptos',{}).get(indicador,{}).get('nombre',indicador)
        nombre=re.sub(r'(?i)(?:tasa de\s+){2,}','Tasa de ',nombre)
        if len(grupo)>1 and all(len(xs)==1 for xs in grupo):
            names={xs[0]['territorio_id']:(nombres or NOMBRES).get(xs[0]['territorio_id'],xs[0]['territorio_id']) for xs in grupo}
            descripcion,_=comparar(grupo,names,nombre);texto.extend(descripcion[:1]);continue
        if len(grupo)>1:texto.append(f'{nombre}: comparación de las trayectorias disponibles entre {plan.desde} y {plan.hasta}.'+(' Las diferencias de tasas se expresan en puntos porcentuales.' if grupo[0][0]['magnitud']=='porcentaje' else ''))
        for datos in grupo:
            xs=sorted(datos,key=lambda o:o['periodo_inicio']);a,b=xs[0],xs[-1];pais=(nombres or NOMBRES).get(a['territorio_id'],a['territorio_id']);unit=unidad_legible(a)
            ref=lambda o:'[O'+str(o['observacion_id'])+']'
            if len(xs)==1:
                texto.append(frase_valor(a,pais,nombre));continue
            lo=min(xs,key=lambda o:Decimal(o['valor_decimal']));hi=max(xs,key=lambda o:Decimal(o['valor_decimal']))
            line=f'{pais}: pasó de {mostrar(a["valor_decimal"])} {unit} en {a["periodo_original"]} {ref(a)} a {mostrar(b["valor_decimal"])} en {b["periodo_original"]} {ref(b)}.'
            label='Mayor contracción anual' if indicador=='pib_crecimiento' and Decimal(lo['valor_decimal'])<0 else 'Mínimo'
            line+=f' {label}: {mostrar(lo["valor_decimal"])} {unit}, en {lo["periodo_original"]} {ref(lo)}. Máximo: {mostrar(hi["valor_decimal"])} {unit}, en {hi["periodo_original"]} {ref(hi)}.'
            texto.append(line)
    return texto

def analizar(datos,pais,indicador):
    xs=sorted((o for o in datos if o['valor_decimal'] is not None),key=lambda o:o['periodo_inicio'])
    if not xs:return [],[]
    a,b=xs[0],xs[-1];unit=unidad_legible(a);refs=lambda o:'[O'+str(o['observacion_id'])+']'
    texto=[f'{pais} — {indicador}: {mostrar(a["valor_decimal"])} {unit} en {a["periodo_original"]} {refs(a)}'+
        (f' y {mostrar(b["valor_decimal"])} en {b["periodo_original"]} {refs(b)}.' if len(xs)>1 else '.')]
    if len(xs)<2:return texto,[]
    if any(o.get('calculo_habilitado') is False for o in xs):return texto,[]
    for o in xs:compatibles(a,o)
    with localcontext() as ctx:
        ctx.prec=50;values=[Decimal(o['valor_decimal']) for o in xs];delta=values[-1]-values[0]
        tasa=a['magnitud']=='porcentaje';du='puntos porcentuales' if tasa else unit
        calcs=[_calculo('cambio_neto',delta,du,[a,b],'final - inicial')]
        texto.append(f'El balance entre extremos fue {"un aumento" if delta>0 else "un descenso" if delta<0 else "sin cambio neto"}'+(f' de {mostrar(abs(delta))} {du}.' if delta else '.'))
        texto[-1]+=' '+refs(a)+' '+refs(b)
        if not tasa and values[0]>0:
            rel=(values[-1]/values[0]-1)*100;calcs.append(_calculo('variacion_relativa_descriptiva',rel,'%',[a,b],'(final / inicial - 1) × 100'))
            texto[-1]+=f' La variación relativa fue {mostrar(rel)} %.'
        lo=min(xs,key=lambda o:Decimal(o['valor_decimal']));hi=max(xs,key=lambda o:Decimal(o['valor_decimal']))
        texto.append(f'Mínimo disponible: {mostrar(lo["valor_decimal"])} en {lo["periodo_original"]} {refs(lo)}; máximo: {mostrar(hi["valor_decimal"])} en {hi["periodo_original"]} {refs(hi)} (primera aparición si hay empates).')
        cambios=[];giros=[];anterior=None
        for p,q in zip(xs,xs[1:]):
            if a['frecuencia'] not in ('A','Q','M') or periodos_ausentes([p,q],p['periodo_original'],q['periodo_original'],a['frecuencia']):anterior=None;continue
            d=Decimal(q['valor_decimal'])-Decimal(p['valor_decimal']);cambios.append((d,p,q))
            signo=1 if d>0 else -1 if d<0 else 0
            if signo and anterior and signo!=anterior:giros.append(q['periodo_original'])
            if signo:anterior=signo
        for label,items,choose in [('Mayor aumento', [x for x in cambios if x[0]>0],max),('Mayor descenso',[x for x in cambios if x[0]<0],min)]:
            if items:
                d,p,q=choose(items,key=lambda x:x[0]);texto.append(f'{label} entre periodos consecutivos: {mostrar(abs(d))} {du}, de {p["periodo_original"]} a {q["periodo_original"]} {refs(p)} {refs(q)}.')
                calcs.append(_calculo('cambio_entre_periodos',d,du,[p,q],'valor_periodo - valor_periodo_anterior'))
        if giros:texto.append('Hubo inversiones en la dirección del cambio en '+', '.join(giros[:4])+(' y otros periodos' if len(giros)>4 else '')+'; no implica un cambio estructural ni una causa identificada.')
    return texto,calcs

def comparar(grupo,nombres,indicador):
    if len(grupo)<2:return [],[]
    maps=[{o['periodo_original']:o for o in xs if o['valor_decimal'] is not None} for xs in grupo]
    comunes=set.intersection(*(set(m) for m in maps))
    if not comunes:return ['No hay periodos comunes para una comparación directa.'],[]
    periodo=max(comunes);filas=[m[periodo] for m in maps]
    for o in filas[1:]:compatibles(filas[0],o,entre_territorios=True)
    if any(o.get('calculo_habilitado') is False for o in filas):return [],[]
    low=min(filas,key=lambda o:Decimal(o['valor_decimal']));high=max(filas,key=lambda o:Decimal(o['valor_decimal']))
    orden=sorted(filas,key=lambda o:-Decimal(o['valor_decimal']));tasa=high['magnitud']=='porcentaje';unidad='puntos porcentuales' if tasa else high['unidad']
    with localcontext() as ctx:
        ctx.prec=50;gap=Decimal(high['valor_decimal'])-Decimal(low['valor_decimal'])
        texto=f'Comparación de {indicador} en el último periodo común ({periodo}): '+ '; '.join(f'{nombres[o["territorio_id"]]}: {mostrar(o["valor_decimal"])} {unidad_legible(o)} [O{o["observacion_id"]}]' for o in orden)+'.'
        texto+=f' La diferencia entre {nombres[high["territorio_id"]]} y {nombres[low["territorio_id"]]} fue {mostrar(gap)} {unidad}.'
        inicio=min(comunes);balances=[];direcciones=[]
        for m in maps:
            a,b=m[inicio],m[periodo];d=Decimal(b['valor_decimal'])-Decimal(a['valor_decimal']);direcciones.append((d>0)-(d<0))
            balances.append(f'{nombres[b["territorio_id"]]}: {mostrar(d)} {unidad} [O{a["observacion_id"]}] [O{b["observacion_id"]}]')
        evolucion='Evolución neta entre '+inicio+' y '+periodo+': '+'; '.join(balances)+'.'
        if len(set(direcciones))==1:evolucion+=' Las series comparten la dirección del cambio entre extremos; esto no implica trayectorias idénticas.'
        return [texto,evolucion],[_calculo('diferencia_entre_territorios',gap,unidad,[high,low],'máximo - mínimo en el mismo periodo')]
