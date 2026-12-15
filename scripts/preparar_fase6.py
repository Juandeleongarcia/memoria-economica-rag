"""Protocolo previo y evidencias manuales DIAGNÓSTICAS, privadas y no indexadas."""
import json
from memoria_economica.evaluacion.referencias import RAIZ,banco,guardar,sha
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from memoria_economica.rag.motor.simple import validar_contexto_local

OUT=RAIZ/'outputs/fase6'
CASES=[('S1','historica','¿Cómo cambió el sistema monetario internacional tras Bretton Woods?'),
       ('S2','comparativa','¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979?'),
       ('S3','historica','¿Qué factores contribuyeron a la Gran Depresión y qué políticas se adoptaron para combatirla?'),
       ('S4','mixta','¿Qué consecuencias tuvo la crisis financiera de 2008 sobre el desempleo español?')]


def cortar(f,start,end):
    a=f['texto'].index(start);b=f['texto'].index(end,a)+len(end);text=f['texto'][a:b]
    if not 100<=len(text)<=900:raise ValueError('La selección manual no cabe en una unidad literal: '+str(len(text)))
    return {'evidencia_id':'D'+str(f['fragmento_id']),'fragmento_id':f['fragmento_id'],'texto':text,
        'offset_extracto_inicio':a,'offset_extracto_fin':b,'referencia':f['referencia']}


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    bank={q['id']:q for q in banco('desarrollo')}
    cases=[{'id':i,'categoria':c,'pregunta':q,'uso':'desarrollo'} for i,c,q in CASES]
    for name,qid in [('H1','Q0031'),('H2','Q0021')]:
        cases.append({'id':name,'categoria':'historica','pregunta':bank[qid]['pregunta'],'id_banco':qid,'uso':'no usar para diseño ni selección de configuración'})
    manifest={'base':'1f93636','casos':cases,'max_generaciones':12,
        'diseno':'S1/S2: A JSON actual, B natural, C manual JSON y C manual natural; S3/S4/H1/H2: B natural. 12 en total.',
        'comparacion_formatos':'C JSON/natural: mismos extractos, instrucciones comunes, máximo dos párrafos/75 palabras y num_predict=320.',
        'contextos_caracteres':[1400,2400],'ablaciones':['sin reranking/sin diversidad','sin reranking/diversidad suave','reranking/sin diversidad','reranking/diversidad suave'],
        'limite':'Seis preguntas, solo dos tríadas pareadas y dos consultas de desarrollo fuera del ajuste; no test final independiente.',
        'sha_permisos':sha(RAIZ/'config/permisos_contexto.json'),'sha_indice_puntero':sha(RAIZ/'indexes/e5/activo.json')}
    manifest['version']=1;manifest['max_caracteres_unidad']=900
    path=OUT/'protocolo_v1.json'
    if path.exists() and json.loads(path.read_text(encoding='utf-8'))!=manifest:raise ValueError('Protocolo ya congelado')
    guardar(path,manifest)
    if (OUT/'manual_v1/S1.json').exists() and (OUT/'manual_v1/S2.json').exists():
        print('Protocolo y selección manual ya conservados.');return
    with Recuperador() as r:
        ids=[3712738598806341261,917098329925341584,147132980865151407,2039462508976636443]
        f=r._filas(ids);p=PoliticaPermisos()
        selected={
            'S1':[cortar(f[ids[0]],'El sistema monetario de Bretton Woods','dólar.'),
                  cortar(f[ids[1]],'El sistema monetario de Bretton Woods finalizaba','mundial de tipos de cambio flexibles.')],
            'S2':[cortar(f[ids[2]],'However, despite these marked differences','tendencies of domestic origin — with the significant exception of the United States.'),
                  cortar(f[ids[3]],'As shown in the graph opposite','employment.')]
        }
        for key,rows in selected.items():
            for e in rows:
                ref=e['referencia'];d=p.documento(ref['archivo_sha256'],f[e['fragmento_id']]['documento_id'],ref['fuente_id']);e['permiso']=d
            validar_contexto_local([{'id':e['evidencia_id'],'texto':e['texto']} for e in rows],r,p)
            guardar(OUT/'manual_v1'/(key+'.json'),{'uso':'SOLO diagnóstico C; no leído en producción ni incorporado al corpus/índice.',
                'suficiencia':'S1: diseño institucional, cambio fijo ajustable y final de convertibilidad; S2: efectos macroeconómicos y costes laborales. No exige ni autoriza completar otras dimensiones sin soporte.',
                'evidencias':rows})
            print(key,[(e['evidencia_id'],len(e['texto'])) for e in rows],flush=True)


if __name__=='__main__':main()

