"""SQLite local, migraciones y catálogo de procedencia. No importa cliente LLM."""
from __future__ import annotations

import contextlib
import json
import sqlite3
import shutil
import uuid
from pathlib import Path

from ..ingesta.adquisicion import RAIZ, ahora, huella
from .tipos import canonico, entero_estable

BASE_PREDETERMINADA=RAIZ/'data/processed/memoria_economica.sqlite3'


def conectar(ruta: Path = BASE_PREDETERMINADA,solo_lectura: bool = False):
    ruta=Path(ruta).resolve()
    if solo_lectura:
        db=sqlite3.connect(ruta.as_uri()+'?mode=ro',uri=True,isolation_level=None)
        db.execute('PRAGMA query_only=ON')
    else:
        ruta.parent.mkdir(parents=True,exist_ok=True)
        db=sqlite3.connect(ruta,isolation_level=None)
        db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=NORMAL')
    db.row_factory=sqlite3.Row
    db.execute('PRAGMA foreign_keys=ON');db.execute('PRAGMA busy_timeout=10000')
    db.execute('PRAGMA cache_size=-262144');db.execute('PRAGMA temp_store=FILE')
    return db


def inicializar(db):
    version=db.execute('PRAGMA user_version').fetchone()[0]
    if version==0:
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='fuentes'").fetchone():
            raise ValueError('Base sin versión ya poblada: usar reconstrucción controlada')
        base=(RAIZ/'config/esquema_sqlite.sql').read_text(encoding='utf-8')
        migracion=(RAIZ/'config/migraciones/002_procesamiento.sql').read_text(encoding='utf-8')
        db.executescript('BEGIN IMMEDIATE;\n'+base+'\n'+migracion+'\nCOMMIT;')
        version=2
    if version==2:
        migracion=(RAIZ/'config/migraciones/003_metadatos_series.sql').read_text(encoding='utf-8')
        db.executescript('BEGIN IMMEDIATE;\n'+migracion+'\nCOMMIT;')
        version=3
    if version==3:
        migracion=(RAIZ/'config/migraciones/004_metadatos_compartidos.sql').read_text(encoding='utf-8')
        db.executescript('BEGIN IMMEDIATE;\n'+migracion+'\nCOMMIT;')
        version=4
    if version==4:
        migracion=(RAIZ/'config/migraciones/005_indices.sql').read_text(encoding='utf-8')
        db.executescript('BEGIN IMMEDIATE;\n'+migracion+'\nCOMMIT;')
    elif version!=5:raise ValueError('Versión SQLite del proyecto no soportada')


@contextlib.contextmanager
def transaccion(db):
    db.execute('BEGIN IMMEDIATE')
    try:yield db;db.commit()
    except BaseException:db.rollback();raise


@contextlib.contextmanager
def bloqueo_escritura(ruta):
    """El SO libera el bloqueo también tras interrupciones; no hay lock obsoleto."""
    p=Path(str(ruta)+'.lock');p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('a+b') as f:
        if f.tell()==0:f.write(b'0');f.flush()
        f.seek(0)
        import os
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            try:yield
            finally:f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(f,fcntl.LOCK_EX|fcntl.LOCK_NB)
            try:yield
            finally:fcntl.flock(f,fcntl.LOCK_UN)


def registrar_catalogo(db,manifiesto):
    presentes={f['id'] for f in manifiesto['fuentes']}
    with transaccion(db):
        for r in db.execute('SELECT fuente_id FROM recursos').fetchall():
            if r[0] not in presentes:
                db.execute('UPDATE recursos SET presente=0 WHERE fuente_id=?',(r[0],))
                retirar_documentos(db,r[0])
        for f in manifiesto['fuentes']:
            licencia=f.get('licencia',{})
            db.execute('''INSERT INTO fuentes(fuente_id,institucion,nombre,url_original,licencia,url_licencia,condiciones_reutilizacion,redistribucion_revisada)
                VALUES(?,?,?,?,?,?,?,0) ON CONFLICT(fuente_id) DO UPDATE SET institucion=excluded.institucion,nombre=excluded.nombre,url_original=excluded.url_original,licencia=excluded.licencia,url_licencia=excluded.url_licencia,condiciones_reutilizacion=excluded.condiciones_reutilizacion''',
                (f['id'],f['institucion'],f['nombre'],f['url'],licencia.get('nombre',f['licencia_id']),licencia.get('url','No suministrada'),licencia.get('condiciones','No redistribuir')))
            estado='cuarentena' if f.get('control_calidad',{}).get('cuarentena_datos') else f['estado']
            db.execute('INSERT INTO recursos VALUES(?,?,1,?) ON CONFLICT(fuente_id) DO UPDATE SET estado_descarga=excluded.estado_descarga,presente=1,metadatos_json=excluded.metadatos_json',(f['id'],estado,canonico(f)))
            if estado!='descargada':retirar_documentos(db,f['id'])


