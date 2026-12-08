"""Regresiones de salida documental: originales sintéticos, cero red/credenciales."""
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from memoria_economica.rag.motor.permisos import PoliticaPermisos,PermisoDenegado,narrativo_propio
from memoria_economica.rag.motor.contexto import Contexto
from memoria_economica.rag.motor.motor import MotorRAG
from memoria_economica.rag.motor.esquemas import Borrador,Respuesta
from memoria_economica.rag.motor.cuotas import Presupuesto
from memoria_economica.llm.cliente import ResultadoGroq
from memoria_economica.llm.errores import ErrorSolicitudGroq
from memoria_economica.rag.recuperacion.buscador import Filtros,admite

RAIZ=Path(__file__).resolve().parents[1]
tempfile.tempdir=str(RAIZ/'.cache')
TEXTO='La crisis sintética redujo la actividad de las empresas. El documento atribuye este descenso a una contracción del crédito interno.'
SHA='a'*64


def decision(**cambios):
    return dict(archivo_sha256=SHA,documento_id=1,fuente_id='ficticia',titulo='Obra sintética',
        institucion='Titular sintético',url_original='https://example.org/obra',licencia='Permiso sintético',condicion='Atribución sintética',justificacion='Revisión sintética',
        groq_extractos=True,local_extractos=True,recuperacion_textual=True,max_caracteres_por_consulta=1800,
        palabras_obra=1000,max_palabras_acumuladas=None,fraccion_maxima=None,perfil_verificado='ficticio')|cambios


