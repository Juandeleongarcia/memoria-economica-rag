"""Contratos de adquisición; fixtures sintéticas solo para pruebas, nunca corpus."""
import io
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import httpx
from openpyxl import Workbook
from pypdf.errors import LimitReachedError

from memoria_economica.rag.ingesta import adquisicion as adq
from memoria_economica.rag.ingesta import validacion
from memoria_economica.rag.ingesta.cobertura import contar_celdas, numero
from memoria_economica.rag.ingesta.validacion import ArchivoInvalido, validar


class AdquisicionTest(unittest.TestCase):
    def setUp(self):
        temporal = adq.RAIZ / ".cache/tmp"
        temporal.mkdir(parents=True, exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=temporal)
        self.raiz = Path(self.tmp.name).resolve()
        self.parche = patch.object(adq, "RAIZ", self.raiz)
        self.parche.start()
        self.fuente = {"id": "prueba", "institucion_id": "pruebas", "institucion": "Fixture local",
                       "tipo": "cuantitativa", "url": "https://example.test/tabla.csv",
                       "archivo": "tabla.csv", "formato": "CSV", "licencia_id": "prueba"}
        self.catalogo = {"fuentes": [self.fuente], "licencias": {"prueba": {"url": "https://example.test/licencia"}}}

    def tearDown(self):
        self.parche.stop()
        self.tmp.cleanup()

    def client(self, handler):
        return httpx.Client(transport=httpx.MockTransport(handler))

    def test_descarga_cache_y_corrupcion(self):
        llamadas = []
        def responder(request):
            llamadas.append(request.url)
            return httpx.Response(200, content=b"anio,valor\n2000,1\n", headers={"Content-Type": "text/csv"})
        with self.client(responder) as c:
            r = adq.adquirir(self.fuente, self.catalogo, None, c)
            self.assertEqual(r["estado"], "descargada")
            actualizado = {**self.fuente, "nombre": "Metadatos corregidos"}
            cache = adq.adquirir(actualizado, self.catalogo, r, c)
            self.assertEqual(cache["resultado_ejecucion"], "cache_verificada")
            self.assertEqual(cache["nombre"], "Metadatos corregidos")
            self.assertEqual(len(llamadas), 1)
            ruta = self.raiz / r["archivos"][0]["ruta_local"]
            ruta.write_bytes(b"corrupto")
            reparado = adq.adquirir(self.fuente, self.catalogo, r, c)
            self.assertEqual(reparado["estado"], "fallida")
            self.assertIn("Conflicto", reparado["motivo"])

    def test_nueva_edicion_no_sobrescribe_original(self):
        datos = iter([b"anio,valor\n2000,1\n", b"anio,valor\n2000,2\n"])
        with self.client(lambda r: httpx.Response(200, content=next(datos))) as c:
            uno = adq.adquirir(self.fuente, self.catalogo, None, c)
            dos = adq.adquirir(self.fuente, self.catalogo, uno, c, actualizar=True)
        a, b = uno["archivos"][0], dos["archivos"][0]
        self.assertNotEqual(a["ruta_local"], b["ruta_local"])
        self.assertEqual((self.raiz/a["ruta_local"]).read_bytes(), b"anio,valor\n2000,1\n")

    def test_html_disfrazado_y_error_no_detienen_otras_fuentes(self):
        with self.client(lambda r: httpx.Response(200, content=b"<!doctype html><html>Error</html>", headers={"content-type": "text/html"})) as c:
            r = adq.adquirir(self.fuente, self.catalogo, None, c)
        self.assertEqual(r["estado"], "fallida")
        self.assertEqual(r["archivos"], [])
        self.assertFalse(list(self.raiz.rglob("*.part")))
        with self.client(lambda r: httpx.Response(403)) as c:
            r = adq.adquirir(self.fuente, self.catalogo, None, c)
        self.assertEqual(r["estado_http"], 403)

    def test_reintento_conexion_y_429_sin_insistencia(self):
        contador = [0]
        def responder(request):
            contador[0] += 1
            if contador[0] == 1:
                raise httpx.ConnectError("Fixture", request=request)
            return httpx.Response(200, content=b"anio,valor\n2000,1\n")
        with self.client(responder) as c, patch.object(adq.time, "sleep"):
            r = adq.adquirir(self.fuente, self.catalogo, None, c)
        self.assertEqual(contador[0], 2)
        self.assertEqual(r["estado"], "descargada")
        with self.client(lambda r: httpx.Response(429)) as c:
            limitado = adq.adquirir(self.fuente, self.catalogo, r, c, actualizar=True)
        self.assertEqual(limitado["estado"], "descargada")
        self.assertEqual(limitado["ultimo_error"]["estado_http"], 429)

    def test_rutas_zip_y_nombres_inseguros(self):
        with self.assertRaises(ValueError):
            adq.ruta_segura(self.raiz, "../fuera.csv")
        self.fuente["archivo"] = "../fuera.csv"
        with self.assertRaises(ValueError):
            adq.validar_catalogo(self.catalogo)
        ruta = self.raiz / "malicioso.zip"
        with ZipFile(ruta, "w") as z:
            z.writestr("../fuera.csv", "a,b\n1,2")
        with self.assertRaises(ArchivoInvalido):
            validar(ruta, "ZIP")

    def test_zip_corrupto_xlsx_y_ceros(self):
        ruta = self.raiz / "mal.zip"
        ruta.write_bytes(b"PK-invalid")
        with self.assertRaises(ArchivoInvalido):
            validar(ruta, "ZIP")
        b = Workbook()
        b.active.append(["a", "b"])
        b.active.append([1, 0])
        b.active.append([2, None])
        flujo = io.BytesIO()
        b.save(flujo)
        ruta = self.raiz / "descarga.part"
        ruta.write_bytes(flujo.getvalue())
        self.assertIn("hojas", validar(ruta, "XLSX"))
        self.assertTrue(numero("0"))
        self.assertFalse(numero("NaN"))
        self.assertFalse(numero(None))
        r = contar_celdas([("ESP",1900,"PIB","0"),("ESP",1901,"PIB",None),("ESP",1902,"PIB","..")], ["PIB"], {"ESP":"economia"})
        self.assertEqual(r["celdas_numericas_no_nulas"],1)
        self.assertEqual(r["desde"],1900)

    def test_texto_conserva_parrafos_y_excluye_scripts(self):
        contenido = "Texto de prueba para verificar extracción. " * 35
        texto = adq.extraer_txt(f"<html><nav>fuera</nav><main><h1>Título</h1><p>{contenido}</p><script>secreto_ficticio</script></main></html>", "main")
        self.assertIn("Título\n", texto)
        self.assertNotIn("secreto_ficticio", texto)
        self.assertNotIn("fuera", texto)

    def test_imf_stub_nulo_no_es_dato(self):
        ruta = self.raiz / "stub.json"
        ruta.write_text(json.dumps({"values":{"":None}}))
        with self.assertRaises(ArchivoInvalido): validar(ruta,"JSON","imf_serie")
        ruta.write_text(json.dumps({"values":{"":None,"PIB":{"ESP":{"2000":0}}}}))
        self.assertIn("claves",validar(ruta,"JSON","imf_serie"))

    def test_pdf_limite_por_pagina_se_registra_sin_desactivarlo(self):
        ruta = self.raiz / "pagina_compleja.pdf"
        ruta.write_bytes(b"%PDF-1.7\nFixture: lector simulado solo para esta prueba")
        from unittest.mock import Mock
        buena = Mock()
        buena.extract_text.return_value = "Texto útil de prueba. " * 40
        compleja = Mock()
        compleja.extract_text.side_effect = LimitReachedError("Límite de prueba")
        lector = Mock(is_encrypted=False, pages=[buena, compleja])
        with patch.object(validacion,"PdfReader",return_value=lector):
            resultado = validar(ruta,"PDF")
        self.assertEqual(resultado["paginas"],2)
        self.assertEqual(resultado["paginas_error_extraccion"],[{"pagina":2,"tipo":"LimitReachedError"}])


