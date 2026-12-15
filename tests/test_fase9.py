"""Regresiones de extracción: significado, terceros e identidad; no evalúan historia."""
import unittest
from memoria_economica.rag.recuperacion.explicativa import HTML,text,nodes,limites_parrafo,ident

class TestUnidadesExplicativas(unittest.TestCase):
    def test_comillas_en_figura_no_eliminan_oraciones_previas(self):
        useful='The programme sought to increase employment through public works, while local governments continued to reduce expenditure and raise taxes. '
        s=useful+'As Figure 2 "Activity and employment" shows, this is a graph description.'
        spans=limites_parrafo(s)
        self.assertIn(useful,[s[a:b] for a,b in spans])
        self.assertTrue(all('"' not in s[a:b] for a,b in spans))

    def test_no_dividir_iniciales_ni_editar_original(self):
        s=('The committee led by Charles G. Dawes proposed a programme with a foreign loan and adjusted payments. '*13)
        spans=limites_parrafo(s)
        self.assertTrue(spans)
        for a,b in spans:
            self.assertLessEqual(b-a,950)
            self.assertNotEqual(s[a:a+5],'Dawes')
            self.assertTrue(s[a:b].endswith(('. ','.')))

    def test_excluir_notas_y_figuras_conservar_termino(self):
        h=HTML();h.feed('<p>Monetary <span class="glossterm">policy</span> matters.<span class="footnote">A third party.</span></p><figure>Image credit</figure>')
        p=next(n for n in nodes(h.root) if n[0]=='p')
        self.assertEqual(text(p),'Monetary policy matters.')
        self.assertNotIn('Image credit',text(h.root))

    def test_identidad_estable_y_distinta_entre_fuentes(self):
        self.assertEqual(ident('url1\0original'),ident('url1\0original'))
        self.assertNotEqual(ident('url1\0original'),ident('url2\0original'))
        self.assertLess(ident('url1\0original'),2**63)

if __name__=='__main__':unittest.main()
