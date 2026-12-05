"""Regresiones de adquisición y cobertura; solo datos sintéticos temporales."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import httpx

from memoria_economica.rag.ingesta import adquisicion as adq, validacion as val
from memoria_economica.rag.ingesta.matriz import construir, etiquetas
from memoria_economica.rag.ingesta.series_ampliadas import registros_csv


class AmpliacionTest(unittest.TestCase):
    def setUp(self):
        base=adq.RAIZ/'.cache/tmp';base.mkdir(parents=True,exist_ok=True)
        self.tmp=tempfile.TemporaryDirectory(dir=base)
        self.raiz=Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def csv(self,texto):
        p=self.raiz/'fixture.csv';p.write_text(texto,encoding='utf-8');return p

    def test_huella_normalizada_y_sketch_desplazamiento(self):
        a=' '.join('palabra'+str(i) for i in range(500))
        x=val.caracterizar_texto(a);y=val.caracterizar_texto(a.upper()+'!')
        self.assertEqual(x['sha256_texto_normalizado'],y['sha256_texto_normalizado'])
        z=val.caracterizar_texto('prefacio breve '+a)
        self.assertGreater(len(set(x['sketch_shingles8']) & set(z['sketch_shingles8'])),120)

    def test_pdf_escaneado_no_se_confunde_con_texto(self):
        p=self.raiz/'scan.pdf';p.write_bytes(b'%PDF-fixture')
        pagina=Mock();pagina.extract_text.return_value=''
        lector=Mock(is_encrypted=False,pages=[pagina]*3)
        with patch.object(val,'PdfReader',return_value=lector):r=val.validar(p,'PDF')
        self.assertEqual(r['paginas'],3);self.assertFalse(r['texto_util']);self.assertTrue(r['requiere_ocr'])

    def test_contratos_csv_y_lista_una_columna(self):
        p=self.csv('source\nArchivo economico\n')
        self.assertEqual(val.validar(p,'CSV','csv_lista')['columnas_maximas'],1)
        with self.assertRaises(val.ArchivoInvalido):val.validar(p,'CSV','owid')
        p=self.csv('ref_area,indicator,time,obs_value\n')
        with self.assertRaises(val.ArchivoInvalido):val.validar(p,'CSV','ilostat')

    def test_gmd_no_cuenta_flags_identificadores_ni_crisis(self):
        p=self.csv('ISO3,year,nGDP,forecast_nGDP,BankingCrisis,income_group\nESP,1950,0,1,1,HIC\n')
        self.assertEqual(list(registros_csv(p,'gmd',[])),[('ESP',1950,'nGDP','0')])

    def test_wid_preserva_percentil_y_seleccion(self):
        p=self.csv('country;variable;percentile;year;value;age;pop\nES;sptinc992j;p90p100;1950;0.4;992;j\nES;otro;p0p100;1950;8;992;j\n')
        r=list(registros_csv(p,'wid',['sptinc992j']))
        self.assertEqual(len(r),1);self.assertEqual(r[0][4],('1950','p90p100','992','j'))

    def test_owid_distingue_precio_y_produccion_misma_etiqueta(self):
        p=self.csv('Entity,Code,Year,Coal\nPais,ESP,1900,1\n')
        x=list(registros_csv(p,'owid',[],'precios'))[0]
        y=list(registros_csv(p,'owid',[],'produccion'))[0]
        self.assertNotEqual(x[2],y[2])

    def test_rar_rechaza_rutas_inseguras_sin_extraer(self):
        p=self.raiz/'fixture.rar';p.write_bytes(b'Rar!fixture')
        with patch.object(val.subprocess,'run',return_value=Mock(returncode=0,stdout=b'../fuera.dta\n')):
            with self.assertRaises(val.ArchivoInvalido):val.validar(p,'RAR')

    def test_matriz_no_rellena_periodo_desconocido_ni_escaneos(self):
        f={'id':'fixture','estado':'descargada','tipo':'documental','archivos':[{'sha256':'a','formato':'PDF','validacion':{'texto_util':False,'requiere_ocr':True}}],
           'matriz':{'periodo':[1900,2026],'regiones':['India'],'temas':['actividad']}}
        r=construir([f]);self.assertEqual(r['documentos_independientes'],1)
        self.assertTrue(all(c['documentos']==0 for c in r['geografica']))
        self.assertEqual(etiquetas({'id':'sin_fecha'})[2],(0,0))
        f['archivos'][0]['validacion']={'texto_util':True};f['control_calidad']={'excluir_texto':True}
        self.assertEqual(construir([f])['documentos_aptos_textualmente'],0)

    def test_limite_declarado_evitar_descarga(self):
        f={'id':'fixture','institucion_id':'test','tipo':'cuantitativa','url':'https://example.test/x','archivo':'x.csv','formato':'CSV','licencia_id':'test'}
        cata={'licencias':{'test':{}}}
        with patch.object(adq,'RAIZ',self.raiz),httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,headers={'content-length':str(adq.MAX_BYTES+1)}))) as c:
            r=adq.adquirir(f,cata,None,c)
        self.assertEqual(r['estado'],'fallida');self.assertFalse(list(self.raiz.rglob('*.part')))

    def test_lote_checkpoint_y_reanudacion_sin_red(self):
        f={'id':'fixture','institucion_id':'test','institucion':'Fixture','tipo':'cuantitativa','url':'https://example.test/x','archivo':'x.csv','formato':'CSV','licencia_id':'test','lote':'uno'}
        p=self.raiz/'catalogo.json';adq.guardar_json(p,{'fuentes':[f],'licencias':{'test':{'url':'https://example.test/licencia'}}})
        llamadas=[]
        def responder(r):llamadas.append(r);return httpx.Response(200,content=b'a,b\n1900,0\n')
        def cliente():return httpx.Client(transport=httpx.MockTransport(responder))
        with patch.object(adq,'RAIZ',self.raiz),patch.object(adq,'cliente_publico',cliente),patch.object(adq.time,'sleep'):
            adq.ejecutar(p,lote='uno');r=adq.ejecutar(p,lote='uno')
            with self.assertRaises(ValueError):adq.ejecutar(p,procesos=4)
        self.assertEqual(len(llamadas),1)
        self.assertEqual(r['fuentes'][0]['resultado_ejecucion'],'cache_verificada')
        m=json.loads((self.raiz/'data/manifests/fuentes.json').read_text(encoding='utf-8'))
        self.assertEqual(m['catalogo_sha256'],adq.huella(p))


if __name__=='__main__':unittest.main()
