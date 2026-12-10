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
from memoria_economica.rag.almacenamiento.economia import huella_entrada
from memoria_economica.rag.almacenamiento.normalizacion import Normalizador
from memoria_economica.rag.almacenamiento.tipos import canonico


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fase',choices=['datos','documentos','todo'],default='todo');p.add_argument('--ids',nargs='+')
    p.add_argument('--base',type=Path,default=BASE_PREDETERMINADA);p.add_argument('--reconstruir',action='store_true')
    p.add_argument('--integridad-completa',action='store_true',help='Verificar también todos los índices; siempre activo al reconstruir')
    p.add_argument('--validacion-documental',action='store_true',help='Solo --fase documentos: quick_check y FK de tablas documentales/catalogo; no releer observaciones económicas intactas')
    args=p.parse_args();ruta=args.base.resolve()
    if not ruta.is_relative_to(RAIZ/'data/processed') and not ruta.is_relative_to(RAIZ/'.cache'):p.error('Base fuera de los directorios privados autorizados')
    if args.reconstruir and (args.ids or args.fase!='todo'):p.error('Reconstruir requiere corpus completo con --fase todo')
    if args.validacion_documental and (args.fase!='documentos' or args.reconstruir or args.integridad_completa):p.error('Validación documental solo para actualización documental, sin reconstrucción ni integridad completa')
    final=ruta;ruta=ruta.with_name(ruta.stem+'.reconstruccion.sqlite3') if args.reconstruir else ruta
    if args.reconstruir and ruta.exists():print('Reanudando reconstrucción privada existente; se validará antes de sustituir la base vigente.',flush=True)
    m=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));fuentes={f['id']:f for f in m['fuentes']}
    if args.ids and any(x not in fuentes for x in args.ids):p.error('ID no registrado en el manifiesto')
    inicio=time.perf_counter();run=uuid.uuid4().hex;resultados=[];errores=[]
    with bloqueo_escritura(final):
        db=conectar(ruta);inicializar(db);registrar_catalogo(db,m);norm=Normalizador(db,m)
        db.execute("UPDATE ejecuciones_procesamiento SET estado='interrumpido',fin_utc=? WHERE estado IN ('en_curso','validando')",(ahora(),))
        db.execute("UPDATE procesamientos SET estado='interrumpido',error_tipo='InterrupcionAnterior' WHERE estado='en_curso'")
        db.execute('INSERT INTO ejecuciones_procesamiento VALUES(?,?,NULL,?,?)',(run,ahora(),'en_curso',canonico(vars(args))))
        for f in m['fuentes']:
            if args.ids and f['id'] not in args.ids:continue
            if f['estado']!='descargada':continue
            if f.get('control_calidad',{}).get('cuarentena_datos'):
                # Registrar procedencia no autoriza a interpretar ni activar sus cifras.
                registrar_archivos(db,f)
                db.execute("INSERT OR IGNORE INTO procesamientos(fuente_id,etapa,huella_entrada,version_procesador,estado,ejecucion_id,actualizado_utc,descartes_json) VALUES(?,'datos',?,'exclusion-1','excluido',?,?,?)",(f['id'],huella_entrada(f,'datos'),run,ahora(),canonico(f['control_calidad'])))
                continue
            fase='datos' if f['tipo']=='cuantitativa' else 'documentos' if f['tipo'] in {'documental','documental_metodologica'} else None
            if not fase:
                try:
                    registrar_archivos(db,f)
                    db.execute("INSERT INTO procesamientos(fuente_id,etapa,huella_entrada,version_procesador,estado,ejecucion_id,actualizado_utc) VALUES(?,'metadatos',?,'metadatos-1','completo',?,?) ON CONFLICT(fuente_id,etapa,huella_entrada) DO UPDATE SET estado='completo'",(f['id'],huella_entrada(f,'metadatos'),run,ahora()))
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
                db.execute("UPDATE procesamientos SET estado='error',error_tipo=?,actualizado_utc=? WHERE fuente_id=? AND estado='en_curso'",(type(e).__name__,ahora(),f['id']))
                if isinstance(e,(FileNotFoundError,ValueError)) and any(x in str(e) for x in ('Hash de archivo','Archivo ausente')):
                    db.execute("UPDATE recursos SET estado_descarga='alterado' WHERE fuente_id=?",(f['id'],));retirar_documentos(db,f['id'])
                r={'id':f['id'],'estado':'error','tipo':type(e).__name__,'detalle':str(e)[:300]};errores.append(r);print(canonico(r),flush=True)
        db.execute("UPDATE ejecuciones_procesamiento SET estado='validando' WHERE ejecucion_id=?",(run,))
        if args.fase!='documentos':norm.sincronizar_equivalencias(fuentes)
        metodo='integrity_check' if args.reconstruir or args.integridad_completa else 'quick_check'
        if metodo=='integrity_check':db.execute('PRAGMA cache_size=-1048576')
        etapa=metodo;inicio_validacion=time.perf_counter();ultimo_aviso=inicio_validacion
        def avance():
            nonlocal ultimo_aviso
            t=time.perf_counter()
            if t-ultimo_aviso>=20:print(canonico({'etapa':etapa,'segundos':round(t-inicio_validacion,1)}),flush=True);ultimo_aviso=t
            return 0
        db.set_progress_handler(avance,100000)
        print(canonico({'etapa':metodo,'estado':'validando'}),flush=True)
        db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        tablas=['documentos','paginas','fragmentos','fragmentos_paginas','archivos','fuentes','recursos','procesamientos','cambios_fragmentos'] if args.validacion_documental else []
        checks=[row[0] for tabla in tablas for row in db.execute("PRAGMA quick_check('"+tabla+"')")] if tablas else [row[0] for row in db.execute('PRAGMA '+metodo)]
        integridad='ok' if checks and all(x=='ok' for x in checks) else canonico(checks)
        etapa='foreign_key_check';print(canonico({'etapa':etapa,'estado':'validando'}),flush=True)
        fk=[row for tabla in tablas for row in db.execute("PRAGMA foreign_key_check('"+tabla+"')")] if tablas else list(db.execute('PRAGMA foreign_key_check'))
        db.set_progress_handler(None,0)
        db.execute('UPDATE ejecuciones_procesamiento SET fin_utc=?,estado=? WHERE ejecucion_id=?',(ahora(),'errores' if errores or integridad!='ok' or fk else 'completo',run));db.close()
        informe={'ejecucion':run,'fecha_utc':ahora(),'base':ruta.relative_to(RAIZ).as_posix(),'segundos':round(time.perf_counter()-inicio,3),'metodo_integridad':metodo,'alcance_validacion':'tablas_documentales_y_catalogo' if tablas else 'global','tablas_verificadas':tablas,'integridad':integridad,'errores_fk':len(fk),'resultados':resultados,'errores':errores}
        guardar_json(RAIZ/'data/processed/ejecuciones'/f'{run}.json',informe)
        if args.reconstruir and not errores and integridad=='ok' and not fk:
            if final.exists():
                import sqlite3
                vigente=conectar(final,solo_lectura=True);respaldo=sqlite3.connect(final.with_name(final.name+'.respaldo-'+run))
                try:vigente.backup(respaldo)
                finally:respaldo.close();vigente.close()
            ruta.replace(final)
        print(canonico({k:v for k,v in informe.items() if k not in {'resultados','errores'}}))
    return 1 if errores or integridad!='ok' or fk else 0


if __name__=='__main__':sys.exit(main())
