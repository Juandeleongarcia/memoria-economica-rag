"""Actualizar SQLite desde el manifiesto local, sin red ni LLM."""
from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,guardar_json
from memoria_economica.rag.almacenamiento.base import BASE_PREDETERMINADA,bloqueo_escritura,conectar,inicializar,registrar_catalogo,registrar_archivos,retirar_documentos
from memoria_economica.rag.almacenamiento.economia import cargar
from memoria_economica.rag.almacenamiento.normalizacion import Normalizador
from memoria_economica.rag.almacenamiento.tipos import canonico


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fase',choices=['datos','documentos','todo'],default='todo');p.add_argument('--ids',nargs='+')
    p.add_argument('--base',type=Path,default=BASE_PREDETERMINADA);p.add_argument('--reconstruir',action='store_true')
    args=p.parse_args();ruta=args.base.resolve()
    if not ruta.is_relative_to(RAIZ/'data/processed') and not ruta.is_relative_to(RAIZ/'.cache'):p.error('Base fuera de los directorios privados autorizados')
    if args.reconstruir and args.ids:p.error('Reconstruir requiere corpus completo')
    final=ruta;ruta=ruta.with_name(ruta.stem+'.reconstruccion.sqlite3') if args.reconstruir else ruta
    if args.reconstruir and ruta.exists():p.error('Ya existe una reconstrucción: revisarla o reanudarla con --base antes de sustituirla')
    m=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));fuentes={f['id']:f for f in m['fuentes']}
    if args.ids and any(x not in fuentes for x in args.ids):p.error('ID no registrado en el manifiesto')
    inicio=time.perf_counter();run=uuid.uuid4().hex;resultados=[];errores=[]
    with bloqueo_escritura(final):
        db=conectar(ruta);inicializar(db);registrar_catalogo(db,m);norm=Normalizador(db,m)
        db.execute('INSERT INTO ejecuciones_procesamiento VALUES(?,?,NULL,?,?)',(run,ahora(),'en_curso',canonico(vars(args))))
        for f in m['fuentes']:
            if args.ids and f['id'] not in args.ids:continue
            if f['estado']!='descargada' or f.get('control_calidad',{}).get('cuarentena_datos'):continue
            fase='datos' if f['tipo']=='cuantitativa' else 'documentos' if f['tipo'] in {'documental','documental_metodologica'} else None
            if not fase:
                try:registrar_archivos(db,f)
                except Exception as e:errores.append({'id':f['id'],'estado':'error_metadatos','tipo':type(e).__name__})
                continue
            if args.fase not in {'todo',fase}:continue
            try:
                if fase=='datos':r=cargar(db,f,fuentes,norm,run)
                else:
                    from memoria_economica.rag.almacenamiento.documentos import procesar
                    r=procesar(db,f,run)
                resultados.append(r);print(canonico(r),flush=True)
            except (KeyboardInterrupt,SystemExit):raise
            except Exception as e:
                db.rollback()
                if isinstance(e,(FileNotFoundError,ValueError)) and any(x in str(e) for x in ('Hash de archivo','Archivo ausente')):
                    db.execute("UPDATE recursos SET estado_descarga='alterado' WHERE fuente_id=?",(f['id'],));retirar_documentos(db,f['id'])
                r={'id':f['id'],'estado':'error','tipo':type(e).__name__,'detalle':str(e)[:300]};errores.append(r);print(canonico(r),flush=True)
        db.execute('UPDATE ejecuciones_procesamiento SET fin_utc=?,estado=? WHERE ejecucion_id=?',(ahora(),'errores' if errores else 'completo',run))
        db.execute('PRAGMA wal_checkpoint(TRUNCATE)');integridad=db.execute('PRAGMA integrity_check').fetchone()[0];fk=list(db.execute('PRAGMA foreign_key_check'));db.close()
        informe={'ejecucion':run,'fecha_utc':ahora(),'base':ruta.relative_to(RAIZ).as_posix(),'segundos':round(time.perf_counter()-inicio,3),'integridad':integridad,'errores_fk':len(fk),'resultados':resultados,'errores':errores}
        guardar_json(RAIZ/'data/processed/ejecuciones'/f'{run}.json',informe)
        if args.reconstruir and not errores and integridad=='ok' and not fk:
            if final.exists():final.replace(final.with_name(final.name+'.respaldo-'+run))
            ruta.replace(final)
        print(canonico({k:v for k,v in informe.items() if k not in {'resultados','errores'}}))
    return 1 if errores or integridad!='ok' or fk else 0


if __name__=='__main__':sys.exit(main())
