"""Estado privado separado del corpus; historial acotado e idempotencia por solicitud."""
from __future__ import annotations

import hashlib
import json
import sqlite3
import time
from uuid import uuid4
from ..ingesta.adquisicion import RAIZ
from .esquemas import Respuesta


class Conversaciones:
    def __init__(self, ruta=None):
        ruta = ruta or RAIZ/'data/processed/conversaciones.sqlite3'
        self.db = sqlite3.connect(ruta)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript('''
        CREATE TABLE IF NOT EXISTS conversaciones(id TEXT PRIMARY KEY, creada REAL NOT NULL, actualizada REAL NOT NULL);
        CREATE TABLE IF NOT EXISTS turnos(consulta_id TEXT PRIMARY KEY, conversacion_id TEXT NOT NULL REFERENCES conversaciones(id) ON DELETE CASCADE,
          solicitud_id TEXT NOT NULL, hash_pregunta TEXT NOT NULL, pregunta TEXT NOT NULL, plan TEXT, respuesta TEXT NOT NULL, creado REAL NOT NULL,
          UNIQUE(conversacion_id,solicitud_id));
        CREATE INDEX IF NOT EXISTS turnos_conversacion ON turnos(conversacion_id,creado);
        CREATE TABLE IF NOT EXISTS eventos(evento_id INTEGER PRIMARY KEY,conversacion_id TEXT NOT NULL REFERENCES conversaciones(id) ON DELETE CASCADE,
          solicitud_id TEXT NOT NULL,estado TEXT NOT NULL,metricas TEXT NOT NULL,creado REAL NOT NULL);
        ''')
        self.purgar()

    def cerrar(self):self.db.close()

    def purgar(self):
        # Política documentada: siete días y cien conversaciones, veinte turnos cada una.
        self.db.execute('DELETE FROM conversaciones WHERE actualizada<?',(time.time()-7*86400,))
        self.db.execute('DELETE FROM conversaciones WHERE id IN (SELECT id FROM conversaciones ORDER BY actualizada DESC LIMIT -1 OFFSET 100)')
        self.db.commit()

    def nueva(self):
        self.purgar()
        identificador=str(uuid4());ahora=time.time()
        self.db.execute('INSERT INTO conversaciones VALUES (?,?,?)',(identificador,ahora,ahora));self.db.commit()
        return {'conversacion_id':identificador}

    def existe(self, cid):
        return self.db.execute('SELECT 1 FROM conversaciones WHERE id=?',(cid,)).fetchone() is not None

    def borrar(self,cid):
        if not self.existe(cid):raise KeyError('Conversación inexistente')
        self.db.execute('DELETE FROM conversaciones WHERE id=?',(cid,));self.db.commit()

    def historial(self,cid):
        if not self.existe(cid):raise KeyError('Conversación inexistente')
        return [{'consulta_id':r[0],'pregunta':r[1],'estado':json.loads(r[2])['estado']} for r in self.db.execute('SELECT consulta_id,pregunta,respuesta FROM turnos WHERE conversacion_id=? ORDER BY creado DESC LIMIT 20',(cid,))][::-1]

    def anterior(self,cid):
        # Solo el plan del último turno exitoso y pregunta. Nunca la prosa del asistente.
        r=self.db.execute('SELECT pregunta,plan FROM turnos WHERE conversacion_id=? AND plan IS NOT NULL ORDER BY creado DESC LIMIT 1',(cid,)).fetchone()
        return {'pregunta_anterior':r[0], 'parametros_anteriores':json.loads(r[1])} if r else None

    def repetida(self,cid,sid,pregunta):
        if not self.existe(cid):raise KeyError('Conversación inexistente')
        r=self.db.execute('SELECT hash_pregunta,respuesta FROM turnos WHERE conversacion_id=? AND solicitud_id=?',(cid,sid)).fetchone()
        if not r:return None
        if r[0]!=hashlib.sha256(pregunta.encode()).hexdigest():raise ValueError('Solicitud reutilizada con otra pregunta')
        respuesta=Respuesta.model_validate_json(r[1]);respuesta.metricas['idempotencia']=True
        respuesta.metricas['numero_llamadas_red_ultimo_intento']=0
        return respuesta

    def guardar(self,cid,sid,pregunta,plan,respuesta):
        # Registro de intentos y errores, incluso cuando aún no hay turno definitivo.
        self.db.execute('INSERT INTO eventos(conversacion_id,solicitud_id,estado,metricas,creado) VALUES (?,?,?,?,?)',
            (cid,sid,respuesta.estado,json.dumps(respuesta.metricas,ensure_ascii=False),time.time()))
        self.db.execute('DELETE FROM eventos WHERE evento_id NOT IN (SELECT evento_id FROM eventos ORDER BY evento_id DESC LIMIT 1000)')
        self.db.commit()
        # Errores técnicos/cuota no quedan cacheados: permiten reintentar sin falso éxito.
        if respuesta.estado in ('error_tecnico','limite_uso'):return
        self.db.execute('INSERT INTO turnos VALUES (?,?,?,?,?,?,?,?)', (respuesta.consulta_id,cid,sid,hashlib.sha256(pregunta.encode()).hexdigest(),pregunta,plan.model_dump_json() if plan else None,respuesta.model_dump_json(),time.time()))
        self.db.execute('UPDATE conversaciones SET actualizada=? WHERE id=?',(time.time(),cid))
        self.db.execute('DELETE FROM turnos WHERE conversacion_id=? AND consulta_id NOT IN (SELECT consulta_id FROM turnos WHERE conversacion_id=? ORDER BY creado DESC LIMIT 20)',(cid,cid))
        self.db.commit()

    def recuperar(self,cid,qid):
        r=self.db.execute('SELECT respuesta FROM turnos WHERE conversacion_id=? AND consulta_id=?',(cid,qid)).fetchone()
        if not r:raise KeyError('Consulta inexistente en esta conversación')
        return Respuesta.model_validate_json(r[0])
