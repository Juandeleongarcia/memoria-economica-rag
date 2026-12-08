"""Contratos web y explorador con SQLite sintético; cero Groq y cero corpus real."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from memoria_economica.backend.app import crear_app
from memoria_economica.backend.explorador import Explorador,tabla_csv,publico
from memoria_economica.backend.publicacion import publicar_respuesta
from memoria_economica.rag.almacenamiento.tipos import Registro,unidad
from memoria_economica.rag.almacenamiento.consultas import EvidenciaInsuficiente,SeleccionAmbigua
from memoria_economica.rag.almacenamiento.calculos import SeriesIncompatibles
from memoria_economica.rag.motor.esquemas import Respuesta
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.motor.servicio import ServicioRAG
import test_almacenamiento as fixtures

RAIZ=Path(__file__).resolve().parents[1]
tempfile.tempdir=str(RAIZ/'.cache')


class TestExploradorWeb(unittest.TestCase):
    def setUp(self):
        self.f=fixtures.Persistencia();self.f.setUp();self.addCleanup(self.f.tearDown)
        u=unidad('Índice sintético',magnitud='indice',precios='no_aplica',ajuste_ppa='no')
        r=lambda t,y,v,estado='observado':Registro(t,str(y),'INDICE_WEB',v,'prueba.csv',{'fila':y},nombre='Índice de prueba',unidad=u,estado=estado)
        self.f.ejecutar([r('ESP',1900,'1.000000000000000001'),r('ESP',1901,None),r('ESP',1902,'3','prevision'),r('FRA',1900,'4'),r('FRA',1902,'5')])
        self.e=Explorador(Path(self.f.tmp.name)/'test.sqlite3');self.addCleanup(self.e.cerrar)
        self.ids={r['territorio_id']:r['serie_id'] for r in self.f.db.execute("SELECT territorio_id,serie_id FROM series WHERE fuente_id='prueba'")}
        self.ind=self.f.db.execute("SELECT indicador_id FROM series WHERE fuente_id='prueba' LIMIT 1").fetchone()[0]

    def test_decimales_exactos_ids_y_ausentes(self):
        r=self.e.consultar([self.ids['ESP']],1900,1902)
        f=r['tablas'][0]['filas'];self.assertEqual(f[0]['valor'],'1.000000000000000001')
        self.assertIsNone(f[1]['valor']);self.assertEqual(len(f),3)
        self.assertIsNone(f[1]['observacion_id']);self.assertEqual(f[2]['estado'],'sin_dato_en_filtro')
        self.assertIsInstance(f[0]['observacion_id'],str);self.assertEqual(r['llamadas_groq'],0)
        self.assertNotIn('ruta_local',json.dumps(r));self.assertFalse(r['tablas'][0]['exportable'])

    def test_previsiones_solo_por_solicitud_explicita(self):
        r=self.e.consultar([self.ids['ESP']],1900,1902,True)
        self.assertEqual(r['tablas'][0]['filas'][-1]['estado'],'prevision')
        self.assertEqual(len(r['tablas'][0]['filas']),3)

    def test_comparacion_compatible_y_rechazo_metodologico(self):
        self.assertEqual(len(self.e.consultar(list(self.ids.values()),1900,1902)['tablas']),2)
        self.f.db.execute("UPDATE series SET ajuste_estacional='OTRO' WHERE serie_id=?",(self.ids['FRA'],))
        with self.assertRaises(SeriesIncompatibles):self.e.consultar(list(self.ids.values()),1900,1902)

    def test_no_inyecta_sql_en_filtros(self):
        self.assertEqual(self.e.series("' OR 1=1--",self.ind)['resultados'],[])
        self.assertEqual(self.e.catalogo('indicadores',q="%_';DROP TABLE series;--")['resultados'],[])
        self.assertTrue(self.e.series('ESP',self.ind)['resultados'])

    def test_fuentes_filtradas_por_indicador_y_disponibilidad(self):
        self.assertEqual(len(self.e.catalogo('fuentes',territorio='ESP',indicador=self.ind)['resultados']),1)
        d=self.e.disponibilidad(self.ids['ESP']);self.assertEqual(d['observaciones'],1)
        self.assertFalse(d['continuidad_garantizada']);self.assertFalse(d['previsiones_incluidas'])

    def test_duplicados_y_intervalo_invertido_rechazados(self):
        with self.assertRaises(SeleccionAmbigua):self.e.consultar([self.ids['ESP']]*2,1900,1902)
        with self.assertRaises(SeleccionAmbigua):self.e.consultar([self.ids['ESP']],1902,1900)

    def test_limite_600_antes_de_materializar(self):
        # La consulta COUNT real verifica el límite sobre filas persistidas.
        from datetime import date,timedelta
        u=unidad('Índice sintético',magnitud='indice',precios='no_aplica')
        datos=[Registro('ESP',str(date(2000,1,1)+timedelta(days=i)),'DIARIA','1','prueba.csv',{'fila':i},frecuencia='D',unidad=u) for i in range(601)]
        self.f.f['metodologia']='Edición diaria sintética';self.f.ejecutar(datos)
        sid=self.f.db.execute("SELECT serie_id FROM series WHERE activo=1 AND codigo_original='DIARIA'").fetchone()[0]
        with self.assertRaises(SeleccionAmbigua):self.e.consultar([sid],2000,2002)


class TestProteccionesWeb(unittest.TestCase):
    def test_csv_permiso_y_formula(self):
        with self.assertRaises(PermissionError):tabla_csv({'filas':[{'fuente_id':'gmd_2026_09','valor':'3'}]})
        datos=tabla_csv({'filas':[{'fuente_id':'mpd_2023','periodo':'1900','valor':'-1.0000000000000001','unidad':'=HYPERLINK("bad")'}]})
        texto=datos.decode('utf-8-sig');self.assertIn('-1.0000000000000001',texto);self.assertIn("'=HYPERLINK",texto);self.assertIn('CC BY 4.0',texto)

    def test_proyeccion_sin_rutas_ids_seguros(self):
        r=publico({'observacion_id':918304646111016882,'ruta_local':'privado','filas':[{'serie_id':918304646111016883}]})
        self.assertNotIn('ruta_local',r);self.assertEqual(r['filas'][0]['serie_id'],'918304646111016883')

    def test_respuesta_guardada_revocada_no_expone_texto_ni_sintesis(self):
        r=Respuesta(conversacion_id='c',consulta_id='q',pregunta='p',respuesta='Síntesis antigua privada',estado='suficiente',referencias=[{'evidencia_id':'D1','texto':'Contenido privado de una versión no revisada','referencia':{'documento_id':1,'archivo_sha256':'a'*64,'fuente_id':'desconocida','titulo':'Bibliografía'}}])
        publicado=publicar_respuesta(r);j=publicado.model_dump_json()
        self.assertNotIn('Contenido privado',j);self.assertNotIn('Síntesis antigua',j);self.assertEqual(publicado.estado,'error_tecnico')

    def test_estaticos_permitidos_y_cabeceras(self):
        with TestClient(crear_app(ServicioRAG(lambda:None))) as c:
            self.assertEqual(c.get('/').status_code,200)
            self.assertEqual(c.get('/static/app.js').status_code,200)
            for url in ['/.env','/static/.env','/static/../.env','/static/%2e%2e%2f.env','/frontend/README.md','/data/processed/memoria_economica.sqlite3']:
                self.assertEqual(c.get(url).status_code,404,url)
            r=c.get('/api/salud');self.assertEqual(r.headers['Cache-Control'],'no-store')
            self.assertIn("connect-src 'self'",r.headers['Content-Security-Policy']);self.assertNotIn('unsafe-eval',r.headers['Content-Security-Policy'])

    def test_contratos_acotados_antes_de_llm(self):
        with TestClient(crear_app(ServicioRAG(lambda:None))) as c:
            for body in [{'serie_ids':['1']*5,'desde':1900,'hasta':2000},{'serie_ids':['1'],'desde':1800,'hasta':2000},{'serie_ids':['1 OR 1=1'],'desde':1900,'hasta':2000}]:
                self.assertEqual(c.post('/api/explorador/consulta',json=body).status_code,422)
            self.assertEqual(c.get('/api/explorador/catalogo/indicadores?limite=99999').status_code,422)
            self.assertEqual(c.get('/api/explorador/catalogo/noexiste').status_code,422)

    def test_papelera_aislada_y_restauracion(self):
        with tempfile.TemporaryDirectory() as d:
            h=Conversaciones(Path(d)/'historial.sqlite3')
            try:
                cid=h.nueva()['conversacion_id'];qid=str(uuid4());r=Respuesta(conversacion_id=cid,consulta_id=qid,pregunta='Prueba aislada',respuesta='r',estado='suficiente')
                h.guardar(cid,str(uuid4()),r.pregunta,None,r);h.borrar(cid)
                self.assertFalse(h.listar());self.assertEqual(h.listar(True)[0]['conversacion_id'],cid)
                with self.assertRaises(KeyError):h.recuperar(cid,qid)
                h.restaurar(cid);self.assertEqual(h.recuperar(cid,qid).pregunta,'Prueba aislada')
                h.borrar(cid);h.db.execute('UPDATE papelera SET eliminada=0');h.db.commit();h.purgar();self.assertFalse(h.listar(True))
            finally:h.cerrar()


if __name__=='__main__':unittest.main()
