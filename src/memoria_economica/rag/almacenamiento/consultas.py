"""Consultas acotadas, parametrizadas y de solo lectura; sin SQL del LLM."""
from __future__ import annotations

import json
import re
from contextlib import AbstractContextManager

from .base import BASE_PREDETERMINADA,conectar
from .tipos import normalizar_nombre,periodo_original
from ..ingesta.adquisicion import RAIZ

ABSTENCION='No dispongo de evidencia suficiente para responder'


class EvidenciaInsuficiente(ValueError):
    def __init__(self,detalle):
        super().__init__(ABSTENCION);self.detalle=detalle


class SeleccionAmbigua(ValueError):pass


class Consultas(AbstractContextManager):
    def __init__(self,ruta=BASE_PREDETERMINADA):self._db=conectar(ruta,solo_lectura=True)
    def __exit__(self,*args):self._db.close()

    def territorio(self,texto):
        r=self._db.execute('SELECT territorio_id FROM territorios WHERE territorio_id=?',(texto,)).fetchone()
        if r:return r[0]
        # Equivalencias de nombres revisadas; no une series ni fronteras históricas.
        path=RAIZ/'config/entidades_revisadas.json'
        aliases=json.loads(path.read_text(encoding='utf-8'))['territorios'] if path.exists() else {}
        name=normalizar_nombre(str(texto))
        if name in aliases:
            canonical=aliases[name]['territorio_id']
            if self._db.execute('SELECT 1 FROM territorios WHERE territorio_id=?',(canonical,)).fetchone():return canonical
        opciones={r[0] for r in self._db.execute('SELECT territorio_id FROM alias_globales_territorios WHERE alias=?',(normalizar_nombre(texto),))}
        if not opciones:
            opciones={r[0] for r in self._db.execute('SELECT DISTINCT territorio_id FROM alias_territorios WHERE lower(codigo_original)=lower(?)',(str(texto),))}
        if not opciones:
            for r in self._db.execute('SELECT territorio_id,nombre,tipo FROM territorios'):
                nombre=normalizar_nombre(r['nombre'])
                if r['tipo']=='region':nombre=re.sub(r'^\d+\s*','',nombre)
                if nombre==normalizar_nombre(texto):opciones.add(r['territorio_id'])
        if len(opciones)>1:raise SeleccionAmbigua('Alias territorial ambiguo: '+', '.join(sorted(opciones)))
        if not opciones:raise EvidenciaInsuficiente('territorio sin equivalencia revisada')
        return opciones.pop()

    def indicador(self,texto,fuente=None):
        r=self._db.execute('SELECT indicador_id FROM indicadores WHERE indicador_id=?',(texto,)).fetchone()
        if r:return r[0]
        if fuente:
            locales={r[0] for r in self._db.execute('SELECT indicador_id FROM alias_indicadores WHERE alias=? AND procedencia=?',(normalizar_nombre(texto),fuente))}
            if len(locales)==1:return locales.pop()
        opciones={r[0] for r in self._db.execute('SELECT indicador_id FROM alias_indicadores WHERE alias=?',(normalizar_nombre(texto),))}
        if len(opciones)>1:raise SeleccionAmbigua('Indicador ambiguo: '+', '.join(sorted(opciones)))
        if not opciones:raise EvidenciaInsuficiente('indicador sin equivalencia revisada; consultar códigos originales')
        return opciones.pop()

    def fuentes_disponibles(self,territorio,indicador,fuente=None,frecuencia=None,dimensiones=None):
        t=self.territorio(territorio);i=self.indicador(indicador,fuente=fuente)
        sql='''SELECT s.*,u.etiqueta AS unidad,u.magnitud,u.moneda_iso,u.escala_decimal,u.precios,u.anio_base,u.ajuste_ppa,u.anio_ppa,u.descripcion AS unidad_metadatos,f.nombre AS fuente_nombre,f.url_original
         FROM series s JOIN unidades u USING(unidad_id) JOIN fuentes f USING(fuente_id)
         JOIN recursos r USING(fuente_id) WHERE s.territorio_id=? AND s.indicador_id=? AND s.activo=1 AND r.presente=1 AND r.estado_descarga='descargada'
         AND EXISTS(SELECT 1 FROM observaciones o JOIN ediciones e USING(edicion_id) WHERE o.serie_id=s.serie_id AND e.activo=1)'''
        params=[t,i]
        if fuente:sql+=' AND s.fuente_id=?';params.append(fuente)
        if frecuencia:sql+=' AND s.frecuencia=?';params.append(frecuencia)
        filas=[dict(r) for r in self._db.execute(sql+' ORDER BY s.fuente_id,s.codigo_original,s.serie_id',params)]
        if dimensiones:filas=[r for r in filas if all(json.loads(r['dimensiones_json']).get(k)==v for k,v in dimensiones.items())]
        return filas

    def seleccionar(self,territorio,indicador,**filtros):
        opciones=self.fuentes_disponibles(territorio,indicador,**filtros)
        if not opciones:raise EvidenciaInsuficiente('no hay serie local que satisfaga los filtros')
        if len(opciones)>1:raise SeleccionAmbigua(f'{len(opciones)} series disponibles: especificar fuente, frecuencia y dimensiones; no se fusionan automáticamente')
        return opciones[0]

    def serie(self,serie_id,desde=None,hasta=None,incluir_previsiones=False):
        sql='''SELECT o.*,a.sha256 AS archivo_sha256,a.ruta_local,f.url_original,f.nombre AS fuente_nombre,s.fuente_id,s.codigo_original,s.territorio_id,s.indicador_id,i.normalizado AS indicador_normalizado,s.unidad_id,s.frecuencia,s.ajuste_estacional,s.dimensiones_json,e.notas AS metodologia,u.etiqueta AS unidad,u.magnitud,u.escala_decimal,u.moneda_iso,u.precios,u.anio_base,u.ajuste_ppa,u.anio_ppa,e.etiqueta AS edicion
         FROM observaciones_vigentes o JOIN series s USING(serie_id) JOIN unidades u USING(unidad_id)
         JOIN indicadores i USING(indicador_id)
         JOIN ediciones e USING(edicion_id) JOIN archivos a USING(archivo_id) JOIN fuentes f ON f.fuente_id=s.fuente_id
         WHERE o.serie_id=?''';params=[int(serie_id)]
        if desde:sql+=' AND o.periodo_inicio>=?';params.append(periodo_original(desde)[1])
        if hasta:sql+=' AND o.periodo_inicio<=?';params.append(periodo_original(hasta)[2])
        if not incluir_previsiones:sql+=" AND o.estado<>'prevision'"
        filas=[dict(r) for r in self._db.execute(sql+' ORDER BY o.periodo_inicio,o.periodo_original',params)]
        unidad_revisada=True
        if filas and filas[0]['fuente_id'] in {'boe_millennium','bde_money_spain_anexo'}:
            unidad_revisada=self.metadatos_serie(serie_id).get('unidad_desambiguada') is True
        for r in filas:
            r['localizador']=json.loads(r.pop('localizador_json'));r['flags']=json.loads(r.pop('flags_originales') or '{}')
            r['calculo_habilitado']=unidad_revisada and r['magnitud']!='otra'
        return filas

    def punto(self,serie_id,periodo,incluir_previsiones=False):
        _,a,b,f=periodo_original(periodo)
        filas=self.serie(serie_id,a,b,incluir_previsiones)
        filas=[r for r in filas if r['periodo_inicio']==a and r['periodo_fin']==b]
        if not filas:raise EvidenciaInsuficiente('periodo ausente, frecuencia distinta o previsión excluida')
        if len(filas)!=1:raise SeleccionAmbigua('Más de una observación para el intervalo')
        return filas[0]

    def comparar(self,serie_ids,periodo,incluir_previsiones=False):
        puntos=[self.punto(s,periodo,incluir_previsiones) for s in serie_ids]
        if not puntos:raise EvidenciaInsuficiente('lista vacía de series')
        from .calculos import compatibles
        for p in puntos[1:]:compatibles(puntos[0],p,entre_territorios=True)
        return {'operacion':'comparacion','periodo':str(periodo),'filas':puntos,'politica':'Misma fuente, concepto, código, unidad, frecuencia, ajuste y dimensiones; sin conversión automática'}

    def metadatos_serie(self,serie_id):
        r=self._db.execute('''SELECT m.metadatos_json,c.contenido_json FROM metadatos_series m LEFT JOIN contenidos_metadatos c ON c.sha256=m.contenido_sha256 WHERE m.serie_id=?''',(int(serie_id),)).fetchone()
        if r:return json.loads(r['contenido_json'] or r['metadatos_json'])
        r=self._db.execute('''SELECT c.metadatos_json FROM codigos_indicadores c JOIN series s ON s.fuente_id=c.fuente_id AND s.codigo_original=c.codigo_original WHERE s.serie_id=?''',(int(serie_id),)).fetchone()
        return json.loads(r[0]) if r else {}

    def texto_lexico(self,terminos,limite=5):
        # Términos escapados como literales FTS; no se aceptan operadores del usuario.
        palabras=str(terminos).split()[:16]
        if not palabras:return []
        consulta=' AND '.join('"'+p.replace('"','""')+'"' for p in palabras)
        return [dict(r) for r in self._db.execute('''SELECT f.fragmento_id,f.texto,f.pagina_inicio,f.pagina_fin,f.linea_inicio,f.linea_fin,f.metodo_extraccion,f.tokens,f.seccion,json_extract(f.metadatos_json,'$.referencia_tipo') AS referencia_tipo,d.titulo,d.autor,d.idioma,d.fecha_publicacion,d.fuente_id,s.url_original,bm25(fragmentos_fts) AS puntuacion
        FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid JOIN documentos d USING(documento_id) JOIN fuentes s ON s.fuente_id=d.fuente_id WHERE fragmentos_fts MATCH ? ORDER BY puntuacion LIMIT ?''',(consulta,max(1,min(int(limite),50))))]
