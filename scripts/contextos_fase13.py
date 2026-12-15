"""Reutiliza rankings ya guardados; cero llamadas a E5, reranker o LLM."""
from types import SimpleNamespace
from tokenizers import Tokenizer
from diagnosticar_fase13 import OUT,DOC,RAIZ,fusion,contexto,conocido,normalizar,guardar,leer
from memoria_economica.rag.recuperacion.explicativa import PoliticaExplicativa


def main():
    t=Tokenizer.from_file(str(RAIZ/leer(RAIZ/'config/tokenizador_e5.json')['ruta_local']))
    tokenizer=SimpleNamespace(encode=lambda text,**kwargs:t.encode(text).ids)
    c=SimpleNamespace(policy=PoliticaExplicativa());known=conocido();summary=[]
    for path in sorted((OUT/'federada').glob('*.json')):
        d=leer(path);old=leer(OUT/'diagnostico'/path.name);case=d['caso'];pool={u['fragmento_id']:u for u in d['filas']};records={}
        for k in (1,5,20,60):
            rank=fusion([d['rankings']['F_semantica_federada'],old['rankings']['B']],k=k)
            for fit in (False,True):
                for n in (2,4):
                    for budget in (500,900,1200):
                        name=f'I_k{k}_fit{int(fit)}_{n}_{budget}'
                        saved=OUT/'contextos'/(case['id']+'_'+name+'.json')
                        ev=leer(saved)['evidencias'] if saved.exists() else contexto(case['pregunta'],[pool[i] for i in rank],c,tokenizer,count=n,budget=budget,ajustar_cupo=fit)
                        hits=[any(normalizar(a['texto']) in normalizar(e['texto']) for e in ev) for a in known[case['id']]]
                        records[name]={'soportes':hits,'fragmentos':len(ev),'tokens_proxy_e5':len(tokenizer.encode('\n'.join(e['texto'] for e in ev)))}
                        guardar(OUT/'contextos'/(case['id']+'_'+name+'.json'),{'caso':case,'evidencias':ev})
        summary.append({'id':case['id'],'variantes':records});print('Contextos',case['id'],'guardados',flush=True)
    variants=summary[0]['variantes'];totals={k:sum(sum(c['variantes'][k]['soportes']) for c in summary) for k in variants}
    guardar(DOC/'contextos.json',{'limite':'Seis casos de desarrollo, localizadores parciales. Grid fijo k=1,5,20,60; ajuste literal al cupo, 2/4 fragmentos y 500/900/1200 tokens E5 proxy. No es una prueba de calidad generativa.', 'soportes_recuperados_sobre12':totals,'casos':summary})
    print(sorted(totals.items(),key=lambda x:-x[1])[:12],flush=True)


if __name__=='__main__':main()
