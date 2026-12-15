"""Contraste puntual posterior a la congelación B, sin inferencias ni ajuste."""
import json
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from memoria_economica.rag.motor.simple import unidades_literales

def main():
    out=RAIZ/'outputs/fase6'
    if not (out/'seleccion_congelada.json').exists():raise RuntimeError('No consultar anotaciones H antes de fijar B')
    qrels=json.loads((RAIZ/'evaluacion/qrels_desarrollo.json').read_text(encoding='utf-8'))['preguntas']
    cases={'S1':[3712738598806341261,917098329925341584],
           'S2':[147132980865151407,2039462508976636443],
           'S3':[2496059144471783891,2998713687242698185,251309773396761435],
           'S4':[3434935157285985507,8645863063633935448],
           'H1':list(map(int,qrels['Q0031']['fragmentos_con_ancla'])),
           'H2':list(map(int,qrels['Q0021']['fragmentos_con_ancla']))}
    with Recuperador() as r:
        p=PoliticaPermisos();result={}
        for case,ids in cases.items():
            rows=r._filas(ids);result[case]=[]
            for f in rows.values():
                ref=f['referencia'];d=p.documento(ref['archivo_sha256'],f['documento_id'],ref['fuente_id'])
                units=[f['texto'][a:b] for a,b in unidades_literales(f['texto'])]
                result[case].append({'fragmento_id':f['fragmento_id'],'referencia':ref,'texto':f['texto'],
                    'llm_local_autorizado':bool(d and d.get('llm_local_extractos',d['groq_extractos']) and d['local_extractos'] and d['recuperacion_textual']),
                    'unidades_con_cuota_disponible':sum(p.disponible(d,[u]) for u in units) if d else 0})
                print(case,f['fragmento_id'],ref['titulo'],'p',ref['pagina_inicio'],'local',result[case][-1]['llm_local_autorizado'],flush=True)
                if case.startswith('H'):print(f['texto'],flush=True)
        guardar(out/'revision_corpus.json',{'alcance':'Diagnóstico posterior; qrels incompletos, sin ajuste B ni garantías globales.','casos':result})

if __name__=='__main__':main()
