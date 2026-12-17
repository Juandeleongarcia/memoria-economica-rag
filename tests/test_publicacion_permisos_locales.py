"""Regresión fase 23: mismo registro local para generación, historial y navegador."""
import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from uuid import uuid4
from fastapi.testclient import TestClient
from memoria_economica.backend.app import crear_app
from memoria_economica.backend.publicacion import publicar_respuesta
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from memoria_economica.rag.motor.esquemas import Respuesta
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.motor.servicio import ServicioRAG

TEXTO='La fuente sintética explica una reforma económica y sus consecuencias sobre la producción. El texto se conserva sin alterar el documento original.'
SHA='c'*64
DID=1031140705774280066
FID=8576943575238105600


class TestPublicacionLocal(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'.cache');self.addCleanup(self.tmp.cleanup)
        self.ruta=Path(self.tmp.name)/'permisos.json'
        self.d={'archivo_sha256':SHA,'documento_id':DID,'fuente_id':'wikipedia_es_1','titulo':'Artículo sintético',
                'institucion':'Wikipedia','url_original':'https://es.wikipedia.org/w/index.php?oldid=123',
                'licencia':'CC BY-SA 4.0','condicion':'Colaboradores de Wikipedia; revisión 123; CC BY-SA 4.0.',
                'justificacion':'Fixture de permiso local, sin autorización remota.','perfil_verificado':'fixture',
                'groq_extractos':False,'local_extractos':True,'recuperacion_textual':True,'llm_local_extractos':True,
                'max_caracteres_por_consulta':1800,'palabras_obra':1000}
        self.guardar()
        self.policy=PoliticaPermisos(self.ruta,Path(self.tmp.name)/'cuotas.sqlite3')
        ref={'documento_id':DID,'fuente_id':self.d['fuente_id'],'archivo_sha256':SHA,'titulo':self.d['titulo'],
             'url':self.d['url_original'],'url_revision':self.d['url_original'],'revision_id':123,
             'revision_fecha':'2026-12-17','atribucion':'Colaboradores de Wikipedia','licencia':'CC BY-SA 4.0',
             'licencia_url':'https://creativecommons.org/licenses/by-sa/4.0/'}
        self.f={'fragmento_id':FID,'documento_id':DID,'texto':TEXTO,'sha256_texto':hashlib.sha256(TEXTO.encode()).hexdigest(),'referencia':ref}
        self.rec=SimpleNamespace(_filas=lambda ids:{FID:self.f} if FID in ids else {})
        self.respuesta=Respuesta(conversacion_id=str(uuid4()),consulta_id=str(uuid4()),pregunta='Consulta sintética',
            respuesta='Síntesis respaldada [D'+str(FID)+']',estado='parcial',referencias=[{'evidencia_id':'D'+str(FID),'fragmento_id':FID,'texto':TEXTO,'referencia':ref}])

    def guardar(self):self.ruta.write_text(json.dumps({'version':2,'documentos':{SHA:self.d}}),encoding='utf-8')
    def publicar(self,r=None):return publicar_respuesta(r or self.respuesta,politica=self.policy,recuperador=self.rec)

    def test_publicacion_nueva_conserva_texto_revision_y_licencia(self):
        r=self.publicar();self.assertEqual(r.respuesta,self.respuesta.respuesta)
        self.assertEqual(r.referencias[0]['texto'],TEXTO)
        self.assertEqual(r.referencias[0]['referencia']['url_revision'],self.d['url_original'])
        self.assertEqual(r.referencias[0]['referencia']['atribucion'],'Colaboradores de Wikipedia')
        self.assertEqual(r.referencias[0]['licencia'],'CC BY-SA 4.0')
        self.assertFalse(r.referencias[0]['enviado_a_groq'])

    def test_historial_json_int64_sin_perdida(self):
        r=Respuesta.model_validate_json(self.respuesta.model_dump_json())
        self.assertIsInstance(r.referencias[0]['fragmento_id'],str)
        self.assertEqual(self.publicar(r).respuesta,self.respuesta.respuesta)
        self.assertIsNotNone(self.policy.documento(SHA,str(DID),self.d['fuente_id']))
        self.assertIsNone(self.policy.documento(SHA,True,self.d['fuente_id']))

    def test_revocacion_local_real_bloquea_sintesis_y_texto(self):
        self.d['llm_local_extractos']=False;self.guardar()
        r=self.publicar();self.assertEqual(r.estado,'error_tecnico')
        self.assertNotIn(TEXTO,r.model_dump_json());self.assertNotIn('Síntesis respaldada',r.respuesta)

    def test_id_sha_y_texto_manipulados_no_se_autorizan_por_prefijo(self):
        for campo,valor in [('documento_id',1),('archivo_sha256','d'*64),('fuente_id','wikipedia_es_otra')]:
            r=self.respuesta.model_copy(deep=True);r.referencias[0]['referencia'][campo]=valor
            self.assertEqual(self.publicar(r).estado,'error_tecnico')
        r=self.respuesta.model_copy(deep=True);r.referencias[0]['texto']='Texto ajeno al fragmento'
        self.assertEqual(self.publicar(r).estado,'error_tecnico')
        r=self.respuesta.model_copy(deep=True);r.referencias[0]['evidencia_id']='D1'
        self.assertEqual(self.publicar(r).estado,'error_tecnico')

    def test_sin_registro_activo_no_acepta_permiso_del_payload(self):
        r=self.respuesta.model_copy(deep=True);r.referencias[0]['permiso']=self.d
        self.assertEqual(publicar_respuesta(r).estado,'error_tecnico')

    def test_api_nueva_guardada_y_revocacion_sin_llm(self):
        owner=self
        def fabrica():
            h=Conversaciones(':memory:')
            class Motor:
                contexto=SimpleNamespace(politica=owner.policy)
                recuperador=owner.rec
                conversaciones=h
                def preguntar(self,cid,sid,pregunta):
                    r=owner.respuesta.model_copy(deep=True);r.conversacion_id=cid;r.pregunta=pregunta
                    h.guardar(cid,sid,pregunta,None,r);return r
                def cerrar(self):h.cerrar()
            return Motor()
        with TestClient(crear_app(ServicioRAG(fabrica))) as client:
            cid=client.post('/api/conversaciones').json()['conversacion_id']
            r=client.post('/api/preguntas',json={'conversacion_id':cid,'solicitud_id':str(uuid4()),'pregunta':'Consulta sintética'})
            self.assertEqual(r.status_code,200);self.assertEqual(r.json()['estado'],'parcial')
            url=f"/api/conversaciones/{cid}/consultas/{r.json()['consulta_id']}"
            self.assertEqual(client.get(url).json()['respuesta'],owner.respuesta.respuesta)
            refs=client.get(url+'/referencias').json()['referencias'];self.assertEqual(int(refs[0]['referencia']['revision_id']),123)
            self.d['local_extractos']=False;self.d['llm_local_extractos']=False;self.guardar()
            self.assertEqual(client.get(url).json()['estado'],'error_tecnico')


if __name__=='__main__':unittest.main()