def retirar_documentos(db,fuente_id):
    for r in db.execute('SELECT f.fragmento_id,f.sha256_texto,f.configuracion_fragmentador FROM fragmentos f JOIN documentos d USING(documento_id) WHERE d.fuente_id=? AND f.activo=1',(fuente_id,)).fetchall():
        db.execute('INSERT INTO cambios_fragmentos(fragmento_id,operacion,sha256_texto,configuracion_fragmentador,fecha_utc) VALUES(?,?,?,?,?)',(r[0],'baja',r[1],r[2],ahora()))
    db.execute('UPDATE fragmentos SET activo=0 WHERE activo=1 AND documento_id IN (SELECT documento_id FROM documentos WHERE fuente_id=?)',(fuente_id,))
    db.execute('UPDATE documentos SET activo=0 WHERE fuente_id=? AND activo=1',(fuente_id,))


def registrar_archivos(db,fuente,verificar=True):
    salida={}
    with transaccion(db):
        db.execute('UPDATE archivos_procedencias SET activo=0 WHERE fuente_id=?',(fuente['id'],))
        pendientes=[]
        for a in fuente.get('archivos',[]):
            p=(RAIZ/a['ruta_local']).resolve()
            if not p.is_relative_to(RAIZ/'data') or not p.is_file():raise ValueError('Archivo ausente o externo al corpus')
            if verificar and huella(p)!=a['sha256']:raise ValueError('Hash de archivo distinto del manifiesto')
            registrado=p
            if p.is_relative_to(RAIZ/'data/processed'):
                # Los TXT/JSON derivados pueden reutilizar su nombre en una edición
                # posterior. Su evidencia debe seguir apuntando a bytes inmutables.
                registrado=RAIZ/'data/processed/archivos'/a['sha256'][:16]/p.name
                registrado.parent.mkdir(parents=True,exist_ok=True)
                if not registrado.exists():
                    temporal=registrado.with_suffix(registrado.suffix+'.tmp-'+uuid.uuid4().hex)
                    shutil.copyfile(p,temporal)
                    if huella(temporal)!=a['sha256']:raise ValueError('Hash de archivo cambió durante la copia de procedencia')
                    temporal.replace(registrado)
                elif huella(registrado)!=a['sha256']:raise ValueError('Hash de archivo inmutable alterado')
            ruta_registrada=registrado.relative_to(RAIZ).as_posix()
            existente=db.execute('SELECT archivo_id FROM archivos WHERE sha256=?',(a['sha256'],)).fetchone()
            aid=existente[0] if existente else entero_estable('archivo',a['sha256'])
            if not existente:
                papel='original' if a['papel']=='original_descargado' else 'extraido' if a['papel']=='miembro_original_extraido' else 'transformado'
                db.execute('''INSERT INTO archivos(archivo_id,fuente_id,sha256,ruta_local,formato,bytes,descargado_utc,url_descarga,url_resuelta,papel,metadatos_json)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?)''',(aid,fuente['id'],a['sha256'],ruta_registrada,a['formato'],a['bytes'],fuente.get('fecha_descarga_utc',fuente.get('intento_utc',ahora())),fuente['url'],fuente.get('url_resuelta'),papel,canonico(a)))
            elif registrado!=p:
                db.execute('UPDATE archivos SET ruta_local=? WHERE archivo_id=?',(ruta_registrada,aid))
            db.execute('INSERT INTO archivos_procedencias VALUES(?,?,?,?,?,1) ON CONFLICT(fuente_id,ruta_original,sha256) DO UPDATE SET activo=1',(fuente['id'],aid,a['ruta_local'],a['sha256'],a['papel']))
            salida[a['ruta_local'].replace('\\','/')]=aid
            if a.get('derivado_de_sha256'):pendientes.append((aid,a['derivado_de_sha256']))
        for aid,padre in pendientes:
            db.execute('UPDATE archivos SET padre_archivo_id=(SELECT archivo_id FROM archivos WHERE sha256=?) WHERE archivo_id=?',(padre,aid))
    return salida
