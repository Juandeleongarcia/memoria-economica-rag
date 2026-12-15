"""Proyección extractiva final desde checkpoints; ninguna inferencia ni red."""
import json,re
from time import perf_counter
from memoria_economica.evaluacion.referencias import RAIZ,guardar
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.recuperacion.explicativa import DIR,leer,PoliticaExplicativa
from memoria_economica.rag.motor.hibrido import pertinentes,conservar_literal,respuesta_extractiva

def main():
    out=RAIZ/'outputs/fase10';doc=RAIZ/'docs/fase10';doc.mkdir(exist_ok=True)
    units={u['fragmento_id']:u for u in (json.loads(s) for s in (DIR/'unidades.jsonl').read_text(encoding='utf-8').splitlines())}
    r=Recuperador();original=r._filas
    r._filas=lambda ids:original([int(i) for i in ids if int(i) not in units])|{int(i):units[int(i)] for i in ids if int(i) in units}
    policy=PoliticaExplicativa();records=[];text=['# Respuestas completas A/B/C — fase 10','',
        'C es una proyección posterior de B, sin otra inferencia. Se conservan las salidas B originales. Extractos en idioma original y cobertura parcial. No se certifican paráfrasis por coincidencia temática.','']
    try:
        for path in sorted((out/'resultados').glob('*.json')):
            x=leer(path);mode=x['id'].rsplit('_',1)[1];res=x['respuesta'];text.extend(['## '+x['id'],'',x['pregunta'],'',res['respuesta'],'',
                 'Limitaciones: '+json.dumps(res['limitaciones'],ensure_ascii=False),'',f"Total A/B registrado: {x['total_segundos']:.2f} s.",''])
            row={'id':x['id'],'pregunta':x['pregunta'],'respuesta':res['respuesta'],'segundos':x['total_segundos'],'memoria':x['memoria'],
                 'metricas':{k:v for k,v in res['metricas'].items() if k not in ('recuperacion_detalle','parametros')},'estado':res['estado']}
            if mode=='B':
                ev=leer(out/'contextos'/f"{x['id']}.json")['evidencias'];start=perf_counter();selected=pertinentes(x['pregunta'],ev)
                kept=conservar_literal(res['respuesta'],selected)
                prefix=[]
                if res['evidencias_cuantitativas']:
                    for block in res['respuesta'].split('\n\n'):
                        if re.search(r'\[D\d+\]',block):break
                        prefix.append(block)
                answer='\n\n'.join(prefix+([kept] if kept else [])+[respuesta_extractiva(x['pregunta'],selected,r,policy)])
                row.update(respuesta_C=answer,referencias_C=selected,postprocesamiento_C_segundos=perf_counter()-start)
                text.extend(['### C final — respaldo literal','',answer,'','Referencias:',*['- ['+e['referencia']['titulo']+']('+e['referencia']['url']+') — '+e['evidencia_id'] for e in selected],''])
                raw=out/'brutas'/f"{x['id']}.json"
                if raw.exists():text.extend(['### Salida bruta anterior a validación','',leer(raw).get('texto','Sin texto'), ''])
            records.append(row)
        (doc/'respuestas_completas.md').write_text('\n'.join(text).rstrip()+'\n',encoding='utf-8')
        guardar(doc/'resultados.json',{'resultados':records,'resultados_pendientes':12-len(records),
            'limites':'C mantiene estado parcial; literalidad no acredita pertinencia o cobertura. Tiempo C = A/B más posprocesamiento, sin fingir nueva ejecución independiente. RSS solo proceso Python; comparaciones comparten cachés.'})
        print('Resultados',len(records),'de 12; ninguna llamada nueva.')
    finally:r.close()

if __name__=='__main__':main()
