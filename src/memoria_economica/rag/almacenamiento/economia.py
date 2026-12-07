"""Carga por lotes y ediciones atómicas. Ninguna operación de red."""
from __future__ import annotations

import json
import time
from collections import Counter
from datetime import datetime

from ..ingesta.adquisicion import ahora
from .base import registrar_archivos,transaccion
from .lectores import leer
from .tipos import canonico,decimal_original,entero_estable,identidad,periodo_original,ValorInvalido

VERSION='economia-1'
REVISIONES={'boe_millennium':2,'mpd_2023':4,'etd_2023':3,'etd_historico':2,'fred':2,'gmd':2,'banco_mundial_zip':2,'jst_r6':2}
LOTE=10000


def huella_entrada(f,etapa,config=None):
    if etapa!='datos':
        claves=('alternativa_revisada','texto_util','requiere_ocr','paginas_excluidas_revision','motor','versiones_motor')
        config={'configuracion':config,'bibliografia':{k:f.get(k) for k in ('autores','fecha_publicacion','idioma','obra_id','parte_de_obra','url_editor','matriz','eventos')},'calidad_archivos':[{k:a.get('validacion',{}).get(k) for k in claves} for a in f.get('archivos',[])]}
    return identidad(VERSION if etapa=='datos' else etapa,config,[(a['sha256'],a['ruta_local'],a['papel']) for a in f.get('archivos',[])],{k:f.get(k) for k in ['perfil','tipo','unidades','metodologia','control_calidad','nombre','url','cobertura_temporal_declarada','cobertura_geografica_declarada']})


def incidencia(db,f,h,aid,loc,clase,detalle):
    db.execute('INSERT OR IGNORE INTO incidencias_procesamiento(fuente_id,huella_entrada,archivo_id,localizador_json,clase,detalle) VALUES(?,?,?,?,?,?)',(f['id'],h,aid,canonico(loc),clase,detalle))


