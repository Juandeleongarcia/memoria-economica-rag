"""Contratos de persistencia con entradas técnicas aisladas, no evidencia económica."""
import hashlib
import json
import tempfile
import unittest
import sqlite3
from pathlib import Path
from unittest.mock import patch

import faiss
import numpy as np

from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,huella
from memoria_economica.rag.almacenamiento.base import conectar,inicializar,registrar_catalogo
from memoria_economica.rag.recuperacion.indice import actualizar,leer_activo,comprobar_vigencia,IndiceDesactualizado,cargar_faiss
from memoria_economica.rag.recuperacion.modelo import configuracion_modelo,validar_vector


class EncoderTecnico:
    llamadas=0
    def __init__(self,**_):pass
    def representar(self,textos,**_):
        type(self).llamadas+=len(textos)
        vectores=[]
        for s in textos:
            semilla=int(hashlib.sha256(s.encode()).hexdigest()[:16],16)
            v=np.random.default_rng(semilla).normal(size=384).astype('float32');v/=np.linalg.norm(v);vectores.append(v)
        return np.stack(vectores)


class IndiceIncremental(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=RAIZ/'.cache');self.raiz=Path(self.tmp.name)
        self.base=self.raiz/'base.sqlite3';self.dir=self.raiz/'vectores';self.db=conectar(self.base);inicializar(self.db)
        f={'id':'test_vector','institucion':'Ensayo técnico','nombre':'No es fuente histórica','url':'https://example.org','licencia_id':'test','estado':'descargada','tipo':'documental','archivos':[]}
        registrar_catalogo(self.db,{'fuentes':[f]})
        self.db.execute("INSERT INTO archivos(archivo_id,fuente_id,sha256,ruta_local,formato,bytes,descargado_utc,url_descarga,papel) VALUES(1,'test_vector',?,'ensayo.txt','TXT',1,?,'https://example.org','original')",('a'*64,ahora()))
        self.db.execute("INSERT INTO documentos(documento_id,archivo_id,titulo,autor,idioma,clase,version_extractor,fuente_id,metadatos_json) VALUES(1,1,'Ensayo','Autor técnico','es','historico','test','test_vector','{}')")
        self.agregar(1,'entrada técnica uno');self.agregar(2,'entrada técnica dos');self.agregar(3,'entrada técnica tres')
        EncoderTecnico.llamadas=0

    def tearDown(self):self.db.close();self.tmp.cleanup()

    def agregar(self,cid,texto):
        sha=hashlib.sha256(texto.encode()).hexdigest()
        self.db.execute('''INSERT INTO fragmentos(fragmento_id,documento_id,ordinal,texto,offset_inicio,offset_fin,sha256_texto,configuracion_fragmentador,tokens,metadatos_json)
            VALUES(?,1,?,?,0,?,?,?,10,?)''',(cid,cid,texto,len(texto),sha,'test',json.dumps({'entrada_e5':'passage: '+texto})))
        self.db.execute("INSERT INTO cambios_fragmentos(fragmento_id,operacion,sha256_texto,configuracion_fragmentador,fecha_utc) VALUES(?,'alta',?,'test',?)",(cid,sha,ahora()))

    def actualizar(self,**kw):return actualizar(self.base,self.dir,lote=2,hilos=1,modelo_factory=EncoderTecnico,**kw)

    def test_interrupcion_reanudacion_y_repeticion_sin_inferencia(self):
        self.assertEqual(self.actualizar(limite_lotes=1)['estado'],'interrumpido_controlado')
        self.assertFalse((self.dir/'activo.json').exists())
        r=self.actualizar();self.assertEqual(r['generados'],1);self.assertEqual(EncoderTecnico.llamadas,3)
        m,p=leer_activo(self.dir);antes=(huella(p/'indice.faiss'),(p/'indice.faiss').stat().st_mtime_ns)
        self.assertEqual(self.actualizar()['estado'],'sin_cambios');self.assertEqual(EncoderTecnico.llamadas,3)
        self.assertEqual(antes,(huella(p/'indice.faiss'),(p/'indice.faiss').stat().st_mtime_ns))
        indice=cargar_faiss(p/'indice.faiss');self.assertEqual(set(faiss.vector_to_array(indice.id_map)),{1,2,3})

    def test_alta_baja_reactivacion_y_cambio(self):
        self.actualizar();meta,_=leer_activo(self.dir)
        self.db.execute('UPDATE fragmentos SET activo=0 WHERE fragmento_id=2')
        self.db.execute("INSERT INTO cambios_fragmentos SELECT NULL,fragmento_id,'baja',sha256_texto,configuracion_fragmentador,? FROM fragmentos WHERE fragmento_id=2",(ahora(),))
        with self.assertRaises(IndiceDesactualizado):comprobar_vigencia(self.db,meta,configuracion_modelo()[1])
        self.agregar(4,'entrada técnica nueva');r=self.actualizar();self.assertEqual(r['generados'],1)
        _,p=leer_activo(self.dir);i=cargar_faiss(p/'indice.faiss');self.assertEqual(set(faiss.vector_to_array(i.id_map)),{1,3,4})
        self.db.execute('UPDATE fragmentos SET activo=1 WHERE fragmento_id=2')
        self.db.execute("INSERT INTO cambios_fragmentos SELECT NULL,fragmento_id,'alta',sha256_texto,configuracion_fragmentador,? FROM fragmentos WHERE fragmento_id=2",(ahora(),))
        self.assertEqual(self.actualizar()['generados'],0)
        texto='entrada técnica revisada';sha=hashlib.sha256(texto.encode()).hexdigest()
        self.db.execute('UPDATE fragmentos SET texto=?,sha256_texto=?,metadatos_json=? WHERE fragmento_id=1',(texto,sha,json.dumps({'entrada_e5':'passage: '+texto})))
        self.db.execute("INSERT INTO cambios_fragmentos SELECT NULL,fragmento_id,'modificacion',sha256_texto,configuracion_fragmentador,? FROM fragmentos WHERE fragmento_id=1",(ahora(),))
        self.assertEqual(self.actualizar()['generados'],1)
        self.assertEqual(list(self.db.execute('PRAGMA foreign_key_check')),[])

    def test_publicacion_interrumpida_y_reconstruccion_reutiliza_vectores(self):
        self.actualizar();self.agregar(4,'cuarta entrada técnica')
        for etapa in ('archivos','registro','puntero'):
            with self.assertRaises(RuntimeError):self.actualizar(reconstruir=True,fallo_en=etapa)
        self.assertEqual(EncoderTecnico.llamadas,4)
        self.assertEqual(self.actualizar()['estado'],'sin_cambios')
        m,_=leer_activo(self.dir)
        consumidor=self.db.execute('SELECT ultimo_cambio_id FROM consumidores_indices').fetchone()[0]
        self.assertEqual(consumidor,m['ultimo_cambio_id'])
        self.assertEqual(self.actualizar(reconstruir=True)['generados'],0)

    def test_vectores_invalidos_y_archivo_alterado(self):
        for v in (np.zeros(384,dtype='float32'),np.ones(383,dtype='float32'),np.full(384,np.nan,dtype='float32')):
            with self.assertRaises(ValueError):validar_vector(v)
        self.actualizar();_,p=leer_activo(self.dir)
        with (p/'indice.faiss').open('ab') as out:out.write(b'alterado')
        with self.assertRaises(ValueError):leer_activo(self.dir)
        self.assertEqual(self.actualizar(reconstruir=True)['generados'],0)
        self.assertEqual(EncoderTecnico.llamadas,3)
        self.assertEqual(leer_activo(self.dir)[0]['fragmentos'],3)

    def test_retirada_de_todos_los_fragmentos(self):
        self.actualizar();self.db.execute('UPDATE fragmentos SET activo=0')
        self.db.execute("INSERT INTO cambios_fragmentos SELECT NULL,fragmento_id,'baja',sha256_texto,configuracion_fragmentador,? FROM fragmentos",(ahora(),))
        r=self.actualizar();self.assertEqual(r['fragmentos'],0);self.assertEqual(r['generados'],0)
        _,p=leer_activo(self.dir);self.assertEqual(cargar_faiss(p/'indice.faiss').ntotal,0)

    def test_cache_alterada_regenera_solo_la_entrada_invalida(self):
        self.actualizar();clave=configuracion_modelo()[1]
        c=sqlite3.connect(self.dir/clave/'embeddings.sqlite3')
        c.execute('UPDATE embeddings SET vector=? WHERE entrada_sha=(SELECT MIN(entrada_sha) FROM embeddings)',(b'\0'*1536,));c.commit();c.close()
        r=self.actualizar(reconstruir=True)
        self.assertEqual(r['invalidos_detectados'],1);self.assertEqual(r['generados'],1)
        self.assertEqual(EncoderTecnico.llamadas,4)


if __name__=='__main__':unittest.main()
