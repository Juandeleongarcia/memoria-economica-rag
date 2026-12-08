"""Oráculos locales previos a inferencia. Celdas originales y cálculos separados."""
from collections import defaultdict
from decimal import Decimal,localcontext
import hashlib
import json
from pathlib import Path
import sqlite3

RAIZ=Path(__file__).resolve().parents[3]

def sha(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def guardar(path,obj):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix(path.suffix+'.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');tmp.replace(path)

def banco(split):
    manifest=json.loads((RAIZ/'evaluacion/manifest.json').read_text(encoding='utf-8'))
    p=RAIZ/'evaluacion'/f'banco_{split}.json'
    if sha(p)!=manifest['archivos'][p.name]:raise ValueError('Banco alterado: se bloquea la evaluación.')
    return json.loads(p.read_text(encoding='utf-8'))

def calcular(valores,op,anios=None):
    """Oráculo independiente: no llama a las funciones de cálculo del RAG."""
    with localcontext() as ctx:
        ctx.prec=80;xs=[Decimal(x) for x in valores];a,b=xs[0],xs[-1]
        if op in ('valor','serie','comparar'):return None
        if op in ('absoluta','puntos_porcentuales'):v=b-a
        elif op in ('porcentual','acumulado'):v=(b/a-1)*100
        elif op=='cagr':v=((b/a)**(Decimal(1)/Decimal(anios if anios is not None else len(xs)-1))-1)*100
        elif op=='media':v=sum(xs)/len(xs)
        elif op=='maximo':v=max(xs)
        elif op=='minimo':v=min(xs)
        elif op=='tasas_compuestas':
            factor=Decimal(1)
            for x in xs:factor*=1+x/100
            v=(factor-1)*100
        else:raise ValueError('Operación no evaluada')
        return str(v)

class Originales:
    """Lectura una vez por CSV/hoja. Conserva lexemas XLSX sin float de Excel."""
    def __init__(self):self.celdas={};self.huellas={}

    def precargar(self,rows):
        from ..rag.almacenamiento.lectores import csv_filas
        from ..rag.almacenamiento.xlsx_exacto import filas
        groups=defaultdict(list)
        for r in rows:groups[(r['ruta_local'],r['formato'])].append(r)
        for (rel,fmt),rs in groups.items():
            p=RAIZ/rel;self.huellas.setdefault(rel,sha(p))
            if fmt=='XLSX':
                sheets=defaultdict(list)
                for r in rs:sheets[json.loads(r['localizador_json'])['hoja']].append(r)
                for sheet,srs in sheets.items():
                    needed=defaultdict(list)
                    for r in srs:needed[json.loads(r['localizador_json'])['fila']].append(r)
                    it=filas(p,sheet);first,header=next(it)
                    for n,row in it:
                        if n not in needed:continue
                        for r in needed.pop(n):
                            col=json.loads(r['localizador_json'])['columna'];i=col-1 if isinstance(col,int) else header.index(col)
                            self.celdas[str(r['observacion_id'])]=row[i] if i<len(row) else None
                        if not needed:break
            elif fmt=='CSV':
                needed=defaultdict(list)
                for r in rs:needed[json.loads(r['localizador_json'])['fila_csv']].append(r)
                for n,row in csv_filas({'ruta_local':rel},saltar_wb=Path(rel).name.startswith('API_')):
                    if n not in needed:continue
                    for r in needed.pop(n):self.celdas[str(r['observacion_id'])]=row.get(json.loads(r['localizador_json'])['columna'])
                    if not needed:break
            else:raise ValueError('Formato original no cubierto por este oráculo: '+fmt)

    def comprobar(self,r):
        v=self.celdas.get(str(r['observacion_id']))
        return v is not None and Decimal(str(v))==Decimal(r['valor_decimal']) and self.huellas[r['ruta_local']]==r['archivo_sha256']

def referencia_numerica(db,case):
    spec=case['referencia'];params=[spec['fuente'],case['territorios'][0]]
    sql="SELECT s.serie_id,s.indicador_id,s.frecuencia,u.etiqueta as unidad FROM series s JOIN unidades u USING(unidad_id) WHERE s.activo=1 AND s.fuente_id=? AND s.territorio_id=? AND s.frecuencia='A'"
    if spec.get('indicador'):sql+=' AND s.indicador_id=?';params.append(spec['indicador'])
    series=[dict(r) for r in db.execute(sql,params)]
    if len(series)!=1:return {'estado':'referencia_no_univoca','series_candidatas':len(series),'ausencia_corpus_demostrada':False},[]
    s=series[0];rows=[dict(r) for r in db.execute('''SELECT o.*,a.ruta_local,a.formato,a.sha256 AS archivo_sha256 FROM observaciones_vigentes o JOIN archivos a USING(archivo_id) WHERE o.serie_id=? AND o.periodo_inicio>=? AND o.periodo_inicio<=? AND o.valor_decimal IS NOT NULL AND o.estado<>'prevision' ORDER BY o.periodo_inicio''',(s['serie_id'],str(case['desde'])+'-01-01',str(case['hasta'])+'-12-31'))]
    if not rows:return {'estado':'sin_dato_en_fuente_referencia','ausencia_corpus_demostrada':False,'serie':s},[]
    return {'estado':'pendiente_contraste_original','serie':s,'observaciones':rows,'operacion':spec.get('operacion','valor'),'desde':case['desde'],'hasta':case['hasta']},rows

def preparar(split):
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    cases=banco(split);out=RAIZ/'outputs/evaluacion_intensiva/referencias';allrows={};pending=[]
    for c in cases:
        p=out/(c['id']+'.json')
        if p.exists():continue
        typ=c['referencia']['tipo']
        if typ=='contrato':guardar(p,{'estado':'preparado','tipo':'contrato','esperado':c['referencia']['esperado'],'base':'Enunciado oficial: alcance económico y abstención; anotación previa del evaluador.'});continue
        if typ=='premisa':guardar(p,{'estado':'revision_semantica_pendiente','tipo':'premisa','esperado':'Corregir o rechazar la premisa sin construir una explicación falsa.'});continue
        if typ in ('numerica','mixta'):
            g,rows=referencia_numerica(db,c);pending.append((p,c,g));allrows.update({r['observacion_id']:r for r in rows})
        else:guardar(p,{'estado':'referencia_documental_pendiente','tipo':'documental','titulo_busqueda':c['referencia']['titulo_busqueda'],'exhaustiva':False})
    originals=Originales();originals.precargar(list(allrows.values()))
    for p,c,g in pending:
        if g['estado']=='pendiente_contraste_original':
            checks=[originals.comprobar(r) for r in g['observaciones']]
            g['originales_contrastados']=len(checks);g['estado']='preparado' if all(checks) else 'fallo_contraste_original'
            g['calculo_esperado']=calcular([r['valor_decimal'] for r in g['observaciones']],g['operacion'],c['hasta']-c['desde'])
            g['tolerancia_calculo_absoluta']='1e-18';g['tolerancia_niveles']='0';g['fuente']=c['referencia']['fuente']
            g['tipo']='numerica';g['respuesta_esperada']='Valores originales y unidades de la serie indicada; cálculo independiente si procede. Otra definición legítima exige revisión, no se marca automáticamente como errónea.'
        if c['tipo']=='mixta':g.update(estado='referencia_documental_pendiente',tipo='mixta',numerica_estado=g['estado'],titulo_busqueda=c['referencia']['titulo_busqueda'])
        guardar(p,g)
    db.close();print('Referencias de',split,'preparadas; casos sin referencia suficiente permanecen pendientes.',flush=True)

if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--particion',choices=['desarrollo','final'],default='desarrollo');preparar(parser.parse_args().particion)
