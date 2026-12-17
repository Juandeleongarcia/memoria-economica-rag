"""Conexión y respaldo con vectores sintéticos; no llama a Ollama."""
import unittest
from collections import OrderedDict
from types import SimpleNamespace
from unittest.mock import Mock
import faiss
import numpy as np
from memoria_economica.rag.recuperacion.refuerzo_qwen import RefuerzoQwen
from memoria_economica.rag.recuperacion.federada import fusion


class TestRefuerzoQwen(unittest.TestCase):
    def crear(self):
        r=RefuerzoQwen.__new__(RefuerzoQwen);v=np.zeros((2,1024),dtype='float32');v[0,0]=1;v[1,1]=1
        r.index=faiss.IndexIDMap2(faiss.IndexFlatIP(1024));r.index.add_with_ids(v,np.array([11,22],dtype='int64'))
        r.ids={11,22};r.documentos=2;r.modelo='qwen3-embedding:0.6b';r.cache=OrderedDict();r.reintentar=0;r.ultima={}
        r.client=SimpleNamespace(comprobar=Mock(),consulta=Mock(return_value=v[1:2]),cerrar=Mock())
        return r

    def test_busqueda_ids_elegibles_cache_y_rrf(self):
        r=self.crear();self.assertEqual(r.buscar('texto técnico',{22}),[22]);self.assertEqual(r.buscar('texto técnico',{22}),[22])
        self.assertEqual(r.client.consulta.call_count,1);self.assertTrue(r.ultima['cache_consulta'])
        self.assertEqual(fusion([[11,22],[22],[]]),[22,11])
        self.assertEqual(r.buscar('texto técnico',set()),[])

    def test_fallo_continua_con_e5_sin_reintentos_redundantes(self):
        r=self.crear();r.client.consulta.side_effect=TimeoutError()
        self.assertEqual(r.buscar('texto técnico',{11,22}),[]);self.assertFalse(r.estado()['activo'])
        self.assertEqual(r.buscar('texto técnico',{11,22}),[]);self.assertEqual(r.client.consulta.call_count,1)
        self.assertEqual(fusion([[11,22],[],[22]]),fusion([[11,22],[22]]))

if __name__=='__main__':unittest.main()