class TestPermisos(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.ruta=Path(self.tmp.name)/'permisos.json';self.libro=Path(self.tmp.name)/'cuotas.sqlite3'
        self.guardar(decision());self.p=PoliticaPermisos(self.ruta,self.libro)
        self.f={'documento_id':1,'fragmento_id':1,'texto':TEXTO,'sha256_texto':hashlib.sha256(TEXTO.encode()).hexdigest(),
            'referencia':{'archivo_sha256':SHA,'documento_id':1,'fuente_id':'ficticia','titulo':'Obra sintética','autor':'Autor sintético'}}
        self.rec=SimpleNamespace(_filas=lambda ids:{1:self.f} if 1 in ids else {})
        self.e={'id':'D1','texto':TEXTO}

    def guardar(self,d,version=2):
        self.ruta.write_text(json.dumps({'version':version,'documentos':{SHA:d}}),encoding='utf-8')

    def motor(self,cliente):
        m=MotorRAG.__new__(MotorRAG);m.cliente=cliente;m.recuperador=self.rec
        m.contexto=SimpleNamespace(politica=self.p);m.presupuesto=Presupuesto();m._pendientes={};m._solicitud=('c','s','h')
        return m

    def cliente(self,accion=None):
        class Cliente:
            llamadas=0
            def generar(s,*a,**kw):
                s.llamadas+=1
                if accion:accion(s)
                return ResultadoGroq('',Borrador(afirmaciones=[],aspectos_sin_evidencia=[]),'openai/gpt-oss-120b',.1,10,10,20,{})
        return Cliente()

    def llamar(self,m,etapa='generacion'):
        return m._llamar(etapa,{'pregunta':'Consulta sintética','evidencias':[self.e]},'Instrucciones',Borrador,{'llamadas':[],'reintentos':0})

    def test_literal_canonico_no_confia_en_metadatos_payload(self):
        e=self.e|{'titulo':'Título falsificado','fuente':'otra','permiso':True}
        c=self.p.validar_salida([e],self.rec)[0]
        self.assertEqual(c['titulo'],'Obra sintética');self.assertEqual(c['fuente'],'ficticia')
        self.assertIn('Atribución sintética',c['condiciones']);self.assertEqual(c['texto'],TEXTO)

    def test_sha_no_revisado_no_se_autoriza_por_flag(self):
        self.f['referencia']['archivo_sha256']='b'*64
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e|{'permiso':True}],self.rec)

    def test_identidad_documento_no_se_suplanta(self):
        self.f['documento_id']=2
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_fuente_no_se_suplanta(self):
        self.f['referencia']['fuente_id']='otra'
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_texto_transformado_no_se_envia(self):
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e|{'texto':TEXTO.replace('redujo','incrementó')}],self.rec)

    def test_corrupcion_original_bloquea(self):
        self.f['sha256_texto']='b'*64
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e],self.rec)

    def test_entero_booleano_o_version_heredada_no_autorizan(self):
        self.guardar(decision(groq_extractos=1))
        with self.assertRaises(PermisoDenegado):self.p.recargar()
        self.guardar(decision(),version=1)
        with self.assertRaises(PermisoDenegado):self.p.recargar()

    def test_documento_bloqueado_no_alcanza_sdk(self):
        self.guardar(decision(groq_extractos=False));c=self.cliente()
        with self.assertRaises(PermisoDenegado):self.llamar(self.motor(c))
        self.assertEqual(c.llamadas,0)

    def test_revocacion_entre_generacion_y_revision(self):
        c=self.cliente();m=self.motor(c);self.llamar(m)
        self.guardar(decision(groq_extractos=False))
        with self.assertRaises(PermisoDenegado):self.llamar(m,'validacion')
        self.assertEqual(c.llamadas,1)

    def test_revocacion_tambien_invalida_cache_etapa(self):
        c=self.cliente();m=self.motor(c);self.llamar(m)
        self.guardar(decision(groq_extractos=False))
        with self.assertRaises(PermisoDenegado):self.llamar(m)
        self.assertEqual(c.llamadas,1)

    def test_reparacion_no_reenvia_contexto_revocado(self):
        def accion(c):
            self.guardar(decision(groq_extractos=False))
            e=ErrorSolicitudGroq('Error sintético');e.codigo='json_validate_failed';raise e
        c=self.cliente(accion)
        with self.assertRaises(PermisoDenegado):self.llamar(self.motor(c))
        self.assertEqual(c.llamadas,1)

    def test_limite_acumulado_persistente_y_repeticion_idempotente(self):
        d=decision(max_palabras_acumuladas=5)
        self.p.reservar([(d,'uno dos tres')]);self.p.reservar([(d,'uno dos tres')])
        nueva=PoliticaPermisos(self.ruta,self.libro)
        with self.assertRaises(PermisoDenegado):nueva.reservar([(d,'cuatro cinco seis')])
        nueva.reservar([(d,'cuatro cinco')])

    def test_reserva_multidocumento_es_atomica(self):
        d=decision(max_palabras_acumuladas=3)
        with self.assertRaises(PermisoDenegado):self.p.reservar([(d,'uno dos'),(d,'tres cuatro')])
        self.p.reservar([(d,'cinco seis siete')])

    def test_porcentaje_y_limite_absoluto_se_aplican_juntos(self):
        d=decision(max_palabras_acumuladas=400,palabras_obra=20,fraccion_maxima=.1)
        with self.assertRaises(PermisoDenegado):self.p.reservar([(d,'uno dos tres')])

    def test_no_tablas_copyright_ni_citas_de_terceros(self):
        for t in (TEXTO+' “Tercero”',TEXTO+' Copyright',TEXTO+'\nSource: otra obra',TEXTO+'\t1\t2'):
            self.assertFalse(narrativo_propio(t))

    def test_limite_por_consulta_es_conjunto(self):
        self.guardar(decision(max_caracteres_por_consulta=len(TEXTO)+1))
        with self.assertRaises(PermisoDenegado):self.p.validar_salida([self.e,self.e],self.rec)

    def test_local_permitido_nunca_forma_contexto_remoto(self):
        self.guardar(decision(groq_extractos=False));self.p.recargar()
        candidato=self.f|{'referencia':self.f['referencia']}
        rec=SimpleNamespace(buscar=lambda *a,**kw:{'resultados':[candidato],'tiempos_ms':{}})
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):c=Contexto(rec)
        plan=SimpleNamespace(pregunta_resuelta='crisis crédito',territorios=[],documentos=[])
        remotas,_=c.recuperar(plan)
        self.assertFalse(remotas);self.assertEqual(c.locales[0]['texto'],TEXTO)
        self.assertFalse(c.locales[0]['enviado_a_groq'])

    def test_sin_permiso_local_solo_bibliografia(self):
        self.guardar(decision(groq_extractos=False,local_extractos=False));self.p.recargar()
        rec=SimpleNamespace(buscar=lambda *a,**kw:{'resultados':[self.f],'tiempos_ms':{}})
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):c=Contexto(rec)
        c.recuperar(SimpleNamespace(pregunta_resuelta='crisis',territorios=[],documentos=[]))
        self.assertNotIn('texto',c.locales[0]);self.assertEqual(c.locales[0]['tipo'],'referencia_bibliografica')

    def test_exclusion_antes_de_recuperar_texto(self):
        self.guardar(decision(groq_extractos=False,local_extractos=False,recuperacion_textual=False));self.p.recargar()
        def buscar(*a,**kw):
            self.assertIn(1,kw['filtros'].documentos_excluidos)
            return {'resultados':[],'tiempos_ms':{}}
        with patch('memoria_economica.rag.motor.contexto.PoliticaPermisos',return_value=self.p):c=Contexto(SimpleNamespace(buscar=buscar))
        c.recuperar(SimpleNamespace(pregunta_resuelta='Obra sintética',territorios=[],documentos=[]))
        self.assertFalse(admite({'documento_id':1},Filtros(documentos_excluidos=(1,)))[0])

    def test_respuestas_antiguas_no_necesitan_nuevo_campo(self):
        r=Respuesta(conversacion_id='c',consulta_id='q',pregunta='p',respuesta='r',estado='insuficiente')
        self.assertEqual(Respuesta.model_validate_json(r.model_dump_json()).evidencias_locales,[])


if __name__=='__main__':unittest.main()
