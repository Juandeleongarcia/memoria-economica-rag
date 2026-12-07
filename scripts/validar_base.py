"""Validación medida de SQLite y cotejo de celdas contra los originales locales."""
from __future__ import annotations

import csv
import hashlib
import json
import statistics
import time
from collections import Counter
from collections import defaultdict
import unicodedata
from decimal import Decimal
from pathlib import Path

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,guardar_json,huella
from memoria_economica.rag.almacenamiento.base import conectar,BASE_PREDETERMINADA
from memoria_economica.rag.almacenamiento.fragmentacion import Fragmentador
from memoria_economica.rag.almacenamiento.lectores import objeto,csv_filas
from memoria_economica.rag.almacenamiento.tipos import decimal_original
from memoria_economica.rag.almacenamiento.xlsx_exacto import filas


def celda_original(r,f):
    p=RAIZ/r['ruta_local'];loc=json.loads(r['localizador_json']);formato=r['formato']
    if formato=='CSV':
        for n,row in csv_filas({'ruta_local':r['ruta_local']},';' if f.get('perfil')=='wid' or f['id']=='ine_paro' else ',',f.get('perfil')=='banco_mundial_zip'):
            if n==loc['fila_csv']:return row[loc['columna']]
        raise ValueError('Fila CSV no encontrada')
    if formato=='JSON':
        o=objeto({'ruta_local':r['ruta_local']})
        if 'puntero_json' in loc:
            for k in loc['puntero_json'].strip('/').split('/'):o=o[k.replace('~1','/').replace('~0','~')]
            return o
        v=o['value'];return v.get(str(loc['offset_json_stat'])) if isinstance(v,dict) else v[loc['offset_json_stat']]
    if formato=='XLSX':
        it=filas(p,loc['hoja']);primera,cab=next(it);col=loc['columna'];i=int(col)-1 if isinstance(col,int) else cab.index(col)
        for n,row in it:
            if n==loc['fila']:return row[i] if i<len(row) else None
        if primera==loc['fila']:return cab[i]
        raise ValueError('Fila XLSX no encontrada')
    if formato=='XLS':
        import xlrd
        b=xlrd.open_workbook(p,on_demand=True)
        try:
            v=b.sheet_by_name(loc['hoja']).cell_value(loc['fila']-1,loc['columna']-1)
            return repr(v) if isinstance(v,float) else v
        finally:b.release_resources()
    if formato=='DTA':
        import pandas as pd
        with pd.read_stata(p,convert_categoricals=False,iterator=True) as lector:
            frame=lector.read(nrows=loc['fila_stata']);v=frame.iloc[-1][loc['variable']]
            return repr(float(v)) if isinstance(v,(float,__import__('numpy').floating)) else v
    raise ValueError('Formato sin cotejo implementado')