def cargar(db,f,fuentes,norm,ejecucion,limite_lotes=None):
    inicio=time.perf_counter();fid=f['id']
    # La fecha original de adquisición se conserva para el mismo hash. Un rebuild
    # en otro año no debe transformar una proyección antigua en dato observado.
    fecha_corte=f.get('fecha_descarga_utc') or f.get('intento_utc')
    anio_corte=int(fecha_corte[:4]) if fecha_corte else None
    deps=[fuentes[k] for k in ('gmd_variables',fid+'_meta','mpd_metadatos','jst_documentacion') if k in fuentes and (k==fid+'_meta' or k=='gmd_variables' and f.get('perfil')=='gmd' or k=='mpd_metadatos' and fid=='mpd_2023' or k=='jst_documentacion' and fid=='jst_r6')]
    h=huella_entrada(f,'datos',[[a['sha256'] for a in d.get('archivos',[])] for d in deps])
    if revision:=REVISIONES.get(f.get('perfil') or fid):h=identidad(h,'revision_adaptador',revision)
    archivos=registrar_archivos(db,f)
    previo=db.execute("SELECT * FROM procesamientos WHERE fuente_id=? AND etapa='datos' AND huella_entrada=?",(fid,h)).fetchone()
    if previo and previo['estado']=='completo':return {'id':fid,'estado':'sin_cambios','registros':previo['registros'],'segundos':round(time.perf_counter()-inicio,3)}
    eid=entero_estable('edicion',fid,h)
    with transaccion(db):
        db.execute('INSERT OR IGNORE INTO ediciones(edicion_id,fuente_id,etiqueta,extraida_utc,notas,huella_entrada) VALUES(?,?,?,?,?,?)',(eid,fid,h[:16],ahora(),f.get('metodologia',''),h))
        db.execute("INSERT INTO procesamientos(fuente_id,etapa,huella_entrada,version_procesador,estado,edicion_id,ejecucion_id,actualizado_utc) VALUES(?,'datos',?,?,'en_curso',?,?,?) ON CONFLICT(fuente_id,etapa,huella_entrada) DO UPDATE SET estado='en_curso',ejecucion_id=excluded.ejecucion_id,error_tipo=NULL",(fid,h,VERSION,eid,ejecucion,ahora()))
    cursor=previo['cursor'] if previo else 0;contados=previo['registros'] if previo else 0
    descartes=Counter(json.loads(previo['descartes_json'])) if previo else Counter();buffer=[];lotes=0;cache={};metas={};metas_ids=set()
    def vaciar(n):
        nonlocal contados,lotes
        antes=db.total_changes
        if buffer:
            buffer.sort(key=lambda r:r[0]) # Localidad de escritura de la PK, sin alterar identidades ni procedencia.
            db.executemany('''INSERT INTO observaciones(observacion_id,serie_id,edicion_id,periodo_original,periodo_inicio,periodo_fin,valor_decimal,valor_original,estado,flags_originales,archivo_id,localizador_json,identidad)
             VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(serie_id,edicion_id,periodo_original) DO NOTHING''',buffer)
        insertados=db.total_changes-antes
        if insertados<len(buffer):
            for row in buffer:
                guardado=db.execute('SELECT valor_decimal,archivo_id,localizador_json FROM observaciones WHERE serie_id=? AND edicion_id=? AND periodo_original=?',(row[1],row[2],row[3])).fetchone()
                if guardado and guardado[0]!=row[6]:raise ValueError('Duplicado natural con valores conflictivos; revisar dimensiones y método antes de activar la edición')
            descartes['duplicado_identico']+=len(buffer)-insertados
        contados+=insertados
        db.execute("UPDATE procesamientos SET cursor=?,registros=?,descartes_json=?,actualizado_utc=?,segundos=? WHERE fuente_id=? AND etapa='datos' AND huella_entrada=?",(n,contados,canonico(descartes),ahora(),time.perf_counter()-inicio,fid,h));db.commit();buffer.clear();lotes+=1
    try:
        db.execute('BEGIN IMMEDIATE');n=0
        for n,r in enumerate(leer(f,fuentes),1):
            if n<=cursor:continue
            aid=archivos[r.archivo.replace('\\','/')]
            try:
                valor,original=decimal_original(r.valor,r.locale)
                if valor is None:
                    # Se conserva el recuento de marcadores ausentes y el original completo.
                    # No materializar millones de celdas vacías de matrices wide; consulta detecta huecos.
                    descartes['marcador_ausente']+=1
                    continue
                periodo,desde,hasta,freq=periodo_original(r.periodo,r.frecuencia)
                if not 1<=int(desde[:4])<=9999:raise ValueError('Año inválido')
                if r.frecuencia not in {freq,'B','IRREGULAR'}:raise ValueError('Frecuencia nativa distinta del periodo')
                estado=r.estado
                if anio_corte and int(desde[:4])>anio_corte:estado='prevision'
                t=norm.territorio(f,r);i=norm.indicador(f,r);u=norm.unidad(f,r,t);dim=canonico(r.dimensiones)
                clave=(r.codigo,t,u,freq,r.ajuste,dim)
                sid=cache.get(clave)
                if sid is None:
                    sh=identidad(fid,*clave);sid=entero_estable('serie',sh)
                    db.execute('''INSERT INTO series(serie_id,fuente_id,codigo_original,indicador_id,territorio_id,unidad_id,frecuencia,ajuste_estacional,dimensiones_json,clave_dimensiones,metodologia,identidad) VALUES(?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT(identidad) DO UPDATE SET indicador_id=excluded.indicador_id''',(sid,fid,r.codigo,i,t,u,freq,r.ajuste,dim,identidad(r.dimensiones),f.get('metodologia',''),sh))
                    # El adaptador puede reutilizar el objeto de metadatos nativo por código.
                    anterior=metas.get(r.codigo)
                    if anterior and (anterior[0] is r.metadatos or anterior[0]==r.metadatos):mh=anterior[1]
                    else:
                        mj=canonico(r.metadatos);mh=identidad('metadatos',mj)
                        if mh not in metas_ids:
                            db.execute('INSERT OR IGNORE INTO contenidos_metadatos VALUES(?,?)',(mh,mj));metas_ids.add(mh)
                        metas[r.codigo]=(r.metadatos,mh)
                    db.execute('INSERT INTO metadatos_series(serie_id,metadatos_json,contenido_sha256) VALUES(?,?,?) ON CONFLICT(serie_id) DO UPDATE SET metadatos_json=excluded.metadatos_json,contenido_sha256=excluded.contenido_sha256',(sid,'{}',mh))
                    if len(cache)>30000:cache.clear()
                    cache[clave]=sid
                oh=identidad('observacion',sid,eid,periodo);oid=entero_estable('observacion',oh)
                flags=canonico({**r.flags,**({'frecuencia_nativa':r.frecuencia} if r.frecuencia=='B' else {})})
                buffer.append((oid,sid,eid,periodo,desde,hasta,valor,original,estado,flags,aid,canonico(r.localizador),oh))
            except (ValorInvalido,ValueError,TypeError) as e:
                descartes[type(e).__name__]+=1
                incidencia(db,f,h,aid,r.localizador,type(e).__name__,canonico({'error':str(e)[:250],'periodo_original':r.periodo,'valor_original':r.valor}))
            if n%LOTE==0:
                vaciar(n)
                if limite_lotes is not None and lotes>=limite_lotes:raise InterruptedError('Interrupción de prueba tras checkpoint')
                db.execute('BEGIN IMMEDIATE')
        vaciar(n)
        with transaccion(db):
            db.execute('UPDATE ediciones SET activo=0 WHERE fuente_id=?',(fid,));db.execute('UPDATE ediciones SET activo=1 WHERE edicion_id=?',(eid,))
            db.execute('UPDATE series SET activo=EXISTS(SELECT 1 FROM observaciones o WHERE o.serie_id=series.serie_id AND o.edicion_id=?) WHERE fuente_id=?',(eid,fid))
            db.execute('UPDATE series SET metodologia=? WHERE fuente_id=? AND activo=1',(f.get('metodologia',''),fid))
            db.execute("UPDATE procesamientos SET estado='completo',actualizado_utc=?,segundos=? WHERE fuente_id=? AND etapa='datos' AND huella_entrada=?",(ahora(),time.perf_counter()-inicio,fid,h))
        return {'id':fid,'estado':'completo','registros':contados,'descartes':dict(descartes),'segundos':round(time.perf_counter()-inicio,3)}
    except BaseException as e:
        db.rollback()
        estado_error='interrumpido' if isinstance(e,(KeyboardInterrupt,InterruptedError)) else 'error'
        with transaccion(db):db.execute("UPDATE procesamientos SET estado=?,error_tipo=?,actualizado_utc=? WHERE fuente_id=? AND etapa='datos' AND huella_entrada=?",(estado_error,type(e).__name__,ahora(),fid,h))
        # Los diccionarios no deben recordar INSERT revertidos por un fallo.
        norm.codigos.clear();norm.unidades.clear();norm.claves_unidades.clear()
        norm.territorios={k:v for k,v in norm.territorios.items() if isinstance(k,str)}
        raise
