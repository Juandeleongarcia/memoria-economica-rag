"""Validación local de referencias, tokenización exacta y cálculos; sin LLM."""
import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora
from memoria_economica.rag.almacenamiento.base import conectar,inicializar,registrar_catalogo
from memoria_economica.rag.almacenamiento.documentos import procesar
from memoria_economica.rag.almacenamiento.fragmentacion import Fragmentador
from memoria_economica.rag.almacenamiento.consultas import Consultas,EvidenciaInsuficiente
from memoria_economica.rag.almacenamiento.calculos import variacion,resumen,capitalizar_tasas,periodos_ausentes,SeriesIncompatibles


class Fragmentos(unittest.TestCase):
    def test_tokens_contexto_referencias_y_estabilidad(self):
        f=Fragmentador();ps=[{'numero':n,'limpio':('La economía española creció durante este periodo. Los salarios y los precios se estudian con fuentes verificables.\n\n'*50),'estado':'util','metodo':'prueba'} for n in range(1,4)]
        cs=list(f.generar(ps,'Título español de prueba'))
        self.assertGreaterEqual(len(cs),3)
        self.assertEqual(cs,list(f.generar(ps,'Título español de prueba')))
        for c in cs:
            self.assertEqual(c['tokens'],f.contar(c['entrada_e5']));self.assertLessEqual(c['tokens'],448);self.assertGreaterEqual(c['tokens'],64)
            self.assertTrue(c['referencias']);self.assertTrue(c['entrada_e5'].startswith('passage: '))

    def test_persistencia_documental_cambio_baja_y_fts(self):
        with tempfile.TemporaryDirectory(dir=RAIZ/'.cache') as t:
            parche=patch('memoria_economica.rag.almacenamiento.documentos.DIRECTORIO_CACHE_DOCUMENTOS',Path(t)/'cache');parche.start();self.addCleanup(parche.stop)
            dbpath=Path(t)/'doc.sqlite3';db=conectar(dbpath);inicializar(db)
            f={'id':'doc_test','institucion_id':'test','institucion':'Prueba','nombre':'Documento de prueba','url':'https://example.org','licencia_id':'test','estado':'descargada','archivos':[{'papel':'original_descargado','formato':'TXT','ruta_local':'fixture.txt','sha256':'a'*64,'validacion':{'texto_util':True}}],'tipo':'documental','metodologia':'Prueba','unidades':'No aplica','cobertura_temporal_declarada':'1900–1910','cobertura_geografica_declarada':'España'}
            registrar_catalogo(db,{'fuentes':[f]});db.execute('INSERT INTO ejecuciones_procesamiento VALUES(?,?,NULL,?,?)',('t',ahora(),'en_curso','{}'))
            db.execute("INSERT INTO archivos(archivo_id,fuente_id,sha256,ruta_local,formato,bytes,descargado_utc,url_descarga,papel) VALUES(1,'doc_test',?,'fixture.txt','TXT',1,?,'https://example.org','original')",('a'*64,ahora()))
            def pages(*_):return ([{'numero':1,'texto':'Original de prueba','limpio':'La economía española y la inflación. '*80,'metodo':'OCR de prueba','estado':'util'}],{'ocr':True},f['archivos'][0])
            with patch('memoria_economica.rag.almacenamiento.documentos.registrar_archivos',return_value={'fixture.txt':1}),patch('memoria_economica.rag.almacenamiento.documentos.extraer',side_effect=pages):
                procesar(db,f,'t');ids=[r[0] for r in db.execute('SELECT fragmento_id FROM fragmentos')];cola=db.execute('SELECT COUNT(*) FROM cambios_fragmentos').fetchone()[0]
                self.assertEqual(procesar(db,f,'t')['estado'],'sin_cambios');self.assertEqual(db.execute('SELECT COUNT(*) FROM cambios_fragmentos').fetchone()[0],cola)
                f['cobertura_temporal_declarada']='1920–1930';procesar(db,f,'t')
                self.assertEqual(tuple(db.execute('SELECT cobertura_desde,cobertura_hasta FROM documentos WHERE activo=1').fetchone()),(1920,1930))
                self.assertEqual([r[0] for r in db.execute('SELECT fragmento_id FROM fragmentos_vigentes')],ids)
                f['nombre']='Nueva referencia de prueba';procesar(db,f,'t')
                self.assertGreater(db.execute('SELECT COUNT(*) FROM cambios_fragmentos').fetchone()[0],cola)
            with Consultas(dbpath) as c:
                self.assertTrue(c.texto_lexico('economía inflación'))
                with self.assertRaises(Exception):c._db.execute('DELETE FROM documentos')
            self.assertEqual(db.execute('SELECT SUM(cuantitativo_validado) FROM paginas').fetchone()[0],0)
            registrar_catalogo(db,{'fuentes':[]});self.assertEqual(db.execute('SELECT COUNT(*) FROM fragmentos_vigentes').fetchone()[0],0)
            registrar_catalogo(db,{'fuentes':[f]})
            with patch('memoria_economica.rag.almacenamiento.documentos.registrar_archivos',return_value={'fixture.txt':1}),patch('memoria_economica.rag.almacenamiento.documentos.extraer',side_effect=pages):procesar(db,f,'t')
            self.assertGreater(db.execute('SELECT COUNT(*) FROM fragmentos_vigentes').fetchone()[0],0)
            f['control_calidad']={'excluir_texto':True}
            with patch('memoria_economica.rag.almacenamiento.documentos.registrar_archivos',return_value={'fixture.txt':1}),patch('memoria_economica.rag.almacenamiento.documentos.extraer',return_value=([],{},f['archivos'][0])):procesar(db,f,'t')
            self.assertEqual(db.execute('SELECT COUNT(*) FROM fragmentos_vigentes').fetchone()[0],0)
            self.assertEqual(list(db.execute('PRAGMA foreign_key_check')),[]);db.close()


