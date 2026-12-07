"""Prueba real de E5 sin red, prefijos, normas y rechazo de entradas excesivas."""
import socket
import time
from unittest.mock import patch
import numpy as np
from memoria_economica.rag.recuperacion.modelo import ModeloE5,memoria_proceso
from memoria_economica.rag.recuperacion.indice import json_atomico
from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora


def main():
    conexiones=[]
    def prohibida(*_,**__):
        conexiones.append(True);raise AssertionError('La inferencia no puede abrir conexiones de red')
    inicio=time.perf_counter()
    with patch.object(socket.socket,'connect',prohibida),patch('socket.create_connection',prohibida):
        modelo=ModeloE5(hilos=4);carga=time.perf_counter()-inicio
        t=time.perf_counter();v=modelo.consulta('¿Qué fue Bretton Woods?');latencia=time.perf_counter()-t
        rechazadas={}
        for caso,textos,tipo in [('pasaje_sin_prefijo',['Sin prefijo'],'pasaje'),('consulta_vacia',['query: '],'consulta'),
            ('pasaje_excesivo',['passage: '+('economía '*800)],'pasaje'),('consulta_excesiva',['query: '+('economía '*800)],'consulta')]:
            try:modelo.representar(textos,tipo=tipo);rechazadas[caso]=False
            except ValueError:rechazadas[caso]=True
    correcto=not conexiones and all(rechazadas.values()) and v.shape==(1,384) and np.isfinite(v).all() and np.isclose(np.linalg.norm(v),1,atol=2e-5)
    json_atomico(RAIZ/'docs/comprobacion_modelo_e5.json',{'fecha_utc':ahora(),'correcto':bool(correcto),'conexion_red_intentadas':len(conexiones),
        'forma_vector':list(v.shape),'norma_l2':float(np.linalg.norm(v)),'carga_segundos':round(carga,3),'consulta_ms':round(latencia*1000,3),
        'rechazos_sin_truncar':rechazadas,'memoria':memoria_proceso(),'nota':'Prueba concurrente con la carga completa; no usar esta latencia como rendimiento aislado de demostración.'})
    print('Prueba real del modelo:',bool(correcto),flush=True)
    raise SystemExit(0 if correcto else 1)


if __name__=='__main__':main()
