"""Contratos de persistencia con datos de prueba aislados del corpus histórico."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora
from memoria_economica.rag.almacenamiento.base import conectar,inicializar,registrar_catalogo
from memoria_economica.rag.almacenamiento.economia import cargar
from memoria_economica.rag.almacenamiento.normalizacion import Normalizador
from memoria_economica.rag.almacenamiento.tipos import Registro,decimal_original,identidad,periodo_original
from memoria_economica.rag.almacenamiento.consultas import Consultas


class Persistencia(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=RAIZ/'.cache');self.db=conectar(Path(self.tmp.name)/'test.sqlite3');inicializar(self.db)
        self.f={'id':'prueba','institucion_id':'test','institucion':'Prueba aislada','nombre':'No histórico','url':'https://example.org','licencia_id':'test','estado':'descargada','archivos':[],'tipo':'cuantitativa','metodologia':'Prueba','unidades':'Unidades de prueba'}
        manifest=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'));registrar_catalogo(self.db,{'fuentes':manifest['fuentes']+[self.f]});self.norm=Normalizador(self.db,manifest)
        self.db.execute('INSERT INTO ejecuciones_procesamiento VALUES(?,?,NULL,?,?)',('test',ahora(),'en_curso','{}'))
        self.db.execute("INSERT INTO archivos(archivo_id,fuente_id,sha256,ruta_local,formato,bytes,descargado_utc,url_descarga,papel) VALUES(1,'prueba',?,'prueba.csv','CSV',1,?,'https://example.org','original')",('0'*64,ahora()))
        self.db.execute("INSERT INTO archivos_procedencias VALUES('prueba',1,'prueba.csv',?,'original',1)",('0'*64,))

    def tearDown(self):self.db.close();self.tmp.cleanup()

    def ejecutar(self,registros,**kw):
        with patch('memoria_economica.rag.almacenamiento.economia.registrar_archivos',return_value={'prueba.csv':1}),patch('memoria_economica.rag.almacenamiento.economia.leer',side_effect=lambda *_:iter(registros)):
            return cargar(self.db,self.f,{},self.norm,'test',**kw)

    def test_decimales_periodos(self):
        self.assertEqual(decimal_original('12345678901234567890.123456789')[0],'12345678901234567890.123456789')
        self.assertEqual(decimal_original('1.234,56','es')[0],'1234.56')
        self.assertEqual(periodo_original('2020T1')[2],'2020-03-31')
        self.assertEqual(periodo_original('2020M02')[2],'2020-02-29')
        with self.assertRaises(ValueError):periodo_original('2020Q5')

    def test_idempotencia_ediciones_y_reanudacion(self):
        r=lambda p,v:Registro('ESP',str(p),'PIB_PRUEBA',v,'prueba.csv',{'fila':p})
        with patch('memoria_economica.rag.almacenamiento.economia.LOTE',2):
            with self.assertRaises(InterruptedError):self.ejecutar([r(1900,'1.00000000000000001'),r(1901,'2'),r(1902,'3')],limite_lotes=1)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM observaciones_vigentes').fetchone()[0],0)

        self.ejecutar([r(1900,'1.00000000000000001'),r(1901,'2'),r(1902,'3')]);ids=[x[0] for x in self.db.execute('SELECT observacion_id FROM observaciones ORDER BY observacion_id')]
        self.assertEqual(self.ejecutar([])['estado'],'sin_cambios')
        self.assertEqual(ids,[x[0] for x in self.db.execute('SELECT observacion_id FROM observaciones ORDER BY observacion_id')])
        self.f['metodologia']='Edición revisada'
        self.ejecutar([r(1900,'4'),r(1902,'6')])
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM observaciones_vigentes').fetchone()[0],2)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM observaciones').fetchone()[0],5)
        sid=self.db.execute('SELECT serie_id FROM series WHERE activo=1').fetchone()[0]
        with Consultas(Path(self.tmp.name)/'test.sqlite3') as c:
            self.assertEqual(c.serie(sid)[0]['metodologia'],'Edición revisada')
        self.assertEqual(self.db.execute('PRAGMA integrity_check').fetchone()[0],'ok');self.assertEqual(list(self.db.execute('PRAGMA foreign_key_check')),[])
        registrar_catalogo(self.db,{'fuentes':[]})
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM observaciones_vigentes').fetchone()[0],0)

    def test_limites_trimestrales_parametrizados(self):
        self.ejecutar([Registro('ESP',f'2020Q{q}','PIB_PRUEBA',str(q),'prueba.csv',{'fila':q},frecuencia='Q') for q in range(1,5)])
        sid=self.db.execute('SELECT serie_id FROM series').fetchone()[0]
        with Consultas(Path(self.tmp.name)/'test.sqlite3') as c:
            self.assertEqual([r['periodo_original'] for r in c.serie(sid,'2020Q2','2020Q3')],['2020Q2','2020Q3'])
            self.assertEqual(c.punto(sid,'2020Q2')['valor_decimal'],'2')

    def test_conflicto_no_activa_edicion(self):
        rs=[Registro('ESP','1900','PIB_PRUEBA',v,'prueba.csv',{'fila':i}) for i,v in enumerate(['1','2'])]
        with self.assertRaises(ValueError):self.ejecutar(rs)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM observaciones_vigentes').fetchone()[0],0)
        self.assertEqual(self.db.execute("SELECT estado FROM procesamientos WHERE fuente_id='prueba'").fetchone()[0],'error')

    def test_alias_territorial_nativo_no_se_confunde_con_iso(self):
        self.ejecutar([Registro('PRUEBA:AREA','1900','PIB_PRUEBA','1','prueba.csv',{'fila':1},nombre_territorio='Área económica de prueba')])
        t=self.db.execute("SELECT territorio_id FROM alias_territorios WHERE fuente_id='prueba'").fetchone()[0]
        self.db.execute("INSERT INTO alias_indicadores VALUES('pib_prueba','pib_real','es','otra_fuente')")
        with Consultas(Path(self.tmp.name)/'test.sqlite3') as c:
            self.assertEqual(c.territorio('PRUEBA:AREA'),t)
            self.assertEqual(c.indicador('PIB_PRUEBA',fuente='prueba'),'test:PIB_PRUEBA')

    def test_mpd_bloques_regionales_con_unidades_distintas(self):
        from openpyxl import Workbook
        from memoria_economica.rag.almacenamiento.lectores_libros import tabla_simple
        p=Path(self.tmp.name)/'mpd_fixture.xlsx';w=Workbook();h=w.active;h.title='Full data';h.append(['countrycode','country','region','year','gdppc','pop']);h.append(['ESP','Spain','Western Europe',1900,100,10]);h=w.create_sheet('Regional data')
        r=[None]*20;r[1]='Regional GDPpc';r[9]='World GDP pc';r[11]='Regional Population';h.append(r)
        r=[None]*20;r[1]=r[11]='East Asia';r[19]='World Population';h.append(r)
        r=[None]*20;r[0]=1900;r[1]=123.456;r[9]=140;r[11]=2000;r[19]=3000;h.append(r);w.save(p);w.close()
        datos=list(tabla_simple({'id':'mpd_2023','archivos':[{'ruta_local':p.relative_to(RAIZ).as_posix()}]}))
        region=[r for r in datos if r.territorio=='MPD_REGION:East Asia'];self.assertEqual({r.codigo for r in region},{'gdppc','pop'})
        self.assertEqual(next(r for r in region if r.codigo=='pop').valor,'2000')
        self.assertEqual(next(r for r in region if r.codigo=='pop').unidad['magnitud'],'personas')
        self.assertEqual({r.codigo for r in datos if r.territorio=='WLD'},{'gdppc','pop'})

    def test_derivados_mismo_nombre_conservan_bytes_de_ambas_ediciones(self):
        import hashlib
        from memoria_economica.rag.almacenamiento.base import registrar_archivos
        raiz=Path(self.tmp.name);p=raiz/'data/processed/textos/fixture.txt';p.parent.mkdir(parents=True);rutas=[]
        with patch('memoria_economica.rag.almacenamiento.base.RAIZ',raiz):
            for contenido in (b'Original de prueba, primera edicion',b'Original de prueba, segunda edicion'):
                p.write_bytes(contenido);a={'ruta_local':'data/processed/textos/fixture.txt','sha256':hashlib.sha256(contenido).hexdigest(),'bytes':len(contenido),'formato':'TXT','papel':'texto_extraido_html_sin_resumen'}
                f={**self.f,'archivos':[a]};ids=registrar_archivos(self.db,f);aid=ids[a['ruta_local']];rutas.append(raiz/self.db.execute('SELECT ruta_local FROM archivos WHERE archivo_id=?',(aid,)).fetchone()[0])
            p.write_bytes(b'Modificacion sin actualizar el manifiesto')
            with self.assertRaises(ValueError):registrar_archivos(self.db,f)
        self.assertNotEqual(rutas[0],rutas[1]);self.assertIn(b'primera',rutas[0].read_bytes());self.assertIn(b'segunda',rutas[1].read_bytes())


if __name__=='__main__':unittest.main()