def punto(y,v):
    return {'fuente_id':'prueba','codigo_original':'tasa','indicador_id':'tasa','unidad_id':'pct','frecuencia':'A','ajuste_estacional':'NSA','dimensiones_json':'{}','metodologia':'prueba','territorio_id':'ESP','estado':'observado','valor_decimal':str(v),'periodo_inicio':f'{y}-01-01','periodo_fin':f'{y}-12-31','periodo_original':str(y),'magnitud':'porcentaje','unidad':'%','observacion_id':y,'serie_id':1,'edicion_id':1,'archivo_sha256':'b'*64,'localizador':{'fila':y},'url_original':'https://example.org','valor_original':str(v)}


class Calculos(unittest.TestCase):
    def test_variaciones_exactas_y_cagr(self):
        a,b=punto(1900,'100'),punto(1902,'121')
        self.assertEqual(variacion(a,b,'absoluta')['resultado_decimal'],'21')
        self.assertEqual(__import__('decimal').Decimal(variacion(a,b,'cagr')['resultado_decimal']),10)
        self.assertEqual(variacion(a,b,'puntos_porcentuales')['resultado_decimal'],'21')
        self.assertEqual(len(variacion(a,b)['referencias']),2)
        self.assertEqual(__import__('decimal').Decimal(variacion(a,b,'acumulado')['resultado_decimal']),21)

    def test_huecos_estadisticas_y_capitalizacion(self):
        ps=[punto(1900,10),punto(1901,20)]
        for p in ps:p['indicador_id']='inflacion'
        self.assertEqual(resumen(ps)['media_decimal'],'15');self.assertEqual(capitalizar_tasas(ps)['resultado_decimal'],'32.00')
        self.assertEqual(periodos_ausentes(ps,1900,1903,'A'),['1902','1903'])
        tercero=punto(1902,20);tercero['indicador_id']='inflacion'
        with self.assertRaises(EvidenciaInsuficiente):capitalizar_tasas([ps[0],tercero])

    def test_ceros_unidades_y_previsiones(self):
        with self.assertRaises(EvidenciaInsuficiente):variacion(punto(1900,0),punto(1901,1))
        a,b=punto(1900,1),punto(1901,2);b['unidad_id']='otra'
        with self.assertRaises(SeriesIncompatibles):variacion(a,b)
        b=punto(1901,2);b['estado']='prevision'
        with self.assertRaises(SeriesIncompatibles):variacion(a,b)
        with self.assertRaises(EvidenciaInsuficiente):resumen([])

    def test_unidad_pendiente_de_revision_no_habilita_calculos(self):
        a,b=punto(1900,10),punto(1901,20);a['calculo_habilitado']=False
        with self.assertRaises(SeriesIncompatibles):variacion(a,b)


if __name__=='__main__':unittest.main()
