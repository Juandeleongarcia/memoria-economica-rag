"""Permisos individuales y control de salida. No modifica corpus ni índice.

El registro es una revisión humana acotada, no un dictamen automático de copyright.
Una categoría/licencia nunca sustituye los booleanos explícitos de esta versión.
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json
import re
import sqlite3

from ..ingesta.adquisicion import RAIZ
from ..almacenamiento.tipos import normalizar_nombre


class PermisoDenegado(RuntimeError):
    """Error técnico público sin contenido del documento ni secretos."""


def palabras(texto):
    return len(re.findall(r'\b\w+\b',texto))


def narrativo_propio(texto):
    """Exclusión conservadora de tablas, citas identificables y páginas legales.

No demuestra autoría de terceros no señalada. Esa limitación se documenta; no se
emplea esta función para conceder una licencia que no figure en el registro.
"""
    n=normalizar_nombre(texto)
    return (100<=len(texto)<=1000 and sum(c.isdigit() for c in texto)<=len(texto)*.12
        and not any(s in texto for s in ('“','”','«','»','"','\t','©'))
        and not re.search(r'(?im)^\s*(?:source|sources|fuente|fuentes|notes?|notas?|references|bibliography)\s*[:\n]',texto)
        and not any(s in n for s in ('rights and permissions','all rights reserved','bibliography',
            'se permite la reproduccion','se autoriza la reproduccion','creative commons',
            'copyright','reproduced from','reprinted from','quoted in','citado en')))


class PoliticaPermisos:
    def __init__(self,ruta=None,libro=None):
        self.ruta=ruta or RAIZ/'config/permisos_contexto.json'
        # Contadores persistentes independientes: ni purgar historial ni reiniciar
        # el servidor restaura la cuota de una obra. No almacena los extractos.
        self.libro=libro or RAIZ/'data/processed/cuotas_extractos.sqlite3'
        self.recargar()

    def recargar(self):
        try:
            datos=json.loads(self.ruta.read_text(encoding='utf-8'))
            if datos['version']!=2:raise ValueError()
            documentos=datos['documentos']
            if not isinstance(documentos,dict):raise ValueError()
            for sha,d in documentos.items():
                if not isinstance(d,dict):raise ValueError()
                for k in ('fuente_id','titulo','institucion','url_original','licencia','condicion','justificacion','perfil_verificado'):
                    if not isinstance(d[k],str) or not d[k].strip():raise ValueError()
                if not re.fullmatch('[a-f0-9]{64}',sha) or d['archivo_sha256']!=sha:raise ValueError()
                for k in ('groq_extractos','local_extractos','recuperacion_textual'):
                    if type(d[k]) is not bool:raise ValueError()
                if 'llm_local_extractos' in d:
                    if type(d['llm_local_extractos']) is not bool:raise ValueError()
                    if d['llm_local_extractos'] and not (d['local_extractos'] and d['recuperacion_textual']):raise ValueError()
                if type(d['documento_id']) is not int or d['documento_id']<=0:raise ValueError()
                if d['groq_extractos'] and (not d['recuperacion_textual'] or not d['local_extractos']):raise ValueError()
                if type(d['max_caracteres_por_consulta']) is not int or not 1<=d['max_caracteres_por_consulta']<=1800:raise ValueError()
                if d.get('max_palabras_acumuladas') is not None and (type(d['max_palabras_acumuladas']) is not int or d['max_palabras_acumuladas']<=0):raise ValueError()
                if d.get('fraccion_maxima') is not None and (type(d['fraccion_maxima']) not in (int,float) or not 0<d['fraccion_maxima']<1):raise ValueError()
                if type(d['palabras_obra']) is not int or d['palabras_obra']<1:raise ValueError()
                if type(d.get('saldo_previo_no_certificado',False)) is not bool:raise ValueError()
            self.documentos=documentos
        except (OSError,ValueError,TypeError,KeyError):
            self.documentos={}
            raise PermisoDenegado('Registro de permisos ausente o inválido; salida documental bloqueada.') from None

    def documento(self,sha,did,fuente):
        # JSON conserva los int64 como cadenas para evitar pérdida en JavaScript.
        if isinstance(did,str) and re.fullmatch(r'[1-9][0-9]{0,18}',did):did=int(did)
        if type(did) is not int or not 0<did<2**63:return None
        d=self.documentos.get(sha)
        return d if d and d['documento_id']==did and d['fuente_id']==fuente else None

    def limite(self,d):
        limites=[]
        if d.get('max_palabras_acumuladas') is not None:limites.append(d['max_palabras_acumuladas'])
        if d.get('fraccion_maxima') is not None:limites.append(int(d['palabras_obra']*d['fraccion_maxima']))
        return min(limites) if limites else None

    def _conexion(self):
        db=sqlite3.connect(self.libro,timeout=10)
        db.execute('CREATE TABLE IF NOT EXISTS extractos(obra TEXT NOT NULL,huella TEXT NOT NULL,palabras INTEGER NOT NULL CHECK(palabras>0),PRIMARY KEY(obra,huella))')
        return db

    def reservar(self,extractos):
        """Reserva atómica conservadora antes de la red; fallo de red no la deshace.

        Se descuenta texto nuevo por hash; ventanas solapadas diferentes se cuentan
        enteras. No contar repetición exacta evita agotar al validar la misma cita.
        """
        db=self._conexion()
        try:
            db.execute('BEGIN IMMEDIATE')
            for d,t in extractos:
                limite=self.limite(d)
                if limite is None:continue
                sha=d['archivo_sha256'];h=hashlib.sha256(t.encode()).hexdigest()
                if db.execute('SELECT 1 FROM extractos WHERE obra=? AND huella=?',(sha,h)).fetchone():continue
                usados=db.execute('SELECT coalesce(sum(palabras),0) FROM extractos WHERE obra=?',(sha,)).fetchone()[0]
                if usados+palabras(t)>limite:raise PermisoDenegado('Límite acumulado de extractos de la obra agotado; no se envía el contexto.')
                db.execute('INSERT INTO extractos VALUES(?,?,?)',(sha,h,palabras(t)))
            db.commit()
        finally:db.close()  # rollback automático de cualquier reserva parcial

    def disponible(self,d,textos):
        """Preselección sin reservar. La reserva transaccional sigue siendo obligatoria."""
        if d.get('saldo_previo_no_certificado'):return False
        limite=self.limite(d)
        if limite is None:return True
        db=self._conexion()
        try:
            previos=dict(db.execute('SELECT huella,palabras FROM extractos WHERE obra=?',(d['archivo_sha256'],)))
        finally:db.close()
        nuevos={hashlib.sha256(t.encode()).hexdigest():palabras(t) for t in textos}
        return sum(previos.values())+sum(n for h,n in nuevos.items() if h not in previos)<=limite

    def validar_salida(self,evidencias,recuperador,reservar=False):
        """Releer decisiones y originales; no confiar en flags, textos ni títulos recibidos."""
        self.recargar();salida=[];consumo=Counter();consumo_palabras=Counter();reservas=[]
        if len(evidencias)>4:raise PermisoDenegado('Demasiados extractos en contexto.')
        for e in evidencias:
            eid=e.get('id');t=e.get('texto')
            if not isinstance(eid,str) or not re.fullmatch(r'D[1-9][0-9]*',eid) or not isinstance(t,str):raise PermisoDenegado('Identidad documental inválida.')
            cid=int(eid[1:]);f=recuperador._filas([cid]).get(cid)
            if not f:raise PermisoDenegado('El fragmento no está vigente.')
            # Identidad obtenida de SQLite/recuperador, nunca del payload ni del LLM.
            ref=f['referencia'];d=self.documento(ref['archivo_sha256'],f['documento_id'],ref['fuente_id'])
            if not d or not d['groq_extractos'] or not d['recuperacion_textual']:raise PermisoDenegado('Documento no autorizado para transmisión remota.')
            if d.get('saldo_previo_no_certificado'):raise PermisoDenegado('Saldo histórico de extractos no certificado; transmisión bloqueada.')
            if hashlib.sha256(f['texto'].encode()).hexdigest()!=f['sha256_texto']:raise PermisoDenegado('El texto original no coincide con su huella.')
            if t not in f['texto'] or not narrativo_propio(t):raise PermisoDenegado('Extracto no literal o excluido por política.')
            consumo[ref['archivo_sha256']]+=len(t)
            if consumo[ref['archivo_sha256']]>d['max_caracteres_por_consulta']:raise PermisoDenegado('Exceso de contexto por documento.')
            consumo_palabras[ref['archivo_sha256']]+=palabras(t)
            if consumo_palabras[ref['archivo_sha256']]>=d['palabras_obra']:raise PermisoDenegado('No se envían obras completas, incluso si son breves.')
            autor=d.get('autor_atribucion') or ref.get('autor') or ref.get('autores') or d['institucion']
            canon={'id':eid,'texto':t,'titulo':d['titulo'],'fuente':d['fuente_id'],
                'atribucion':autor,'url':d['url_original'],'licencia':d['licencia'],'condiciones':d['condicion']}
            # Contexto editorial canónico, obtenido de SQLite, nunca del payload.
            if f.get('seccion'):canon['seccion']=f['seccion']
            if 'avisos_respuesta' in d:canon['avisos_respuesta']=d['avisos_respuesta']
            salida.append(canon);reservas.append((d,t))
        if reservar:self.reservar(reservas)
        return salida
