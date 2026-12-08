"""Lecturas locales acotadas para web. Sin LLM, SQL libre, rutas o ingesta."""
from __future__ import annotations

import csv
from functools import lru_cache
import io
import json
import re

from ..rag.almacenamiento.base import BASE_PREDETERMINADA,conectar
from ..rag.almacenamiento.consultas import Consultas,EvidenciaInsuficiente,SeleccionAmbigua
from ..rag.almacenamiento.calculos import compatibles,SeriesIncompatibles
from ..rag.motor.cuantitativo import segura_observacion
from ..rag.ingesta.adquisicion import RAIZ
from ..rag.motor.permisos import PoliticaPermisos


def exportacion(fuente):
    # Decisión positiva acotada al dataset con CC BY 4.0 ya documentado.
    # No extrapolar por proveedor: FRED, GMD/HFS y terceros conservan sus condiciones.
    return fuente=='mpd_2023'


def publico(obj):
    if isinstance(obj,dict):return {k:str(v) if k.endswith('_id') and type(v) is int else publico(v) for k,v in obj.items() if k not in ('ruta_local','metadatos_json','contenido_json')}
    if isinstance(obj,list):return [publico(v) for v in obj]
    return obj


def literal_like(q):return '%'+q.replace('\\','\\\\').replace('%','\\%').replace('_','\\_')+'%'


