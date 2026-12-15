"""Contratos de procedencia del piloto; no simulan calidad de respuestas."""
import unittest
from memoria_economica.rag.recuperacion.unidades_explicativas import ventanas, metadatos


class TestUnidadesExplicativas(unittest.TestCase):
    def test_ningun_contenido_desaparece_al_segmentar(self):
        text = ('First clause with an economic mechanism. ' * 60).strip()
        spans = list(ventanas(text))
        self.assertEqual(''.join(text[a:z] for a, z in spans).replace(' ', ''), text.replace(' ', ''))
        self.assertTrue(all(z - a <= 950 for a, z in spans))

    def test_no_cortar_una_abreviatura_como_fin_de_oracion(self):
        text = 'A' * 780 + ' U.S. entry into the IMF continued until the following year. Next complete sentence.'
        spans = list(ventanas(text, 800))
        self.assertFalse(any(text[a:z].endswith('U.S.') for a,z in spans))

    def test_relacion_es_extractiva_no_interpretada(self):
        body = 'Trade declined because tariffs rose. Investment remained low.'
        m = metadatos({'fecha_publicacion': None}, {'texto': body, 'seccion': 'Economic history'}, 100)
        for r in m['relaciones_extractivas']:
            self.assertEqual(body[r['inicio'] - 100:r['fin'] - 100], r['texto'])
            self.assertEqual(r['tipo'], 'oracion_con_conector_no_relacion_validada')
        self.assertEqual(len(m['relaciones_extractivas']), 1)
        self.assertIsNone(m['periodo_historico'])

    def test_no_confundir_publicacion_y_periodo_historico(self):
        m = metadatos({'fecha_publicacion': '2012'}, {'texto': 'Europe experienced changes in 1930.', 'seccion': 'History'}, 0)
        self.assertEqual(m['fecha_publicacion'], '2012')
        self.assertEqual(m['fechas_mencionadas'], ['1930'])
        self.assertIsNone(m['periodo_historico'])


if __name__ == '__main__':
    unittest.main()
