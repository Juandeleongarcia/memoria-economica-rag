"""Permisos heredados y ajuste literal al cupo; no evalúa calidad del LLM."""
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from diagnosticar_fase13 import permiso,contexto


class TestFase13(unittest.TestCase):
    def policy(self,flag=None):
        p={'groq_extractos':True,'recuperacion_textual':True,'max_caracteres_por_consulta':500}
        if flag is not None:p['llm_local_extractos']=flag
        return SimpleNamespace(policy=SimpleNamespace(documento=lambda *a:p,disponible=lambda *a:True))

    def row(self,text,fid):
        return {'fragmento_id':fid,'documento_id':1,'texto':text,
                'referencia':{'archivo_sha256':'test','fuente_id':'fixture','titulo':'Documento fixture'}}

    def test_permiso_heredado_y_denegacion_explicita(self):
        row=self.row('Texto',1)
        self.assertIsNotNone(permiso(self.policy(),row))
        self.assertIsNone(permiso(self.policy(False),row))

    def test_ajuste_no_amplia_cupo_ni_reescribe(self):
        first=('A reform changed the institutions and improved economic coordination. '*3).strip()
        second=('High tariffs reduced competition and raised domestic prices. '*6).strip()
        rows=[self.row(first,1),self.row(second,2)]
        tokenizer=SimpleNamespace(encode=lambda text,**kwargs:text.split())
        plain=contexto('economic competition',rows,self.policy(),tokenizer,budget=900)
        fitted=contexto('economic competition',rows,self.policy(),tokenizer,budget=900,ajustar_cupo=True)
        self.assertEqual(len(plain),1);self.assertEqual(len(fitted),2)
        self.assertLessEqual(sum(len(e['texto']) for e in fitted),500)
        for e in fitted:
            original=rows[e['fragmento_id']-1]['texto']
            self.assertEqual(original[e['offset_extracto_inicio']:e['offset_extracto_fin']],e['texto'])


if __name__=='__main__':unittest.main()
