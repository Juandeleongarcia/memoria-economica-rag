"""Pequeño contraste de recuperación real, no evaluación conversacional del RAG."""
import json
from statistics import median
from dataclasses import asdict
from memoria_economica.rag.recuperacion.buscador import Recuperador,Filtros
from memoria_economica.rag.recuperacion.indice import json_atomico
from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora

CASOS=[
 ('depresion','¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron?',None),
 ('bretton','¿Cómo cambió el sistema monetario internacional tras Bretton Woods?',None),
 ('estabilizacion','¿Qué medidas introdujo el Plan de Estabilización español de 1959?',None),
 ('petroleo','¿Cómo afectó la crisis del petróleo de 1973 a la inflación?',None),
 ('crisis2008','¿Cómo se propagó la crisis financiera de 2008 y qué efectos económicos tuvo?',None),
 ('china','¿Cómo se transformó la industrialización de China desde las reformas de 1978?',None),
 ('india','¿Qué cambios caracterizaron la historia económica de India tras la independencia?',None),
 ('japon','¿Qué factores explican la industrialización y el crecimiento de Japón en la posguerra?',None),
 ('deuda_latina','¿Qué desencadenó la crisis de deuda latinoamericana de 1982?',None),
 ('monetaria','¿Cómo respondió la política monetaria europea a la crisis financiera y de deuda?',None),
 ('es_a_en','¿Qué relación tuvo el patrón oro con la Gran Depresión?',Filtros(idiomas=('en',))),
 ('ambigua','crisis',None),
 ('sin_evidencia','¿Cuál fue el saldo fiscal del reino de Atlántida en 2099?',None),
 ('filtro_sin_fuente','Bretton Woods',Filtros(fuentes=('fuente_inexistente_de_prueba',)))
]


def main():
    completos=[];publicos=[]
    with Recuperador() as buscador:
        frio=buscador.buscar('Bretton Woods',top_k=3)
        for cid,consulta,filtros in CASOS:
            for metodo in ('semantica','lexica','hibrida'):
                r=buscador.buscar(consulta,metodo,top_k=5,filtros=filtros)
                completos.append({'caso':cid,'filtros':asdict(filtros) if filtros else None,**r})
                publicos.append({'caso':cid,'consulta':consulta,'metodo':metodo,'filtros':asdict(filtros) if filtros else None,
                    'estado':r['estado'],'tiempos_ms':r['tiempos_ms'],'diagnostico':r['diagnostico'],
                    'resultados':[{'fragmento_id':f['fragmento_id'],'documento_id':f['documento_id'],'referencia':f['referencia'],
                        'idioma':f['idioma'],'tokens':f['tokens'],'rangos':f['rangos'],'puntuaciones':f['puntuaciones'],
                        'control_contextual':f.get('control_contextual'),'prioridad_contextual':f.get('prioridad_contextual'),
                        'puntuacion_rrf':f['puntuacion_rrf']} for f in r['resultados']]})
                print(cid,metodo,len(r['resultados']),r['tiempos_ms'],flush=True)
    resumen={}
    for metodo in ('semantica','lexica','hibrida'):
        rows=[r['tiempos_ms'] for r in publicos if r['metodo']==metodo]
        resumen[metodo]={k:{'mediana_ms':median(r[k] for r in rows if k in r),'minimo_ms':min(r[k] for r in rows if k in r),'maximo_ms':max(r[k] for r in rows if k in r)} for k in set().union(*(r.keys() for r in rows))}
    json_atomico(RAIZ/'data/processed/pruebas_recuperacion_completas.json',{'fecha_utc':ahora(),'resultados':completos})
    json_atomico(RAIZ/'docs/comprobacion_recuperacion.json',{'fecha_utc':ahora(),'casos':len(CASOS),'primera_consulta_fria_ms':frio['tiempos_ms'],
        'resumen_latencias':resumen,'resultados':publicos,'limite':'Comprobaciones pequeñas con revisión posterior de fragmentos; sin gold set exhaustivo, sin métricas Recall@K ni evaluación de respuestas del LLM.'})


if __name__=='__main__':main()
