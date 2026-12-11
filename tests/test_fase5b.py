"""Contratos de texto, procedencia y aislamiento; no descargan ni generan."""
import copy
import unittest
from memoria_economica.rag.almacenamiento.contextualizacion import (
    limpiar_busqueda, margenes_repetidos, ventanas, generar, _titulo)
from memoria_economica.rag.almacenamiento.fragmentacion import Fragmentador


class ContextualizacionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = Fragmentador().t

    def test_limpieza_no_adivina_compuestos(self):
        raw = 'La infla-\nción y el marco socio-\neconómico.\nCABECERA'
        cleaned = limpiar_busqueda(raw, {'CABECERA'}, {'inflación'})
        self.assertIn('inflación', cleaned)
        self.assertIn('socio- económico', cleaned)
        self.assertNotIn('CABECERA', cleaned)
        self.assertIn('infla-\nción', raw)

    def test_fila_contable_no_es_titulo(self):
        self.assertFalse(_titulo('7. All other resources, net 17'))
        self.assertFalse(_titulo('1. Introducción ..... 7'))
        self.assertTrue(_titulo('1. INTRODUCCIÓN'))

    def test_repetidos_solo_margenes(self):
        pages = [{'texto_limpio': 'CABECERA\nContenido diferente '+str(n)+'\nUn párrafo\nPIE'} for n in range(5)]
        self.assertEqual(margenes_repetidos(pages), {'CABECERA', 'PIE'})

    def test_ventanas_conservan_palabras_sin_huecos(self):
        text = ('La inflación aumentó en 1973.\n\nLa producción se redujo. '*80)
        spans = list(ventanas(text, self.t))
        self.assertGreater(len(spans), 1)
        for i, (a, b) in enumerate(spans):
            self.assertLessEqual(len(self.t.encode(text[a:b]).ids), 245)
            if i:
                self.assertFalse(text[spans[i-1][1]:a].strip())
            self.assertTrue(a == 0 or text[a].isspace() or text[a-1].isspace())
        self.assertFalse(text[spans[-1][1]:].strip())

    def test_json_separa_cita_contexto_y_fecha(self):
        doc = {'archivo_sha256': 'a'*64, 'documento_id': 3, 'titulo': 'Informe publicado en 2009',
               'institucion': 'Institución', 'bibliografia': {'autor': None}, 'idioma': 'es',
               'fecha_publicacion': '2009', 'url_original': 'https://example.org', 'fuente_id': 'ejemplo'}
        pages = [{'numero': 1, 'texto_limpio': 'CAPÍTULO PETRÓLEO\nEn España la inflación aumentó en 1973.', 'metodo_extraccion': 'original'},
                 {'numero': 7, 'texto_limpio': 'La inversión se redujo.', 'metodo_extraccion': 'original'}]
        snapshot = copy.deepcopy(pages)
        rows = list(generar(pages, doc, {'licencia': 'ejemplo'}, self.t))
        self.assertEqual(pages, snapshot)
        self.assertEqual(rows[0]['anios_mencionados'], ['1973'])
        self.assertNotIn('2009', rows[0]['anios_mencionados'])
        self.assertIsNone(rows[0]['periodo_historico_inferido'])
        self.assertIsNone(rows[1]['seccion'])
        self.assertTrue(rows[0]['entrada_e5'].startswith('passage: '))
        self.assertNotIn(doc['titulo'], rows[0]['texto_original'])
        self.assertEqual(rows, list(generar(pages, doc, {'licencia': 'ejemplo'}, self.t)))
        for r in rows:
            page = next(p for p in pages if p['numero'] == r['pagina_inicio'])
            self.assertEqual(r['texto_original'], page['texto_limpio'][r['offset_inicio']:r['offset_fin']])
            self.assertLessEqual(r['tokens'], 448)


if __name__ == '__main__':
    unittest.main()