class EsquemaTest(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.executescript((adq.RAIZ/"config/esquema_sqlite.sql").read_text(encoding="utf-8"))
        self.db.execute("INSERT INTO fuentes VALUES('F','Fixture','Prueba','https://example.test','licencia','https://example.test','no publicar',0)")
        self.db.execute("INSERT INTO archivos(archivo_id,fuente_id,sha256,ruta_local,formato,bytes,descargado_utc,url_descarga,papel) VALUES(1,'F',?,'local.pdf','PDF',1,'2026-01-01','https://example.test','original')", ('a'*64,))
        self.db.execute("INSERT INTO territorios(territorio_id,nombre,tipo) VALUES('ESP','España','pais')")
        self.db.execute("INSERT INTO indicadores VALUES('PIB','PIB','produccion','Fixture','real')")
        self.db.execute("INSERT INTO unidades VALUES('EUR','Euro real','moneda','EUR',6,'encadenados',2020,'no',NULL,'Fixture')")
        self.db.execute("INSERT INTO series(serie_id,fuente_id,codigo_original,indicador_id,territorio_id,unidad_id,frecuencia,ajuste_estacional,dimensiones_json,clave_dimensiones,metodologia) VALUES(1,'F','X','PIB','ESP','EUR','A','NSA','{}','{}','Fixture')")
        self.db.execute("INSERT INTO ediciones(edicion_id,fuente_id,etiqueta,extraida_utc) VALUES(1,'F','v1','2026-01-01')")

    def tearDown(self):
        self.db.close()

    def observacion(self, **cambios):
        datos = {"serie_id":1,"edicion_id":1,"periodo_original":"2000","periodo_inicio":"2000-01-01","periodo_fin":"2000-12-31","valor_decimal":"0","estado":"observado","archivo_id":1,"localizador_json":'{"fila":2}'}
        datos.update(cambios)
        self.db.execute(f"INSERT INTO observaciones({','.join(datos)}) VALUES({','.join('?' for _ in datos)})",tuple(datos.values()))

    def test_unicidad_ausencia_ceros_y_precision(self):
        self.observacion(valor_decimal="123456789.1234567890123456789")
        valor = self.db.execute("SELECT valor_decimal FROM observaciones").fetchone()[0]
        self.assertEqual(valor,"123456789.1234567890123456789")
        with self.assertRaises(sqlite3.IntegrityError): self.observacion()
        with self.assertRaises(sqlite3.IntegrityError): self.observacion(periodo_original="2001",valor_decimal=None)
        self.observacion(periodo_original="2001",valor_decimal=None,estado="ausente")
        self.observacion(periodo_original="2002",valor_decimal="0")

    def test_foraneas_y_procedencia(self):
        with self.assertRaises(sqlite3.IntegrityError): self.observacion(serie_id=99)
        self.db.execute("INSERT INTO fuentes VALUES('OTRA','Fixture','Otra','https://example.test','licencia','https://example.test','no publicar',0)")
        self.db.execute("INSERT INTO ediciones(edicion_id,fuente_id,etiqueta,extraida_utc) VALUES(2,'OTRA','v1','2026-01-01')")
        with self.assertRaises(sqlite3.IntegrityError): self.observacion(edicion_id=2)

    def test_fts_insercion_actualizacion_borrado(self):
        self.db.execute("INSERT INTO documentos(documento_id,archivo_id,titulo,autor,idioma,clase,version_extractor) VALUES(1,1,'Fixture','Fixture','es','historico','v1')")
        self.db.execute("INSERT INTO fragmentos(fragmento_id,documento_id,ordinal,texto,offset_inicio,offset_fin,sha256_texto,configuracion_fragmentador) VALUES(1,1,0,'Inflación económica',0,19,?,'v1')",('b'*64,))
        self.assertEqual(self.db.execute("SELECT count(*) FROM fragmentos_fts WHERE fragmentos_fts MATCH 'inflacion'").fetchone()[0],1)
        self.db.execute("UPDATE fragmentos SET texto='Crisis bancaria' WHERE fragmento_id=1")
        self.assertEqual(self.db.execute("SELECT count(*) FROM fragmentos_fts WHERE fragmentos_fts MATCH 'inflacion'").fetchone()[0],0)
        self.assertEqual(self.db.execute("SELECT count(*) FROM fragmentos_fts WHERE fragmentos_fts MATCH 'bancaria'").fetchone()[0],1)
        self.db.execute("DELETE FROM fragmentos WHERE fragmento_id=1")
        self.assertEqual(self.db.execute("SELECT count(*) FROM fragmentos_fts WHERE fragmentos_fts MATCH 'bancaria'").fetchone()[0],0)
        self.assertEqual(self.db.execute('PRAGMA foreign_key_check').fetchall(),[])


if __name__ == "__main__":
    unittest.main()
