"""Contratos técnicos de interpretación y contexto; no se llama a Qwen."""
import sqlite3
import json
import unittest
import httpx
from types import SimpleNamespace
from unittest.mock import patch
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.cuantitativo import Cuantitativo
from memoria_economica.rag.motor.facetas import aspectos
from memoria_economica.rag.recuperacion.federada import contexto
from test_motor import plan


class TestFase18(unittest.TestCase):
    def test_embedding_qwen_protocolo_y_normalizacion_sin_generador(self):
        from memoria_economica.rag.recuperacion.modelo_ollama import ModeloQwenEmbedding
        calls=[]
        def responder(request):
            calls.append(request.url.path)
            if request.url.path=='/api/tags':return httpx.Response(200,json={'models':[{'name':'qwen3-embedding:4b','digest':'fixture'}]})
            self.assertEqual(request.url.path,'/api/embed');payload=json.loads(request.content)
            self.assertFalse(payload['truncate']);self.assertEqual(payload['keep_alive'],-1)
            if len(calls)==2:self.assertEqual(payload['input'],['Título y texto original.'])
            else:self.assertTrue(payload['input'][0].startswith('Instruct: '));self.assertIn('\nQuery: ',payload['input'][0])
            return httpx.Response(200,json={'embeddings':[[3,4,0]],'prompt_eval_count':7})
        model=ModeloQwenEmbedding({'modelo':'qwen3-embedding:4b','digest':'fixture','dimension':3},transporte=httpx.MockTransport(responder));self.addCleanup(model.cerrar)
        model.comprobar();v=model.representar(['Título y texto original.']);self.assertAlmostEqual(float((v*v).sum()),1,places=6)
        model.consulta('Pregunta económica desconocida');self.assertNotIn('/api/chat',calls);self.assertNotIn('/api/generate',calls)

    def test_embedding_qwen_rechaza_vector_incompatible(self):
        from memoria_economica.rag.recuperacion.modelo_ollama import ModeloQwenEmbedding
        model=ModeloQwenEmbedding({'modelo':'qwen3-embedding:4b','digest':'fixture','dimension':3},transporte=httpx.MockTransport(lambda r:httpx.Response(200,json={'embeddings':[[1,2]]})))
        self.addCleanup(model.cerrar)
        with self.assertRaises(ValueError):model.representar(['Texto'])

    def motor(self):
        m=MotorLocal.__new__(MotorLocal)
        m.catalogo=SimpleNamespace(alias={'desempleo':{'desempleo'},'tasa de desempleo':{'desempleo'},'inflacion':{'inflacion'},'pib real':{'pib_real'}},fuentes_solicitadas=lambda *a:[])
        m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:[{'territorio_id':'FRA','nombre':'France'},{'territorio_id':'ITA','nombre':'Italy'}]))
        m.cuantitativo=SimpleNamespace(ultimo_anio=lambda p:'2024')
        return m

    def test_indicadores_distintos_y_alias_anidados(self):
        p=self.motor().interpretar_local('Compara inflación y tasa de desempleo en Francia entre 2011 y 2018')
        self.assertEqual(p.indicadores,['desempleo','inflacion']);self.assertEqual((p.desde,p.hasta),('2011','2018'))

    def test_extremo_abierto_no_se_convierte_en_un_solo_dato(self):
        m=self.motor();p=m.interpretar_local('Muestra la evolución del PIB de Francia desde 1987 hasta la actualidad')
        self.assertEqual((p.desde,p.hasta),('1987','2024'));self.assertEqual(p.indicadores,['pib_real'])
        self.assertEqual(p.operacion,'serie');self.assertTrue(p.grafico);self.assertIn('2024',m._intervalo_interpretado)

    def test_crisis_entre_paises_no_equivale_a_solo_un_anio(self):
        p=self.motor().interpretar_local('Compara las consecuencias de la crisis ocurrida en 2001 para Francia e Italia')
        self.assertEqual(p.intencion,'mixta');self.assertEqual(set(p.indicadores),{'pib_crecimiento','desempleo'})
        self.assertEqual((p.desde,p.hasta),('2000','2006'))

    def test_anio_de_dato_explicito_se_conserva(self):
        p=self.motor().interpretar_local('Compara la tasa de desempleo en 2011 en Francia e Italia y explica la crisis')
        self.assertEqual((p.desde,p.hasta),('2011','2011'))

    def test_ultimo_dato_excluye_prevision_nulos_y_futuro(self):
        db=sqlite3.connect(':memory:');self.addCleanup(db.close)
        db.execute('CREATE TABLE observaciones_vigentes(serie_id INTEGER,periodo_inicio TEXT,valor_decimal TEXT,estado TEXT)')
        db.executemany('INSERT INTO observaciones_vigentes VALUES(?,?,?,?)',[(1,'2021-01-01','2','observado'),(1,'2024-01-01','3','estimado'),(1,'2025-01-01','9','prevision'),(1,'2026-01-01',None,'observado'),(1,'2090-01-01','7','observado')])
        c=Cuantitativo(SimpleNamespace(_db=db),None)
        with patch.object(c,'seleccionar',return_value=({'serie_id':1},'')):
            self.assertEqual(c.ultimo_anio(plan()),'2024')

    def test_facetas_no_inventan_fechas_ni_hechos(self):
        a=aspectos('Explica las causas y políticas adoptadas durante el acontecimiento')
        self.assertEqual({x['id'] for x in a},{'causas','politicas'})
        a=aspectos('Compara las crisis de 1987 y 1998')
        self.assertIn('periodo:1987',{x['id'] for x in a});self.assertNotIn('1998',a[0]['consulta'])

    def test_cobertura_no_queda_monopolizada_por_el_ranking_global(self):
        cause='The original document describes causes and factors affecting economic production and international economic activity during a historical period.'
        policy='The original document describes policies adopted by the authorities to address the economic difficulties, without claiming their eventual success.'
        def row(i,text,label):return {'fragmento_id':i,'documento_id':i,'texto':text,'_aspectos':[label],'referencia':{'archivo_sha256':str(i),'fuente_id':'fixture'}}
        rows=[row(1,cause,'causas'),row(2,cause+' Further discussion.','causas'),row(3,policy,'politicas')]
        permiso={'llm_local_extractos':True,'groq_extractos':False,'recuperacion_textual':True,'max_caracteres_por_consulta':1800}
        c=SimpleNamespace(policy=SimpleNamespace(documento=lambda *a:permiso,disponible=lambda *a:True))
        tokenizer=SimpleNamespace(encode=lambda text,**kw:text.split())
        ev=contexto('causas y políticas',rows,c,tokenizer,count=2,prioridades=aspectos('causas y políticas'))
        self.assertEqual([x['fragmento_id'] for x in ev],[1,3])
        for e in ev:self.assertEqual(rows[e['fragmento_id']-1]['texto'][e['offset_extracto_inicio']:e['offset_extracto_fin']],e['texto'])
        permiso['llm_local_extractos']=False
        self.assertEqual(contexto('causas y políticas',rows,c,tokenizer,count=2),[])

    def test_preparar_no_precarga_ni_genera_con_ollama(self):
        m=MotorLocal.__new__(MotorLocal);calls=[]
        m.cliente=SimpleNamespace(comprobar=lambda **kw:calls.append(kw))
        m.recuperador=SimpleNamespace(modelo=SimpleNamespace(consulta=lambda q:None))
        m.contexto=SimpleNamespace(config={'federada':True},_corpus_federado=SimpleNamespace(policy=object()))
        with patch('memoria_economica.rag.motor.local.MotorRAG.preparar'):m.preparar()
        self.assertEqual(calls,[{}])


if __name__=='__main__':unittest.main()
