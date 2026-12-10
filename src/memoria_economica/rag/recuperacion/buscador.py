"""Interfaz documental local: FAISS, FTS5 y RRF; independiente de cifras y LLM."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
import json
import time
import sqlite3
import math

import faiss

from ..almacenamiento.base import BASE_PREDETERMINADA,conectar
from ..ingesta.adquisicion import RAIZ
from .indice import DIRECTORIO,cargar_faiss,leer_activo,comprobar_vigencia,IndiceDesactualizado,ruta_interna
from .modelo import ModeloE5,configuracion_modelo,sha_entrada
from .lexico import consulta_fts,normalizar
from .calidad import priorizar
from .referencias import bibliografia


@dataclass(frozen=True)
class Filtros:
    idiomas:tuple[str,...]=()
    fuentes:tuple[str,...]=()
    territorios:tuple[str,...]=()
    temas:tuple[str,...]=()
    desde:int|None=None
    hasta:int|None=None
    conservar_desconocidos:bool=True
    documentos_excluidos:tuple[int,...]=()

    def __post_init__(self):
        if not isinstance(self.documentos_excluidos,(tuple,list)) or len(self.documentos_excluidos)>1000 or any(type(v) is not int or v<=0 for v in self.documentos_excluidos):raise ValueError('Exclusiones documentales inválidas')
        if type(self.conservar_desconocidos) is not bool:raise ValueError('conservar_desconocidos debe ser booleano')
        if any(v is not None and type(v) is not int for v in (self.desde,self.hasta)):raise ValueError('Los años deben ser enteros')
        if self.desde is not None and self.hasta is not None and self.desde>self.hasta:raise ValueError('Intervalo invertido')
        for valores in (self.idiomas,self.fuentes,self.territorios,self.temas):
            if not isinstance(valores,(tuple,list)) or len(valores)>(1000 if valores is self.fuentes else 100) or any(not isinstance(v,str) or not v.strip() or len(v)>200 for v in valores):
                raise ValueError('Filtros deben ser listas acotadas de textos no vacíos')


PAISES={'spain':'espana','esp':'espana','united states':'eeuu','estados unidos':'eeuu','usa':'eeuu','us':'eeuu',
        'japan':'japon','jpn':'japon','india':'india','ind':'india','chn':'china','uk':'reino unido','united kingdom':'reino unido',
        'germany':'alemania','deu':'alemania','france':'francia','fra':'francia','ussr':'urss','union sovietica':'urss'}
EUROPA={'espana','reino unido','alemania','francia','italia','portugal','grecia','irlanda'}
ASIA={'china','japon','india'}
LATAM={'argentina','bolivia','brasil','chile','colombia','costa rica','cuba','ecuador','mexico','paraguay','peru','uruguay','venezuela'}
AFRICA={'sudafrica','south africa','nigeria','kenia','kenya','etiopia','ghana','egipto','tanzania','uganda','senegal'}
REGIONES={'europa':EUROPA,'asia':ASIA,'america latina':LATAM,'africa':AFRICA,
          'europa del este y urss':{'urss','rusia','polonia','hungria','checoslovaquia'}}


def fuentes_sin_recuperacion(ruta=None):
    """Exclusiones legales también en herramientas de búsqueda ajenas al motor.

    La decisión negativa se conserva para una versión nueva de la misma fuente
    hasta revisión explícita. No concede permisos positivos a ninguna versión.
    """
    try:
        registro=json.loads((ruta or RAIZ/'config/permisos_contexto.json').read_text(encoding='utf-8'))
        if registro['version']!=2:raise ValueError()
        filas=registro['documentos'].values()
        if any(type(d['recuperacion_textual']) is not bool for d in filas):raise ValueError()
        return {d['fuente_id'] for d in filas if not d['recuperacion_textual']}
    except (OSError,ValueError,TypeError,KeyError,AttributeError):
        raise ValueError('Registro de exclusiones documentales inválido; búsqueda bloqueada.') from None


def territorio_canonico(s):
    n=normalizar(s);return PAISES.get(n,n)


def admite(doc,filtro):
    """Ámbito editorial, no localización exacta de cada afirmación. No inferir metadata ausente."""
    desconocidos=[]
    if doc.get('documento_id') in filtro.documentos_excluidos:return False,[]
    if filtro.fuentes and doc['fuente_id'] not in filtro.fuentes:return False,[]
    if filtro.idiomas:
        if doc['idioma'] in ('und','mul',None):desconocidos.append('idioma')
        elif doc['idioma'] not in filtro.idiomas:return False,[]
    if filtro.desde is not None or filtro.hasta is not None:
        a,b=doc['cobertura_desde'],doc['cobertura_hasta']
        if a is None or b is None:desconocidos.append('periodo')
        elif (filtro.desde is not None and b<filtro.desde) or (filtro.hasta is not None and a>filtro.hasta):
            if doc['metadata'].get('cobertura_exhaustiva') is True:return False,[]
            desconocidos.append('periodo_fuera_alcance_declarado_no_exhaustivo')
    if filtro.temas:
        temas={normalizar(s) for s in doc['metadata'].get('temas',[])}
        if not temas:desconocidos.append('temas')
        elif not temas.intersection(normalizar(s) for s in filtro.temas):
            if doc['metadata'].get('temas_exhaustivos') is True:return False,[]
            desconocidos.append('tema_no_catalogado_no_exhaustivo')
    if filtro.territorios:
        geos={territorio_canonico(s) for s in doc['geografia']};pedidos={territorio_canonico(s) for s in filtro.territorios}
        compatibles=bool(geos&pedidos) or 'mundo' in geos or 'mundo' in pedidos
        for region,miembros in REGIONES.items():
            compatibles|=(region in geos and bool(pedidos&miembros)) or (region in pedidos and bool(geos&miembros))
        # Los ámbitos amplios o ausentes no permiten descartar un país desconocido.
        if not geos:desconocidos.append('territorio')
        elif not compatibles:
            conocidos=set().union(*REGIONES.values())|set(REGIONES)|set(PAISES.values())|{'eeuu','china','india','japon'}
            if not pedidos.issubset(conocidos) and geos.intersection(REGIONES):desconocidos.append('relacion_geografica_sin_revisar')
            elif doc['metadata'].get('geografia_exhaustiva') is True:return False,[]
            else:desconocidos.append('territorio_fuera_alcance_declarado_no_exhaustivo')
    return not desconocidos or filtro.conservar_desconocidos,desconocidos


def fusion_rrf(semanticos,lexicos,k=60,peso_semantico=1.0,peso_lexico=1.0):
    if not all(math.isfinite(v) for v in (k,peso_semantico,peso_lexico)) or k<=0 or min(peso_semantico,peso_lexico)<0 or peso_semantico+peso_lexico==0:raise ValueError('Parámetros RRF inválidos')
    fusion={}
    for nombre,lista,peso in [('semantica',semanticos,peso_semantico),('lexica',lexicos,peso_lexico)]:
        vistos=set()
        for rango,r in enumerate(lista,1):
            cid=r['fragmento_id']
            if cid in vistos:continue
            vistos.add(cid);f=fusion.setdefault(cid,{'fragmento_id':cid,'puntuacion_rrf':0.0,'rangos':{},'puntuaciones':{}})
            f['puntuacion_rrf']+=peso/(k+rango);f['rangos'][nombre]=rango;f['puntuaciones'][nombre]=r['puntuacion']
    return sorted(fusion.values(),key=lambda r:(-r['puntuacion_rrf'],r['fragmento_id']))


def seleccionar_diversos(candidatos,top_k,max_por_documento=2,solapamiento_maximo=0.25):
    if max_por_documento<1 or not 0<=solapamiento_maximo<=1:raise ValueError('Política de diversidad inválida')
    elegidos=[];cuenta=Counter();huellas={}
    for r in candidatos:
        clave=r['sha256_texto']
        if clave in huellas:
            huellas[clave]['referencias_adicionales'].append(r['referencia']);continue
        if len(elegidos)>=top_k:continue
        if cuenta[r['documento_id']]>=max_por_documento:continue
        repetido=False
        for previo in elegidos:
            if r['documento_id']!=previo['documento_id']:continue
            a,b=r['offset_inicio'],r['offset_fin'];c,d=previo['offset_inicio'],previo['offset_fin']
            if max(0,min(b,d)-max(a,c))/min(b-a,d-c)>solapamiento_maximo:repetido=True;break
        if repetido:continue
        r['referencias_adicionales']=[];elegidos.append(r);huellas[clave]=r;cuenta[r['documento_id']]+=1
    return elegidos


class Recuperador:
    def __init__(self,base=BASE_PREDETERMINADA,directorio=DIRECTORIO,modelo=None):
        self.base=base;self.directorio=directorio;self.db=conectar(base,solo_lectura=True)
        self.config=json.loads((RAIZ/'config/recuperacion.json').read_text(encoding='utf-8'))
        self.modelo=modelo;self.indice=None;self.meta=None
        self.documentos={};self._cargar_documentos()

    def _cargar_documentos(self):
        self._mapa_fragmentos=None
        self.documentos={}
        revisadas=json.loads((RAIZ/'config/referencias_revisadas.json').read_text(encoding='utf-8'))['documentos']
        for fila in self.db.execute('''SELECT d.*,s.institucion,s.url_original,a.sha256 AS archivo_sha256,
            json_extract(r.metadatos_json,'$.institucion_id') AS institucion_id,
            json_extract(r.metadatos_json,'$.autores') AS autores_catalogo FROM documentos d
            JOIN fuentes s USING(fuente_id) JOIN archivos a USING(archivo_id) JOIN recursos r ON r.fuente_id=d.fuente_id
            WHERE d.activo=1 AND r.presente=1 AND r.estado_descarga='descargada' '''):
            d=dict(fila);d['metadata']=json.loads(d.pop('metadatos_json'));d['geografia']=json.loads(d['geografia_json']);d['bibliografia']=bibliografia(d,revisadas);self.documentos[d['documento_id']]=d
        self.data_version=self.db.execute('PRAGMA data_version').fetchone()[0]

    def close(self):self.db.close()
    def __enter__(self):return self
    def __exit__(self,*_):self.close()

    def preparar(self):
        """Carga explícita para el arranque de una aplicación; sin consulta ni red."""
        inicio=time.perf_counter();self._vectorial()
        if self._mapa_fragmentos is None:
            self._mapa_fragmentos={r[0]:r[1] for r in self.db.execute('SELECT fragmento_id,documento_id FROM fragmentos_vigentes')}
        return {'indice_id':self.meta['indice_id'],'vectores':self.indice.ntotal,'pertenencias_precargadas':len(self._mapa_fragmentos),'segundos':round(time.perf_counter()-inicio,3)}

    def _vectorial(self):
        clave=configuracion_modelo()[1]
        if self.indice is None:
            self.meta,carpeta=leer_activo(self.directorio)
            comprobar_vigencia(self.db,self.meta,clave)
            self.indice=cargar_faiss(carpeta/'indice.faiss')
            snap=sqlite3.connect(ruta_interna(self.directorio,self.meta['snapshot']))
            try:self.entradas_indice=dict(snap.execute('SELECT fragmento_id,entrada_sha FROM fragmentos'))
            finally:snap.close()
            ids=faiss.vector_to_array(self.indice.id_map)
            if self.indice.d!=384 or self.indice.ntotal!=self.meta['fragmentos'] or len(set(map(int,ids)))!=len(ids):raise ValueError('Índice activo inconsistente')
            if self.modelo is None:self.modelo=ModeloE5(hilos=self.config['hilos_cpu'])
            faiss.omp_set_num_threads(self.config['hilos_cpu'])
        comprobar_vigencia(self.db,self.meta,clave)

    def _elegibles(self,filtro):
        if self.db.execute('PRAGMA data_version').fetchone()[0]!=self.data_version:self._cargar_documentos()
        permitidos={};desconocidos={};excluidas=fuentes_sin_recuperacion()
        for did,d in self.documentos.items():
            if d['fuente_id'] in excluidas:continue
            ok,faltan=admite(d,filtro)
            if ok:permitidos[did]=d
            if ok and faltan:desconocidos[did]=faltan
        return permitidos,desconocidos

    def _filas(self,ids):
        if not ids:return {}
        q=','.join('?'*len(ids));resultado={}
        for fila in self.db.execute(f'SELECT * FROM fragmentos_vigentes WHERE fragmento_id IN ({q})',list(ids)):
            f=dict(fila);d=self.documentos[f['documento_id']];md=json.loads(f.pop('metadatos_json'))
            ref={'documento_id':f['documento_id'],'fuente_id':d['fuente_id'],**d['bibliografia'],
                'url':d['url_original'],'archivo_sha256':d['archivo_sha256'],'pagina_inicio':f['pagina_inicio'],'pagina_fin':f['pagina_fin'],
                'linea_inicio':f['linea_inicio'],'linea_fin':f['linea_fin'],'referencia_tipo':md.get('referencia_tipo'),'paginas_offsets':[]}
            f.update({'referencia':ref,'idioma':d['idioma'],'fecha_publicacion':d['bibliografia']['fecha_publicacion'],'geografia':d['geografia'],
                'temas':d['metadata'].get('temas',[]),'cobertura_desde':d['cobertura_desde'],'cobertura_hasta':d['cobertura_hasta'],
                'estado_metadatos':{'idioma_metodo':d['metadata'].get('idioma_metodo','no suministrado'),
                    'fecha_publicacion':d['metadata'].get('fecha_publicacion_estado','no suministrado'),
                    'geografia_temas_periodo':'alcance editorial declarado; no anotación factual por fragmento',
                    'seccion_metodo':md.get('seccion_metodo','no suministrado')},
                'entrada_sha256':sha_entrada(md['entrada_e5']),'contenido_no_confiable_como_instrucciones':True,'cifras_validadas_para_calculos':False})
            resultado[f['fragmento_id']]=f
        for r in self.db.execute(f'''SELECT fp.*,p.numero,p.metodo_extraccion FROM fragmentos_paginas fp JOIN paginas p USING(pagina_id)
                WHERE fragmento_id IN ({q}) ORDER BY fragmento_id,p.numero''',list(ids)):
            if r['fragmento_id'] in resultado:resultado[r['fragmento_id']]['referencia']['paginas_offsets'].append(dict(r))
        return resultado

    def buscar(self,consulta,metodo='hibrida',top_k=None,candidatos=None,filtros=None,diversidad=True):
        # Cola, textos y citas pertenecen al mismo snapshot de lectura.
        owned=not self.db.in_transaction
        if owned:self.db.execute('BEGIN')
        try:return self._buscar(consulta,metodo,top_k,candidatos,filtros,diversidad)
        finally:
            if owned:self.db.rollback()

    def _buscar(self,consulta,metodo='hibrida',top_k=None,candidatos=None,filtros=None,diversidad=True):
        if metodo not in ('semantica','lexica','hibrida'):raise ValueError('Método desconocido')
        if not isinstance(consulta,str) or not consulta.strip() or len(consulta)>6000 or '\x00' in consulta:raise ValueError('Consulta vacía o inválida')
        top_k=top_k if top_k is not None else self.config['top_k'];n=candidatos if candidatos is not None else self.config['candidatos_por_buscador']
        if type(diversidad) is not bool or type(top_k) is not int or type(n) is not int or not 1<=top_k<=(50 if diversidad else 400) or not top_k<=n<=400:raise ValueError('top_k/candidatos fuera de rango')
        t0=time.perf_counter();permitidos,desconocidos=self._elegibles(filtros or Filtros());tiempos={'filtros_metadatos_ms':(time.perf_counter()-t0)*1000};sem=[];lex=[];expansion={}
        if metodo!='lexica':
            t=time.perf_counter();self._vectorial();tiempos['preparacion_vectorial_ms']=(time.perf_counter()-t)*1000
            t=time.perf_counter();v=self.modelo.consulta(consulta);tiempos['embedding_consulta_ms']=(time.perf_counter()-t)*1000
            t=time.perf_counter();cantidad=self.indice.ntotal if filtros else min(n,self.indice.ntotal)
            if cantidad:scores,ids=self.indice.search(v,cantidad)
            tiempos['faiss_ms']=(time.perf_counter()-t)*1000
            # La búsqueda exacta con filtro examina todos los vectores, evitando perder vecinos elegibles.
            if not cantidad:pares=[]
            elif filtros:
                if getattr(self,'_mapa_fragmentos',None) is None:
                    self._mapa_fragmentos={r[0]:r[1] for r in self.db.execute('SELECT fragmento_id,documento_id FROM fragmentos_vigentes')}
                mapa=self._mapa_fragmentos
                pares=[(int(i),float(s)) for i,s in zip(ids[0],scores[0]) if i>=0 and mapa.get(int(i)) in permitidos][:n]
            else:pares=[(int(i),float(s)) for i,s in zip(ids[0],scores[0]) if i>=0][:n]
            sem=[{'fragmento_id':cid,'puntuacion':s} for cid,s in pares]
        if metodo!='semantica':
            expresion,expansion=consulta_fts(consulta);t=time.perf_counter()
            if expresion and permitidos:
                q=','.join('?'*len(permitidos))
                lex=[{'fragmento_id':r[0],'puntuacion':r[1]} for r in self.db.execute(f'''SELECT f.fragmento_id,bm25(fragmentos_fts) AS puntuacion
                    FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid
                    WHERE fragmentos_fts MATCH ? AND f.documento_id IN ({q}) ORDER BY puntuacion,f.fragmento_id LIMIT ?''',
                    [expresion,*permitidos,n])]
            tiempos['fts5_ms']=(time.perf_counter()-t)*1000
        t=time.perf_counter();ranking=fusion_rrf(sem,lex,k=self.config['rrf_k'])
        filas=self._filas([r['fragmento_id'] for r in ranking]);completos=[]
        for r in ranking:
            cid=r['fragmento_id']
            if cid not in filas:raise IndiceDesactualizado('Candidato vectorial retirado; actualizar índice')
            f=filas[cid]
            if metodo!='lexica' and cid in {s['fragmento_id'] for s in sem} and self.entradas_indice.get(cid)!=f['entrada_sha256']:
                raise IndiceDesactualizado('La entrada de un fragmento cambió; no corresponde a su embedding')
            if f['documento_id'] not in permitidos:continue
            f.update(r);f['metadatos_filtro_desconocidos']=desconocidos.get(f['documento_id'],[]);completos.append(f)
        anclas=[]
        if metodo=='hibrida':completos,anclas=priorizar(consulta,completos)
        resultados=seleccionar_diversos(completos,top_k,self.config['max_por_documento'],self.config['solapamiento_maximo']) if diversidad else completos[:top_k]
        tiempos['fusion_referencias_diversidad_ms']=(time.perf_counter()-t)*1000;tiempos['total_ms']=(time.perf_counter()-t0)*1000
        advertencias=[]
        if not lex and metodo!='semantica':advertencias.append('Sin apoyo léxico; puede ser recuperación multilingüe válida o un resultado débil. Revisar el texto.')
        if len(normalizar(consulta).split())<3:advertencias.append('Consulta breve o ambigua; puede requerir aclaración.')
        if desconocidos:advertencias.append('Se conservaron documentos con alcance desconocido o no exhaustivo; comprobar la coincidencia del filtro en el fragmento.')
        if any(f.get('control_contextual',{}).get('anclas_sin_mencionar') for f in resultados):advertencias.append('Algunos candidatos no mencionan todas las anclas de la consulta; su relevancia exige revisión.')
        if resultados and all(f.get('control_contextual',{}).get('anios_sin_mencionar') for f in resultados):advertencias.append('Ningún candidato seleccionado menciona todos los años solicitados; no se ha verificado el periodo de la respuesta.')
        return {'ruta':'documental','consulta':consulta,'metodo':metodo,'estado':'candidatos_no_validados' if resultados else 'sin_resultados',
            'resultados':resultados,'tiempos_ms':{k:round(v,3) for k,v in tiempos.items()},'expansion_lexica':expansion,
            'diagnostico':{'candidatos_semanticos':len(sem),'candidatos_lexicos':len(lex),'documentos_elegibles':len(permitidos),
                'similitud_coseno_maxima':sem[0]['puntuacion'] if sem else None,'advertencias':advertencias,
                'anclas_contextuales':anclas,'documentos_seleccionados':len({f['documento_id'] for f in resultados}),
                'suficiencia_factual':'pendiente de comprobar afirmaciones frente al contenido; ranking no garantiza evidencia',
                'abstencion':None if resultados else 'No dispongo de evidencia suficiente para responder'},
            'configuracion':{'top_k':top_k,'candidatos_por_buscador':n,'rrf_k':self.config['rrf_k'],'diversidad_max_por_documento':self.config['max_por_documento']},
            'metricas':{'semantica':'coseno: mayor es mejor','lexica':'BM25 de SQLite: menor es mejor',
                'puntuacion_rrf':'suma de rangos recíprocos: mayor es mejor; no es probabilidad ni suficiencia'},
            'ordenacion':'prioridad contextual explicable, después RRF' if metodo=='hibrida' else 'ranking nativo, después diversidad',
            'indice_id':self.meta['indice_id'] if self.meta and metodo!='lexica' else None}

    def buscar_avanzado(self,consulta,top_k=8,filtros=None):
        from .avanzada import RecuperacionAvanzada
        if not hasattr(self,'_avanzada'):self._avanzada=RecuperacionAvanzada(self)
        return self._avanzada.buscar(consulta,top_k=top_k,filtros=filtros)