def calendario_vacio(filas,desde,hasta,frecuencia,unidad,fuente):
    """Posiciones de calendario, no observaciones nuevas ni valores interpolados."""
    if frecuencia not in ('A','Q','M'):return filas
    n={'A':1,'Q':4,'M':12}[frecuencia]
    if (hasta-desde+1)*n>600:raise SeleccionAmbigua('El calendario supera 600 periodos; reduzca el intervalo')
    originales={f['fecha']:f for f in filas};salida=[]
    for y in range(desde,hasta+1):
        for i in range(n):
            mes=1+i*(12//n);fecha=f'{y}-{mes:02}-01'
            periodo=str(y) if n==1 else f'{y}Q{i+1}' if n==4 else f'{y}-{mes:02}'
            salida.append(originales.get(fecha,{'evidencia_id':None,'observacion_id':None,'periodo':periodo,'fecha':fecha,'valor':None,'unidad':unidad,'estado':'sin_dato_en_filtro','fuente_id':fuente}))
    return salida


@lru_cache(maxsize=2)
def _estadisticas(ruta,mtime):
    db=conectar(ruta,solo_lectura=True)
    try:
        return {k:db.execute(sql).fetchone()[0] for k,sql in {
            'observaciones':'SELECT count(*) FROM observaciones_vigentes',
            'series':'SELECT count(*) FROM series WHERE activo=1',
            'indicadores':'SELECT count(DISTINCT indicador_id) FROM series WHERE activo=1',
            'territorios':'SELECT count(DISTINCT territorio_id) FROM series WHERE activo=1',
            'documentos':'SELECT count(*) FROM documentos WHERE activo=1',
            'fragmentos':'SELECT count(*) FROM fragmentos_vigentes',
            'fuentes':'''SELECT count(*) FROM fuentes f WHERE EXISTS(SELECT 1 FROM series s WHERE s.fuente_id=f.fuente_id AND s.activo=1) OR EXISTS(SELECT 1 FROM documentos d WHERE d.fuente_id=f.fuente_id AND d.activo=1)''',
        }.items()}
    finally:db.close()


def proyecto():
    p=PoliticaPermisos();d=list(p.documentos.values())
    return {'nombre':'La Memoria Económica','modelo':'openai/gpt-oss-120b',
        'estadisticas':_estadisticas(str(BASE_PREDETERMINADA),BASE_PREDETERMINADA.stat().st_mtime_ns),
        'permisos':{'revision':'2026-12-08','extractos_remotos':sum(x['groq_extractos'] for x in d),
            'saldo_pendiente':sum(x.get('saldo_previo_no_certificado',False) for x in d),
            'inciertos':sum(x['categoria']=='incierto' for x in d)},
        'privacidad':'Servicio privado en localhost. Recuperación económica local; solo extractos autorizados se envían a Groq. ZDR de cuenta no comprobado.',
        'retencion_historial':'Hasta 7 días, 100 conversaciones y 20 turnos por conversación. Papelera recuperable durante 24 horas.'}


class Explorador:
    def __init__(self,ruta=BASE_PREDETERMINADA):self.q=Consultas(ruta);self.db=self.q._db
    def cerrar(self):self.q.__exit__()

    def catalogo(self,tipo,q='',territorio=None,fuente=None,limite=50,indicador=None):
        # Tabla/columnas provienen de esta lista fija, nunca de entrada interpolada.
        if tipo=='territorios':
            sql='''SELECT t.territorio_id,t.nombre,t.tipo FROM territorios t WHERE EXISTS(SELECT 1 FROM series s WHERE s.territorio_id=t.territorio_id AND s.activo=1) AND (t.nombre LIKE ? ESCAPE '\\' OR t.territorio_id LIKE ? ESCAPE '\\') ORDER BY t.nombre LIMIT ?'''
            filas=[dict(r) for r in self.db.execute(sql,(literal_like(q),literal_like(q),limite+1))]
        elif tipo=='fuentes':
            sql='''SELECT DISTINCT f.fuente_id,f.nombre,f.licencia,f.url_licencia FROM fuentes f JOIN series s USING(fuente_id) WHERE s.activo=1 AND (f.nombre LIKE ? ESCAPE '\\' OR f.fuente_id LIKE ? ESCAPE '\\')''';params=[literal_like(q)]*2
            if territorio:sql+=' AND s.territorio_id=?';params.append(territorio)
            if indicador:sql+=' AND s.indicador_id=?';params.append(indicador)
            filas=[dict(r) for r in self.db.execute(sql+' ORDER BY f.nombre LIMIT ?',params+[limite+1])]
        elif tipo=='indicadores':
            sql='''SELECT DISTINCT i.indicador_id,i.nombre,i.definicion,i.normalizado FROM indicadores i JOIN series s USING(indicador_id) WHERE s.activo=1 AND (i.nombre LIKE ? ESCAPE '\\' OR i.indicador_id LIKE ? ESCAPE '\\' OR s.codigo_original LIKE ? ESCAPE '\\')''';params=[literal_like(q)]*3
            if territorio:sql+=' AND s.territorio_id=?';params.append(territorio)
            if fuente:sql+=' AND s.fuente_id=?';params.append(fuente)
            filas=[dict(r) for r in self.db.execute(sql+' ORDER BY i.normalizado DESC,i.nombre LIMIT ?',params+[limite+1])]
        else:raise ValueError('Catálogo no admitido')
        return publico({'resultados':filas[:limite],'hay_mas':len(filas)>limite})

    def series(self,territorio,indicador,fuente=None):
        sql='''SELECT s.serie_id,s.fuente_id,f.nombre AS fuente_nombre,f.url_original,s.codigo_original,s.indicador_id,i.nombre AS indicador,s.territorio_id,t.nombre AS territorio,u.etiqueta AS unidad,s.frecuencia,s.ajuste_estacional,s.dimensiones_json,u.precios,u.anio_base,u.ajuste_ppa FROM series s JOIN indicadores i USING(indicador_id) JOIN territorios t USING(territorio_id) JOIN unidades u USING(unidad_id) JOIN fuentes f USING(fuente_id) JOIN recursos r USING(fuente_id) WHERE s.activo=1 AND r.presente=1 AND r.estado_descarga='descargada' AND s.territorio_id=? AND s.indicador_id=?''';params=[territorio,indicador]
        if fuente:sql+=' AND s.fuente_id=?';params.append(fuente)
        filas=[dict(r) for r in self.db.execute(sql+' ORDER BY s.fuente_id,s.frecuencia,s.serie_id LIMIT 51',params)]
        return publico({'resultados':filas[:50],'hay_mas':len(filas)>50})

    def disponibilidad(self,serie_id,incluir_previsiones=False):
        meta=self.db.execute('SELECT s.serie_id,s.frecuencia,s.activo FROM series s JOIN recursos r USING(fuente_id) WHERE s.serie_id=? AND r.presente=1 AND r.estado_descarga=\'descargada\'',(serie_id,)).fetchone()
        if not meta or not meta['activo']:raise EvidenciaInsuficiente('Serie no disponible')
        r=dict(self.db.execute('''SELECT count(*) AS observaciones,min(periodo_inicio) AS desde,max(periodo_fin) AS hasta FROM observaciones_vigentes WHERE serie_id=? AND valor_decimal IS NOT NULL AND periodo_inicio>='1900-01-01' AND (? OR estado<>'prevision')''',(serie_id,int(incluir_previsiones))).fetchone())
        return publico(dict(meta)|r|{'previsiones_incluidas':incluir_previsiones,'continuidad_garantizada':False})

    def consultar(self,serie_ids,desde,hasta,incluir_previsiones=False):
        if len(set(serie_ids))!=len(serie_ids):raise SeleccionAmbigua('Seleccione series diferentes')
        if desde>hasta:raise SeleccionAmbigua('El año inicial debe preceder al final')
        self.db.execute('BEGIN')
        try:
            grupos=[];tablas=[];referencias=[];graficos=[]
            for sid in serie_ids:
                s=self.db.execute('''SELECT s.*,i.nombre AS indicador,t.nombre AS territorio,f.nombre AS fuente_nombre,f.url_original,u.etiqueta AS unidad FROM series s JOIN indicadores i USING(indicador_id) JOIN territorios t USING(territorio_id) JOIN fuentes f USING(fuente_id) JOIN unidades u USING(unidad_id) JOIN recursos r USING(fuente_id) WHERE s.serie_id=? AND s.activo=1 AND r.presente=1 AND r.estado_descarga='descargada' ''',(sid,)).fetchone()
                if not s:raise EvidenciaInsuficiente('Serie no disponible')
                # Comprobar límite antes de materializar datos: no traer millones al navegador.
                cuantos=self.db.execute('''SELECT count(*) FROM observaciones_vigentes WHERE serie_id=? AND periodo_inicio>=? AND periodo_inicio<=? AND (? OR estado<>'prevision')''',(sid,f'{desde}-01-01',f'{hasta}-12-31',int(incluir_previsiones))).fetchone()[0]
                if cuantos>600:raise SeleccionAmbigua('La consulta supera 600 puntos por serie; reduzca el intervalo')
                datos=self.q.serie(sid,str(desde),str(hasta),incluir_previsiones)
                if not datos:raise EvidenciaInsuficiente('No hay datos para ese intervalo')
                grupos.append(datos);filas=[]
                for o in datos:
                    eid='O'+str(o['observacion_id']);ref=segura_observacion(o)|{'evidencia_id':eid,'indicador':s['indicador'],'territorio':s['territorio']}
                    referencias.append(ref)
                    filas.append({'evidencia_id':eid,'observacion_id':o['observacion_id'],'periodo':o['periodo_original'],'fecha':o['periodo_inicio'],'valor':o['valor_decimal'],'unidad':o['unidad'],'estado':o['estado'],'fuente_id':o['fuente_id']})
                etiqueta=s['territorio']+' — '+s['indicador'];permiso=exportacion(s['fuente_id'])
                filas=calendario_vacio(filas,desde,hasta,s['frecuencia'],s['unidad'],s['fuente_id'])
                tablas.append({'serie_id':sid,'etiqueta':etiqueta,'unidad':s['unidad'],'frecuencia':s['frecuencia'],'fuente':s['fuente_nombre'],'fuente_id':s['fuente_id'],'indicador':s['indicador'],'columnas':['periodo','valor','unidad','estado','fuente_id'],'filas':filas,'exportable':permiso})
                graficos.append({'tipo':'barras' if desde==hasta else 'linea','etiqueta':etiqueta,'unidad':s['unidad'],'frecuencia':s['frecuencia'],'puntos':filas,'fuente':s['fuente_nombre'],'conectar_huecos':False,'interpolacion':False,'exportable':permiso})
            if len(grupos)>1:
                # Ninguna superposición visual de unidades, fuentes o metodologías incompatibles.
                presentes=[{o['periodo_original']:o for o in g if o['valor_decimal'] is not None} for g in grupos]
                comunes=set.intersection(*(set(g) for g in presentes))
                if not comunes:raise SeriesIncompatibles('No hay periodos comunes para comparar')
                for periodo in comunes:
                    for g in presentes[1:]:compatibles(presentes[0][periodo],g[periodo],entre_territorios=True)
            return publico({'tablas':tablas,'graficos':graficos,'referencias':referencias,'llamadas_groq':0,'limitaciones':['Datos exactos de las ediciones locales. Ausentes sin interpolar; previsiones separadas. No se concatenan fuentes ni se convierten unidades.','Exportación habilitada únicamente para Maddison 2023 con atribución CC BY 4.0; demás fuentes solo consulta privada hasta revisión específica.']})
        finally:self.db.rollback()


def tabla_csv(tabla):
    fuentes={f.get('fuente_id') for f in tabla.get('filas',[])}
    if not fuentes or not all(exportacion(f) for f in fuentes):raise PermissionError('Exportación no autorizada para esta fuente')
    def celda(v):
        t='' if v is None else str(v)
        if re.match(r'^[\s]*[=+@-]',t) and not re.fullmatch(r'-?\d+(?:\.\d+)?',t):t="'"+t
        return t
    out=io.StringIO();w=csv.writer(out,delimiter=';',lineterminator='\r\n')
    cols=['periodo','valor','unidad','estado','fuente_id','evidencia_id'];w.writerow(cols+['licencia','atribucion'])
    for f in tabla['filas']:w.writerow([celda(f.get(k)) for k in cols]+['CC BY 4.0','Maddison Project Database 2023; Bolt and van Zanden (2024); https://www.rug.nl/ggdc/historicaldevelopment/maddison/releases/maddison-project-database-2023'])
    return ('\ufeff'+out.getvalue()).encode('utf-8')