def validar(ruta=BASE_PREDETERMINADA):
    inicio=time.perf_counter();db=conectar(ruta,solo_lectura=True);m=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));fs={f['id']:f for f in m['fuentes']};fallos=[];chequeos={};tiempos={}
    db.execute('PRAGMA cache_size=-1048576') # 1 GiB acotado solo para la auditoría exhaustiva de índices.
    etapa='inicio';ultimo_aviso=time.perf_counter()
    def avance():
        nonlocal ultimo_aviso
        t=time.perf_counter()
        if t-ultimo_aviso>=20:print('validando',etapa,round(t-inicio,1),'s',flush=True);ultimo_aviso=t
        return 0
    db.set_progress_handler(avance,100000)
    consultas={
      'integridad':"PRAGMA integrity_check",
      'claves_foraneas':"PRAGMA foreign_key_check",
      'duplicados_observaciones':"SELECT serie_id,edicion_id,periodo_original,COUNT(*) n FROM observaciones GROUP BY serie_id,edicion_id,periodo_original HAVING n>1 LIMIT 10",
      'procedencia_incompatible':"SELECT o.observacion_id FROM observaciones o JOIN series s USING(serie_id) JOIN ediciones e USING(edicion_id) WHERE s.fuente_id<>e.fuente_id OR NOT EXISTS(SELECT 1 FROM archivos_procedencias p WHERE p.archivo_id=o.archivo_id AND p.fuente_id=s.fuente_id) LIMIT 10",
      'periodos_invalidos':"SELECT observacion_id FROM observaciones WHERE periodo_fin<periodo_inicio OR length(periodo_inicio)<>10 OR date(periodo_inicio) IS NULL OR date(periodo_fin) IS NULL LIMIT 10",
      'frecuencias_invalidas':"SELECT o.observacion_id FROM observaciones_vigentes o JOIN series s USING(serie_id) WHERE (s.frecuencia='A' AND (substr(o.periodo_inicio,6)<>'01-01' OR substr(o.periodo_fin,6)<>'12-31')) OR (s.frecuencia='D' AND o.periodo_inicio<>o.periodo_fin) OR (s.frecuencia='M' AND substr(o.periodo_inicio,9)<>'01') OR (s.frecuencia='Q' AND substr(o.periodo_inicio,6) NOT IN ('01-01','04-01','07-01','10-01')) LIMIT 10",
      'futuros_no_marcados_prevision':"SELECT observacion_id FROM observaciones_vigentes WHERE CAST(substr(periodo_inicio,1,4) AS INTEGER)>CAST(strftime('%Y','now') AS INTEGER) AND estado<>'prevision' LIMIT 10",
      'cuarentena_integrada':"SELECT o.observacion_id FROM observaciones_vigentes o JOIN series s USING(serie_id) JOIN recursos r USING(fuente_id) WHERE r.estado_descarga<>'descargada' LIMIT 10",
      'fragmentos_sin_pagina':"SELECT f.fragmento_id FROM fragmentos_vigentes f WHERE NOT EXISTS(SELECT 1 FROM fragmentos_paginas p WHERE p.fragmento_id=f.fragmento_id) LIMIT 10",
      'fragmentos_fuera_limite':"SELECT fragmento_id FROM fragmentos_vigentes WHERE tokens>448 OR tokens<=0 LIMIT 10",
      'ocr_numerico_validado_indebidamente':"SELECT pagina_id FROM paginas WHERE cuantitativo_validado<>0 LIMIT 10",
      'documentos_sin_fuente':"SELECT documento_id FROM documentos WHERE fuente_id IS NULL LIMIT 10",
      'mapeos_vectoriales_invalidos':"SELECT fv.faiss_id FROM fragmentos_vectores fv LEFT JOIN fragmentos f USING(fragmento_id) LEFT JOIN indices_vectoriales i USING(indice_id) WHERE f.fragmento_id IS NULL OR i.indice_id IS NULL OR fv.faiss_id<>fv.fragmento_id LIMIT 10",
      'ediciones_incompletas_activas':"SELECT p.fuente_id,p.estado FROM procesamientos p JOIN ediciones e USING(edicion_id) WHERE p.estado<>'completo' AND e.activo=1 LIMIT 10",
      'referencias_fuera_pagina':"SELECT fp.fragmento_id FROM fragmentos_paginas fp JOIN paginas p USING(pagina_id) JOIN fragmentos f USING(fragmento_id) WHERE f.documento_id<>p.documento_id OR fp.inicio_en_pagina<0 OR fp.fin_en_pagina>length(p.texto_limpio) OR fp.fin_en_pagina<=fp.inicio_en_pagina LIMIT 10",
    }
    for nombre,sql in consultas.items():
        etapa=nombre
        t=time.perf_counter();rows=[tuple(r) for r in db.execute(sql)];ok=rows==[('ok',)] if nombre=='integridad' else not rows;chequeos[nombre]={'correcto':ok,'resultados':rows};tiempos[nombre]=round(time.perf_counter()-t,3)
        if not ok:fallos.append(nombre)
        print(nombre,ok,tiempos[nombre],flush=True)
    # Extremos por perfil, además de muestras españolas y de precisión extensa.
    seleccion=[];perfiles=set()
    etapa='muestras_originales'
    for fid,perfil in db.execute("SELECT DISTINCT s.fuente_id,json_extract(r.metadatos_json,'$.perfil') FROM series s JOIN recursos r USING(fuente_id) WHERE s.activo=1 ORDER BY s.fuente_id"):
        grupo=perfil or fid
        if grupo in perfiles:continue
        perfiles.add(grupo)
        for orden in ('ASC','DESC'):
            row=db.execute(f'''SELECT o.*,s.fuente_id,a.ruta_local,a.formato FROM observaciones_vigentes o JOIN series s USING(serie_id) JOIN archivos a USING(archivo_id) WHERE s.fuente_id=? ORDER BY o.periodo_inicio {orden},o.observacion_id LIMIT 1''',(fid,)).fetchone()
            if row:seleccion.append(dict(row))
    for sql in ["s.territorio_id='ESP' AND o.periodo_inicio>='1900-01-01' AND o.periodo_inicio<'1960-01-01'", "length(o.valor_original)>24"]:
        seleccion.extend(dict(r) for r in db.execute(f'''SELECT o.*,s.fuente_id,a.ruta_local,a.formato FROM observaciones_vigentes o JOIN series s USING(serie_id) JOIN archivos a USING(archivo_id) WHERE {sql} ORDER BY o.observacion_id LIMIT 4'''))
    seleccion=list({r['observacion_id']:r for r in seleccion}.values())
    muestras=[]
    for r in seleccion:
        f=fs[r['fuente_id']]
        try:
            v=celda_original(r,f);decimal,_=decimal_original(v,'es' if f['id']=='ine_paro' else 'en');ok=decimal is not None and Decimal(decimal)==Decimal(r['valor_decimal'])
            resultado={'observacion_id':r['observacion_id'],'fuente_id':r['fuente_id'],'periodo':r['periodo_original'],'formato':r['formato'],'localizador':json.loads(r['localizador_json']),'correcto':ok,'comparacion':'Decimal exacto; sin tolerancia'}
        except Exception as e:resultado={'observacion_id':r['observacion_id'],'fuente_id':r['fuente_id'],'correcto':False,'error_tipo':type(e).__name__}
        muestras.append(resultado)
    if not all(r['correcto'] for r in muestras):fallos.append('contraste_originales')
    # Recuento exhaustivo, sin truncación, y deduplicación del input E5 por obra.
    frag=Fragmentador();ids=set();entradas=set();duplicados=[];errores_fragmentos=[]
    for r in db.execute('SELECT fragmento_id,documento_id,texto,tokens,sha256_texto,metadatos_json FROM fragmentos_vigentes'):
        cid=r['fragmento_id'];ids.add(cid);entrada=json.loads(r['metadatos_json'])['entrada_e5'];clave=(r['documento_id'],hashlib.sha256(entrada.encode()).digest())
        if clave in entradas:duplicados.append(cid)
        entradas.add(clave)
        if frag.contar(entrada)!=r['tokens'] or hashlib.sha256(r['texto'].encode()).hexdigest()!=r['sha256_texto'] or not entrada.endswith(r['texto']):errores_fragmentos.append(cid)
        if len(ids)%10000==0:print('fragmentos_recotejados',len(ids),flush=True)
    if duplicados:fallos.append('inputs_e5_duplicados_por_documento')
    if errores_fragmentos:fallos.append('huellas_tokens_fragmentos')
    # Unión de offsets por página útil: no omitir letras/cifras entre fragmentos.
    huecos_paginas=[];paginas_cotejadas=0
    for d in db.execute('SELECT documento_id,fuente_id FROM documentos WHERE activo=1').fetchall():
        refs=defaultdict(list)
        for r in db.execute('''SELECT fp.pagina_id,fp.inicio_en_pagina,fp.fin_en_pagina FROM fragmentos_paginas fp JOIN fragmentos f USING(fragmento_id) WHERE f.documento_id=? AND f.activo=1''',(d['documento_id'],)):refs[r[0]].append((r[1],r[2]))
        for p in db.execute("SELECT pagina_id,numero,texto_limpio FROM paginas WHERE documento_id=? AND estado='util'",(d['documento_id'],)):
            texto=p['texto_limpio'];cursor=0;huecos=[];paginas_cotejadas+=1
            for a,b in sorted(refs[p['pagina_id']]):
                if a>cursor:huecos.append(texto[cursor:a])
                cursor=max(cursor,b)
            huecos.append(texto[cursor:]);n=sum(not c.isspace() and not unicodedata.category(c).startswith('C') for s in huecos for c in s)
            if n:huecos_paginas.append({'fuente_id':d['fuente_id'],'pagina':p['numero'],'caracteres_sin_referencia':n})
    if huecos_paginas:fallos.append('texto_util_sin_fragmentar')
    print('cobertura_paginas_utiles',paginas_cotejadas,'huecos',len(huecos_paginas),flush=True)
    originales={a['ruta_local']:a for f in m['fuentes'] if f['estado']=='descargada' for a in f.get('archivos',[])};errores_archivos=[]
    for path,a in originales.items():
        p=RAIZ/path
        if not p.is_file() or huella(p)!=a['sha256']:errores_archivos.append(path)
    if errores_archivos:fallos.append('hashes_originales')
    raw={p.relative_to(RAIZ).as_posix() for p in (RAIZ/'data/raw').rglob('*') if p.is_file() and p.name!='.gitkeep'}
    informe={'fecha_utc':ahora(),'base':str(Path(ruta).relative_to(RAIZ)),'correcto':not fallos,'fallos':fallos,'chequeos':chequeos,'segundos_comprobaciones':tiempos,'muestras_celdas':muestras,'fragmentos_recotejados':len(ids),'errores_fragmentos':errores_fragmentos,'inputs_e5_duplicados':duplicados,'archivos_hash_verificados':len(originales),'errores_archivos':errores_archivos,'raw_no_registrados_en_manifiesto_actual':sorted(raw-set(originales)),'segundos_total':round(time.perf_counter()-inicio,3),'limite':'Las muestras tabulares no equivalen a revisión humana de todas las celdas y tablas; los tokens y hashes se comprueban en todos los fragmentos. Las cifras PDF/OCR siguen sin validación cuantitativa.'}
    informe['paginas_utiles_cotejadas_por_offsets']=paginas_cotejadas;informe['huecos_texto_util']=huecos_paginas
    guardar_json(RAIZ/'docs/validacion_sqlite.json',informe);db.close();print('VALIDACIÓN',informe['correcto'],informe['segundos_total']);return informe


if __name__=='__main__':raise SystemExit(0 if validar()['correcto'] else 1)
