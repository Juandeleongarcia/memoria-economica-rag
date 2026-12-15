"""Cuarta estrategia, misma muestra y métricas; no repite los tres ensayos previos."""
from time import perf_counter
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.jerarquica import RecuperacionJerarquica
from evaluar_recuperacion_fase8 import OUT,leer,medir

def main():
    with Recuperador() as r:
        r.preparar();engine=RecuperacionJerarquica(r,RAIZ/'config/lexico_bilingue_ampliado.json')
        for case in leer(OUT/'muestra.json'):
            path=OUT/'recuperacion/conceptual_jerarquica'/(case['id']+'.json')
            if path.exists():continue
            start=perf_counter();print('Inicio ampliado',case['id'],flush=True)
            ev,diag,ordered,rows=engine.buscar(case['pregunta'])
            fids=[f['fragmento_id'] for f in ordered];docids=list(dict.fromkeys(f['documento_id'] for f in ordered))
            metrics=medir(fids,docids,case,r)
            guardar(path,{'caso':case,'estrategia':'conceptual_jerarquica','metricas':metrics,'segundos':perf_counter()-start,
                'ranking':fids,'documentos':docids,'evidencias':ev,'etapas':diag,'diagnostico_contexto':diag})
            print('Fin ampliado',case['id'],metrics['recall_pasajes_20'],round(perf_counter()-start,2),flush=True)

if __name__=='__main__':main()
