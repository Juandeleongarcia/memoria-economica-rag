"""Ablación de compactación sobre candidatos ya guardados: no embeddings ni reranking."""
from time import perf_counter
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.seleccion_conceptual import elegir_por_conceptos
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from evaluar_recuperacion_fase8 import OUT,leer

def main():
    with Recuperador() as r:
        p=PoliticaPermisos()
        for case in leer(OUT/'muestra.json'):
            path=OUT/'recuperacion/contexto_conceptual'/(case['id']+'.json')
            if path.exists():continue
            old=leer(OUT/'recuperacion/conceptual_jerarquica'/(case['id']+'.json'));start=perf_counter()
            p.recargar();chosen=elegir_por_conceptos(old['etapas']['unidades'],case['pregunta'],old['etapas']['plan'],r,p)
            evidence=[{'evidencia_id':'D'+str(u['original_id']),'fragmento_id':u['original_id'],'texto':u['texto'],
                'offset_extracto_inicio':u['inicio'],'offset_extracto_fin':u['fin'],'referencia':u['referencia'],
                'permiso':p.documento(u['referencia']['archivo_sha256'],u['documento_id'],u['referencia']['fuente_id'])} for u in chosen]
            elapsed=perf_counter()-start
            guardar(path,old|{'estrategia':'contexto_conceptual','evidencias':evidence,'segundos':old['segundos']+elapsed,
                'seleccion_adicional_segundos':elapsed,'procedencia':'Mismos candidatos y rankings de conceptual_jerarquica; solo cambia selección final. Tiempo total estimado como suma, no repetición completa.'})
            print(case['id'],[(e['evidencia_id'],e['referencia']['titulo']) for e in evidence],flush=True)

if __name__=='__main__':main()
