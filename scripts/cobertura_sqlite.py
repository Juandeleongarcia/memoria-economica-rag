"""Métricas de lo incorporado; no confunde descargas con evidencia procesada."""
from __future__ import annotations

import json
import statistics
from collections import Counter,defaultdict
import re

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,guardar_json
from memoria_economica.rag.ingesta.matriz import PERIODOS,REGIONES,TEMAS
from memoria_economica.rag.almacenamiento.base import conectar,BASE_PREDETERMINADA
from memoria_economica.rag.almacenamiento.tipos import MARCADORES_AUSENTES


def generar():
    db=conectar(solo_lectura=True);m=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));fs={f['id']:f for f in m['fuentes']}
    def filas(sql,params=()):return [dict(r) for r in db.execute(sql,params)]
    def numero(sql):return db.execute(sql).fetchone()[0]
    fuentes=filas('''SELECT s.fuente_id,COUNT(*) AS observaciones,COUNT(DISTINCT s.serie_id) AS series,COUNT(DISTINCT s.codigo_original) AS codigos,COUNT(DISTINCT s.territorio_id) AS territorios,MIN(o.periodo_inicio) AS desde,MAX(o.periodo_fin) AS hasta FROM observaciones_vigentes o JOIN series s USING(serie_id) GROUP BY s.fuente_id''')
    estados=filas('SELECT estado,COUNT(*) AS observaciones,MIN(periodo_inicio) AS desde,MAX(periodo_fin) AS hasta FROM observaciones_vigentes GROUP BY estado')
    frecuencias=filas('SELECT s.frecuencia,COUNT(*) AS observaciones,COUNT(DISTINCT s.serie_id) AS series FROM observaciones_vigentes o JOIN series s USING(serie_id) GROUP BY s.frecuencia')
    territorio=filas('''SELECT t.tipo,COUNT(DISTINCT t.territorio_id) AS territorios FROM territorios t JOIN series s USING(territorio_id) WHERE s.activo=1 AND EXISTS(SELECT 1 FROM observaciones_vigentes o WHERE o.serie_id=s.serie_id) GROUP BY t.tipo''')
    conceptos=filas('''SELECT i.indicador_id,i.nombre,COUNT(DISTINCT s.serie_id) AS series FROM indicadores i JOIN series s USING(indicador_id) WHERE i.normalizado=1 AND s.activo=1 AND EXISTS(SELECT 1 FROM observaciones_vigentes o WHERE o.serie_id=s.serie_id) GROUP BY i.indicador_id''')
    docs=filas('''SELECT d.documento_id,d.fuente_id,d.titulo,d.clase,d.idioma,d.fecha_publicacion,d.cobertura_desde,d.cobertura_hasta,d.metadatos_json,COUNT(DISTINCT p.pagina_id) AS paginas,COUNT(DISTINCT CASE WHEN p.estado='util' THEN p.pagina_id END) AS paginas_utiles FROM documentos d LEFT JOIN paginas p USING(documento_id) WHERE d.activo=1 GROUP BY d.documento_id''')
    ids_doc={d['fuente_id'] for d in docs};ids_datos={f['fuente_id'] for f in fuentes};procesos=filas('SELECT fuente_id,etapa,estado,registros,segundos,descartes_json,error_tipo FROM procesamientos')
    excluidos=[{'id':f['id'],'motivo':f.get('control_calidad',{}).get('motivo','Sin texto apto')} for f in m['fuentes'] if f.get('control_calidad',{}).get('cuarentena_datos')]
    pendientes=[{'id':f['id'],'tipo':f['tipo'],'estado_descarga':f['estado']} for f in m['fuentes'] if f['estado']=='descargada' and f['tipo'] in {'cuantitativa','documental','documental_metodologica'} and f['id'] not in ids_datos|ids_doc and not f.get('control_calidad',{}).get('cuarentena_datos')]
    tokens=[r[0] for r in db.execute('SELECT tokens FROM fragmentos_vigentes')];rangos={}
    for lo,hi in [(0,63),(64,127),(128,255),(256,383),(384,448),(449,512),(513,100000)]:rangos[f'{lo}–{hi}']=sum(lo<=v<=hi for v in tokens)
    matriz=[]
    metadocs={d['fuente_id']:(d,json.loads(d['metadatos_json'])) for d in docs}
    for a,b in PERIODOS:
        for region in REGIONES:
            ids=[fid for fid,(d,md) in metadocs.items() if d['paginas_utiles'] and region in md['regiones'] and d['cobertura_desde'] is not None and d['cobertura_desde']<=b and d['cobertura_hasta']>=a]
            matriz.append({'region':region,'desde':a,'hasta':b,'documentos_procesados':len(ids),'ids':sorted(ids)})
    economica=filas('''SELECT CAST(substr(o.periodo_inicio,1,4) AS INTEGER) AS anio,s.indicador_id,s.frecuencia,COUNT(*) AS observaciones,COUNT(DISTINCT s.territorio_id) AS territorios FROM observaciones_vigentes o JOIN series s USING(serie_id) JOIN indicadores i USING(indicador_id) WHERE i.normalizado=1 GROUP BY anio,s.indicador_id,s.frecuencia''')
    paginas=filas('SELECT estado,metodo_extraccion,COUNT(*) AS paginas FROM paginas GROUP BY estado,metodo_extraccion')
    unidades=filas('''SELECT u.magnitud,u.precios,u.ajuste_ppa,COUNT(DISTINCT s.serie_id) AS series FROM unidades u JOIN series s USING(unidad_id) WHERE s.activo=1 GROUP BY u.magnitud,u.precios,u.ajuste_ppa''')
    econom={'observaciones_vigentes':sum(f['observaciones'] for f in fuentes),'observaciones_almacenadas_incluidas_ediciones':numero('SELECT COUNT(*) FROM observaciones'),'series_con_observaciones_vigentes':sum(f['series'] for f in fuentes),'codigos_originales_por_fuente':sum(f['codigos'] for f in fuentes),'codigos_nativos_textuales_distintos':numero('SELECT COUNT(DISTINCT codigo_original) FROM series WHERE activo=1'),'indicadores_normalizados_con_datos':len(conceptos),'territorios_con_datos':sum(r['territorios'] for r in territorio),'territorios_por_tipo':territorio,'fuentes_integradas':len(fuentes),'desde':min((f['desde'] for f in fuentes),default=None),'hasta':max((f['hasta'] for f in fuentes),default=None),'observaciones_1900_actualidad':numero("SELECT COUNT(*) FROM observaciones_vigentes WHERE periodo_inicio>='1900-01-01'"),'observaciones_1900_1959':numero("SELECT COUNT(*) FROM observaciones_vigentes WHERE periodo_inicio>='1900-01-01' AND periodo_inicio<'1960-01-01'"),'estados':estados,'frecuencias':frecuencias,'conceptos':conceptos,'fuentes':fuentes,'unidades':unidades}
    documental={'documentos_activos':len(docs),'obras_historicas_independientes_procesadas':len({json.loads(d['metadatos_json'])['obra_id'] for d in docs if d['clase']!='metodologia' and not json.loads(d['metadatos_json'])['parte_de_obra']}),'partes_de_obra':sum(json.loads(d['metadatos_json'])['parte_de_obra'] for d in docs),'metodologias':sum(d['clase']=='metodologia' for d in docs),'paginas_incluidas_virtuales_html':sum(d['paginas'] for d in docs),'paginas_pdf':numero("SELECT COUNT(*) FROM paginas p JOIN documentos d USING(documento_id) JOIN archivos a USING(archivo_id) WHERE a.formato='PDF' AND d.activo=1"),'estados_paginas':paginas,'fragmentos_activos':len(tokens),'tokens_entrada_e5':{'media':statistics.mean(tokens) if tokens else 0,'mediana':statistics.median(tokens) if tokens else 0,'minimo':min(tokens,default=0),'maximo':max(tokens,default=0),'distribucion':rangos},'idiomas':dict(Counter(d['idioma'] for d in docs)),'fechas_publicacion_identificadas':sum(bool(d['fecha_publicacion']) for d in docs),'fechas_publicacion_no_identificadas':sum(not d['fecha_publicacion'] for d in docs),'errores_exclusiones_paginas':filas("SELECT d.fuente_id,p.numero,p.estado,p.metadatos_json FROM paginas p JOIN documentos d USING(documento_id) WHERE p.estado IN ('error','excluida')"),'cola_futuros_vectores':filas('SELECT operacion,COUNT(*) AS cambios FROM cambios_fragmentos GROUP BY operacion')}
    informe={'fecha_utc':ahora(),'version_sqlite_proyecto':numero('PRAGMA user_version'),'descargas':dict(Counter(f['estado'] for f in m['fuentes'])),'tipos_descargados':dict(Counter(f['tipo'] for f in m['fuentes'] if f['estado']=='descargada')),'recursos_incorporados_datos_documentos':len(ids_doc|ids_datos),'recursos_metadatos_registrados':numero("SELECT COUNT(DISTINCT fuente_id) FROM procesamientos WHERE etapa='metadatos' AND estado='completo'"),'descartados':excluidos,'pendientes':pendientes,'economia':econom,'documental':documental,'sqlite_bytes':BASE_PREDETERMINADA.stat().st_size,'tablas':filas("SELECT name,type FROM sqlite_master WHERE type IN ('table','view') ORDER BY type,name"),'indices':filas("SELECT name,tbl_name FROM sqlite_master WHERE type='index' ORDER BY tbl_name,name"),'procesamientos':procesos,'matriz_documental_procesada':matriz,'cobertura_economica_normalizada_por_anio':economica,'limites':['Los estados no_clasificado no certifican observación directa: faltan flags de origen; las previsiones explícitas se separan.','La matriz documental usa alcance declarado y páginas realmente procesadas; no garantiza evidencia para cualquier pregunta.','No sumar observaciones paralelas entre instituciones ni confundir códigos con conceptos.','Fechas desconocidas no se deducen del periodo histórico; años de copyright se guardan por separado.','Cifras PDF/OCR no están validadas para cálculos.','Territorios sin equivalencia revisada conservan namespace nativo; no armonizamos fronteras retroactivamente.']}
    # Las previsiones pueden llegar más allá del año actual: nombrar el recuento con precisión.
    econom['observaciones_desde_1900_incluidas_previsiones']=econom.pop('observaciones_1900_actualidad')
    econom['codigos_nativos_textuales_distintos']=numero('SELECT COUNT(DISTINCT s.codigo_original) FROM series s WHERE EXISTS(SELECT 1 FROM observaciones_vigentes o WHERE o.serie_id=s.serie_id)')
    econom['indicadores_nativos_y_conceptuales_con_datos']=numero('SELECT COUNT(DISTINCT s.indicador_id) FROM series s WHERE EXISTS(SELECT 1 FROM observaciones_vigentes o WHERE o.serie_id=s.serie_id)')
    documental['paginas_limpias_ge_150']=numero("SELECT COUNT(*) FROM paginas p JOIN documentos d USING(documento_id) WHERE d.activo=1 AND p.estado='util' AND length(p.texto_limpio)>=150")
    documental['paginas_virtuales_txt_html']=documental['paginas_incluidas_virtuales_html']-documental['paginas_pdf']
    tipos_celdas=Counter()
    for r in db.execute('SELECT detalle FROM incidencias_procesamiento'):
        try:valor=str(json.loads(r[0]).get('valor_original','')).strip().casefold()
        except (ValueError,AttributeError):continue
        tipo='ausencia_textual_reconocida' if valor in MARCADORES_AUSENTES else 'rango_o_alternativas_no_escalares' if re.fullmatch(r'[+-]?\d+(?:\.\d+)?\s*(?:to|[-–—&]|and)\s*[+-]?\d+(?:\.\d+)?',valor) else 'error_o_calificador_pendiente'
        tipos_celdas[tipo]+=1
    informe['incidencias_reclasificacion_descriptiva']=dict(tipos_celdas)
    informe['incidencias_reclasificacion_nota']='Incluye intentos anteriores; clasifica textos conservados sin modificar las cifras ni elegir puntos medios de rangos.'
    guardar_json(RAIZ/'docs/cobertura_sqlite.json',informe)
    lineas=['# Cobertura realmente incorporada en SQLite','',f"Medida: {informe['fecha_utc']}. No equivale al inventario de descargas.",'',f"Observaciones vigentes: **{econom['observaciones_vigentes']:,}**; series: **{econom['series_con_observaciones_vigentes']:,}**; fuentes cuantitativas: **{len(fuentes)}**.",f"Códigos originales por fuente: **{econom['codigos_originales_por_fuente']}**; conceptos normalizados con datos: **{len(conceptos)}**; territorios con datos: **{econom['territorios_con_datos']}**.",f"Documentos: **{len(docs)}**; páginas (incluidas virtuales HTML): **{documental['paginas_incluidas_virtuales_html']}**; fragmentos activos: **{len(tokens)}**.",'','## Fuentes económicas','', '| Recurso | Observaciones vigentes | Series | Desde | Hasta |','|---|---:|---:|---|---|']
    for f in fuentes:lineas.append(f"| {f['fuente_id']} | {f['observaciones']} | {f['series']} | {f['desde']} | {f['hasta']} |")
    lineas+=['','## Estados de las observaciones','','| Estado | Observaciones |','|---|---:|']
    for r in estados:lineas.append(f"| {r['estado']} | {r['observaciones']} |")
    lineas+=['','## Matriz documental procesada','', 'Alcance declarado de documentos con páginas útiles incorporadas; no cobertura factual exhaustiva.','','| Región | '+' | '.join(f'{a}–{b}' for a,b in PERIODOS)+' |','|---|'+'---:|'*len(PERIODOS)]
    for region in REGIONES:lineas.append('| '+region+' | '+' | '.join(str(next(x['documentos_procesados'] for x in matriz if x['region']==region and x['desde']==a)) for a,b in PERIODOS)+' |')
    lineas+=['','## Límites y ampliaciones pendientes','']+['- '+s for s in informe['limites']]+['- Completar equivalencias geográficas y revisar unidades/bases no suministradas, sin conversiones implícitas.','- Revisar cobertura anterior a 1960 por país e indicador; una obra general no garantiza evidencia local.','- Ampliar en otra fase las 44 descargas fallidas y lagunas documentales identificadas en la matriz.','',f"Recursos descargados todavía pendientes de integración: **{len(pendientes)}**. Véanse IDs y motivos en el JSON adjunto al repositorio."]
    (RAIZ/'docs/cobertura_sqlite.md').write_text('\n'.join(lineas)+'\n',encoding='utf-8',newline='\n');db.close();print(json.dumps({'economia':{k:v for k,v in econom.items() if not isinstance(v,list)},'documental':{k:v for k,v in documental.items() if not isinstance(v,(list,dict))},'sqlite_bytes':informe['sqlite_bytes'],'pendientes':pendientes},ensure_ascii=False,indent=2));return informe


if __name__=='__main__':generar()
