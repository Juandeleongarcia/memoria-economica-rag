import unittest
from copy import deepcopy
from types import SimpleNamespace
from memoria_economica.rag.motor.descriptivo import analizar,comparar,mostrar
from memoria_economica.rag.motor.facetas import historicas
from memoria_economica.rag.motor.geografia import resolver
from memoria_economica.rag.almacenamiento.calculos import SeriesIncompatibles

def punto(y,v,pais='ESP'):
    return {'fuente_id':'prueba','codigo_original':'tasa','indicador_id':'inflacion','unidad_id':'pct','frecuencia':'A','ajuste_estacional':'NSA','dimensiones_json':'{}','metodologia':'prueba','territorio_id':pais,'estado':'observado','valor_decimal':str(v),'periodo_inicio':f'{y}-01-01','periodo_fin':f'{y}-12-31','periodo_original':str(y),'magnitud':'porcentaje','unidad':'%','observacion_id':y,'serie_id':1,'edicion_id':1,'valor_original':str(v),'calculo_habilitado':True}

class TestFase5A(unittest.TestCase):
    def test_tasas_en_puntos_y_fuentes_intactas(self):
        datos=[punto(2010,'2.123456'),punto(2011,'4'),punto(2012,'1.2'),punto(2013,'3.123456')];before=deepcopy(datos)
        texto,cs=analizar(datos,'España','Inflación');self.assertEqual(datos,before)
        self.assertEqual(cs[0]['resultado_decimal'],'1.000000');self.assertEqual(cs[0]['unidad'],'puntos porcentuales')
        self.assertIn('2012',' '.join(texto));self.assertTrue(any('inversiones' in t for t in texto))
        self.assertTrue(all(c['referencias'] for c in cs))
    def test_no_inventar_cambio_anual_en_hueco(self):
        _,cs=analizar([punto(2000,1),punto(2003,7)],'España','Tasa')
        self.assertFalse(any(c['operacion']=='cambio_entre_periodos' for c in cs))
    def test_comparacion_mismo_periodo_y_similitudes(self):
        a=[punto(2000,1),punto(2001,3)];b=[punto(2000,2,'FRA'),punto(2001,4,'FRA')]
        texto,cs=comparar([a,b],{'ESP':'España','FRA':'Francia'},'Tasa')
        self.assertEqual(cs[0]['resultado_decimal'],'1');self.assertIn('dirección',' '.join(texto))
    def test_rechazar_unidades_incompatibles(self):
        a=punto(2000,1);b=punto(2000,2,'FRA');b['unidad_id']='otra'
        with self.assertRaises(SeriesIncompatibles):comparar([[a],[b]],{'ESP':'España','FRA':'Francia'},'Tasa')
    def test_redondeo_solo_presentacion(self):
        self.assertEqual(mostrar('1234.56789'),'1.234,57');self.assertIn('menos',mostrar('.0001'))
    def test_niveles_admiten_variacion_relativa(self):
        datos=[punto(2000,100),punto(2001,121)]
        for o in datos:o.update(magnitud='moneda',unidad='EUR')
        _,cs=analizar(datos,'España','Nivel')
        self.assertEqual(next(c for c in cs if c['operacion']=='variacion_relativa_descriptiva')['resultado_decimal'],'21.00')
    def test_datos_no_habilitados_no_generan_calculos(self):
        datos=[punto(2000,1),punto(2001,2)]
        for o in datos:o['calculo_habilitado']=False
        texto,cs=analizar(datos,'España','Valor');self.assertTrue(texto);self.assertEqual(cs,[])
    def test_descomponer_elipsis_sin_respuestas_prefabricadas(self):
        qs=historicas('¿Qué diferencias hubo entre las crisis de 1997 y 2001?')
        self.assertEqual(len(qs),2);self.assertIn('1997',qs[0]);self.assertNotIn('2001',qs[0]);self.assertIn('2001',qs[1])
    def test_gentilicios_e_idiomas(self):
        filas=[{'territorio_id':'ESP','nombre':'Spain'},{'territorio_id':'FRA','nombre':'France'}]
        self.assertEqual(resolver('desempleo español',filas)[0],['ESP'])
        self.assertEqual(resolver('French inflation',filas)[0],['FRA'])
    def test_pregunta_mixta_y_ventana_explicita(self):
        from memoria_economica.rag.motor.local import MotorLocal
        m=MotorLocal.__new__(MotorLocal);m.catalogo=SimpleNamespace(alias={'desempleo':{'desempleo'}},fuentes_solicitadas=lambda *a:[])
        m.q=SimpleNamespace(_db=SimpleNamespace(execute=lambda *a:[{'territorio_id':'ESP','nombre':'Spain'}]))
        p=m.interpretar_local('¿Qué consecuencias tuvo la crisis de 2001 sobre el desempleo español?')
        self.assertEqual(p.intencion,'mixta');self.assertEqual(p.territorios,['ESP']);self.assertEqual((p.desde,p.hasta),('2000','2006'));self.assertTrue(m._intervalo_interpretado)
