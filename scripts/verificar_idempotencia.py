"""Repite la actualización real y compara IDs y mutaciones de evidencia, sin red."""
import hashlib
import json
import re
import runpy
import sqlite3
import sys
import time
from collections import Counter
from unittest.mock import patch

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,guardar_json
from memoria_economica.rag.almacenamiento.base import conectar,bloqueo_escritura,BASE_PREDETERMINADA

TABLAS={'observaciones':'observacion_id','series':'serie_id','documentos':'documento_id','paginas':'pagina_id','fragmentos':'fragmento_id','cambios_fragmentos':'cambio_id'}
EVIDENCIA={'observaciones','documentos','paginas','fragmentos','cambios_fragmentos'}


def snapshot():
    db=conectar(solo_lectura=True);resultado={}
    for tabla,col in TABLAS.items():
        h=hashlib.sha256();n=0
        for r in db.execute(f'SELECT {col} FROM {tabla} ORDER BY {col}'):
            h.update(int(r[0]).to_bytes(8,'big'));n+=1
        resultado[tabla]={'filas':n,'sha256_ids_ordenados':h.hexdigest()}
    db.close();return resultado


def main():
    try:
        with bloqueo_escritura(BASE_PREDETERMINADA):pass
    except OSError:
        print('Hay una actualización/validación activa. Repetir la auditoría cuando termine.');return 2
    inicio=time.perf_counter();antes=snapshot();mutaciones=Counter()
    patron=re.compile(r'^\s*(?:INSERT(?: OR \w+)? INTO|UPDATE|DELETE FROM)\s+(\w+)',re.I)
    class ConexionAuditada(sqlite3.Connection):
        def observar(self,sql,cur):
            m=patron.match(sql)
            if m and m[1].lower() in EVIDENCIA and cur.rowcount>0:mutaciones[m[1].lower()]+=cur.rowcount
            return cur
        def execute(self,sql,parameters=(),/):return self.observar(sql,super().execute(sql,parameters))
        def executemany(self,sql,parameters,/):return self.observar(sql,super().executemany(sql,parameters))
    conectar_original=sqlite3.connect
    def auditada(*args,**kwargs):kwargs['factory']=ConexionAuditada;return conectar_original(*args,**kwargs)
    argv=sys.argv[:];codigo=0
    try:
        sys.argv=['scripts/procesar_corpus.py']
        with patch('sqlite3.connect',auditada):
            try:runpy.run_path(str(RAIZ/'scripts/procesar_corpus.py'),run_name='__main__')
            except SystemExit as e:codigo=e.code or 0
    finally:sys.argv=argv
    despues=snapshot();correcto=codigo==0 and antes==despues and not mutaciones
    informe={'fecha_utc':ahora(),'correcto':correcto,'codigo_procesamiento':codigo,'antes':antes,'despues':despues,'filas_evidencia_mutadas':dict(mutaciones),'segundos':round(time.perf_counter()-inicio,3),'alcance':'Base real sin cambios de entradas; hashes de todos los IDs ordenados y filas afectadas por escrituras de evidencia. No se registran sentencias ni valores privados.'}
    guardar_json(RAIZ/'docs/idempotencia_sqlite.json',informe);print(json.dumps(informe,ensure_ascii=False,indent=2));return 0 if correcto else 1


if __name__=='__main__':raise SystemExit(main())
