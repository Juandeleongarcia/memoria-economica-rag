"""Contraste de celdas y páginas originales, reutilizando la auditoría documental."""
import hashlib
import json
import sqlite3
from decimal import Decimal
from pypdf import PdfReader
import xlrd
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.almacenamiento.lectores import csv_filas
from memoria_economica.rag.almacenamiento.xlsx_exacto import hojas,filas
from memoria_economica.rag.almacenamiento.tipos import decimal_original

def main():
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    result={'generaciones':0,'fuentes':[],'pdf_paginas':[]}
    for fid,fmt,aid in [('wb_si_pov_gini','CSV',10577725772421162),('mpd_2023','XLSX',944018947253773793),('bde_money_spain_anexo','XLS',2351746559591570482)]:
        a=dict(db.execute('SELECT * FROM archivos WHERE archivo_id=?',(aid,)).fetchone());path=RAIZ/a['ruta_local']
        with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
        report={'fuente_id':fid,'formato':fmt,'sha256_coincide_registro':actual==a['sha256'],'celdas':[]}
        book=None
        if fmt=='XLSX':report['hojas_originales']=hojas(path);targets=['Full data','Regional data']
        elif fmt=='XLS':book=xlrd.open_workbook(path,on_demand=True);report['hojas_originales']=book.sheet_names();targets=book.sheet_names()
        else:targets=[None]
        for sheet in targets:
            sql='SELECT o.* FROM series s JOIN observaciones o USING(serie_id) WHERE s.fuente_id=? AND o.archivo_id=? AND o.valor_decimal IS NOT NULL'
            params=[fid,aid]
            if sheet:sql+=" AND json_extract(o.localizador_json,'$.hoja')=?";params.append(sheet)
            observations=list(db.execute(sql+' LIMIT 3',params))
            if sheet:report.setdefault('hojas_de_datos_con_observaciones',[]).append({'hoja':sheet,'hay_datos':bool(observations)})
            for o in observations:
                loc=json.loads(o['localizador_json'])
                if fmt=='CSV':
                    native=next(r[loc['columna']] for n,r in csv_filas(a,saltar_wb=True) if n==loc['fila_csv'])
                    year=loc['columna']
                elif fmt=='XLSX':
                    iterator=filas(path,loc['hoja']);_,header=next(iterator)
                    cell=next(r for n,r in iterator if n==loc['fila'])
                    column=header.index(loc['columna']) if isinstance(loc['columna'],str) else loc['columna']-1
                    native=cell[column];year=cell[header.index('year')] if 'year' in header else cell[0]
                else:
                    h=book.sheet_by_name(loc['hoja']);value=h.cell_value(loc['fila']-1,loc['columna']-1);native=repr(value) if isinstance(value,float) else str(value)
                    ycol=next(c for n in range(min(15,h.nrows)) for c,v in enumerate(h.row_values(n)) if str(v).strip().lower()=='years')
                    year=str(int(h.cell_value(loc['fila']-1,ycol)))
                converted,_=decimal_original(native)
                report['celdas'].append({'localizador':loc,'valor_archivo':str(native),'valor_sqlite':o['valor_decimal'],
                    'decimal_coincide':Decimal(converted)==Decimal(o['valor_decimal']),'fecha_coincide':str(year)==o['periodo_original']})
        if book:book.release_resources()
        if fmt=='XLSX':report['otras_hojas']='No se convierten indiscriminadamente en series; hojas de notas/fuentes se conservan en el original y la metodología se referencia. No se garantiza que su prosa sea recuperable por FAISS.'
        if fmt=='XLS':report['criterio_hojas']='El adaptador recorre todas las hojas con cabecera Years; las hojas sin rejilla anual no son series. Se preservan en el original.'
        result['fuentes'].append(report)
    previous=json.loads((RAIZ/'docs/entrega/auditoria_preprocesamiento.json').read_text(encoding='utf-8'))
    for item in previous['pdf']:
        did=item['documento_id'];path=RAIZ/db.execute('SELECT a.ruta_local FROM documentos d JOIN archivos a USING(archivo_id) WHERE documento_id=?',(did,)).fetchone()[0]
        native=len(PdfReader(path).pages);stored=db.execute('SELECT count(*) FROM paginas WHERE documento_id=?',(did,)).fetchone()[0]
        result['pdf_paginas'].append({'documento_id':did,'paginas_original':native,'paginas_sqlite':stored,'coinciden':native==stored})
    result['html_xml']='Reutilizada verificación de tres originales y sus hashes canónicos de auditoria_preprocesamiento.json; no se repite extracción.'
    result['limitacion']='Muestra de celdas/fechas y tres documentos PDF; no certificación celda a celda de 10,7 millones de observaciones. Las tablas PDF permanecen texto sin promesa de interpretación numérica fiable. No toda hoja narrativa de Excel entra en JSONL/FAISS.'
    db.close();out=RAIZ/'docs/entrega/contraste_originales.json';out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))
    assert all(c['decimal_coincide'] and c['fecha_coincide'] for f in result['fuentes'] for c in f['celdas'])
    assert all(f['sha256_coincide_registro'] for f in result['fuentes'])
    assert all(p['coinciden'] for p in result['pdf_paginas'])

if __name__=='__main__':main()
