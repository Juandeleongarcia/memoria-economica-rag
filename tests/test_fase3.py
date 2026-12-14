"""Contratos de preservación y presupuesto; sin red ni generación."""
import unittest
import numpy as np
from memoria_economica.rag.recuperacion.modelo import ModeloE5
from memoria_economica.rag.almacenamiento.estructura_documental import normalizar_busqueda,por_parrafos
from memoria_economica.rag.motor.pasajes import seleccionar


class TestFase3(unittest.TestCase):
    def test_cache_vector_no_se_puede_alterar_desde_fuera(self):
        m=ModeloE5.__new__(ModeloE5);calls=[]
        def encode(*a,**k):calls.append(True);return np.ones((1,384),dtype='float32')
        m.representar=encode;a=m.consulta('economía');a[:]=0
        self.assertEqual(float(m.consulta('economía')[0,0]),1);self.assertEqual(len(calls),1)

    def test_busqueda_no_inventa_palabras_compuestas(self):
        t='A well-\nknown co-\noperation.'
        self.assertEqual(normalizar_busqueda(t),'A well- known co- operation.')
        self.assertEqual(normalizar_busqueda('re\u00ad\nconstruction'),'reconstruction')

    def test_parrafos_conservan_palabras_referencias_y_limite(self):
        text='Una economía crece con inversión y productividad.\n\nOtra economía atraviesa una contracción del empleo.'
        result=list(por_parrafos(text,3,7,'Título de prueba'))
        self.assertEqual(len(result),2)
        for p in result:
            self.assertEqual(p['texto_original'],text[p['offset_inicio']:p['offset_fin']]);self.assertEqual(p['pagina'],7)
            self.assertLessEqual(p['tokens'],448)
        self.assertEqual(result,list(por_parrafos(text,3,7,'Título de prueba')))

    def test_presupuesto_no_corta_oraciones_ni_cambia_decimales(self):
        s='La tasa fue 3.5 por ciento durante el periodo señalado.'
        t='El comercio exterior contribuyó a la expansión de la economía.'
        selected,meta=seleccionar('comercio exterior',[{'id':'D1','titulo':'Informe','texto':s+' '+t}],150)
        # Una unidad puede agrupar oraciones consecutivas para conservar contexto.
        joined=' '.join(p['texto'] for p in selected.values())
        self.assertIn(s,joined);self.assertIn(t,joined)
        self.assertTrue(all(p['texto'] in s+' '+t for p in selected.values()))
        self.assertLessEqual(meta['caracteres'],150)


if __name__=='__main__':unittest.main()
