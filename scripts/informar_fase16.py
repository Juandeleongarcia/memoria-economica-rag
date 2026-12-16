"""Consolida resultados reales y juicios humanos sin nuevas inferencias."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1];DOC=ROOT/'docs/fase16';OUT=ROOT/'outputs/fase16'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def main():
    design=load(DOC/'diseno.json');judges=load(DOC/'juicios.json');records=[]
    lines=['# Fase 16 — respuestas completas del recorrido real de la aplicación',
           'Comparación exploratoria de seis preguntas de desarrollo, sin acceso a las sesenta finales. '
           'Los tiempos incluyen HTTP, recuperación, inferencia, cálculos cuando corresponden, validación y publicación; '
           'excluyen la preparación en frío. Clasificación humana separada del estado automático de la API. '
           'No se equiparan respuestas parciales con correctas. Las fuentes y sus limitaciones son las del corpus existente.']
    private=['# Revisión privada: borradores y pasajes literales',
             'No publicar ni incorporar este archivo al corpus. No son respuestas preparadas: son salidas experimentales.']
    for case in design['preguntas']:
        lines += ['## '+case['id']+' — '+case['pregunta']]
        for mode in ('activa','candidata'):
            key=case['id']+'_'+mode;d=load(OUT/'respuestas'/(key+'.json'));r=d['respuesta'];g=judges[key]
            metric=r.get('metricas',{});gm=metric.get('generacion',{});tid=gm.get('traza_evaluacion')
            trace=load(OUT/'trazas'/mode/(tid+'.json')) if tid else {}
            if not tid:
                matches=[load(p) for p in (OUT/'trazas'/mode).glob('*.json') if json.loads(load(p)['solicitud']['messages'][1]['content'])['pregunta'].endswith(case['pregunta'])]
                if len(matches)==1:trace=matches[0]
            refs=[]
            for ref in r.get('referencias',[]):
                refs.append({k:v for k,v in ref.items() if k!='texto'})
            record={'id':key,'pregunta':case['pregunta'],'modo':mode,'http_status':d['http_status'],
                    'estado_api':r.get('estado'),'respuesta':r.get('respuesta'),
                    'segundos':d['latencia_http_segundos'],'llamadas_llm':metric.get('numero_llamadas',0),
                    'tokens_desconocidos':bool(metric.get('numero_llamadas') and 'tokens_entrada' not in gm),'tokens_entrada':gm.get('tokens_entrada',0),'tokens_salida':gm.get('tokens_salida',0),
                    'fin_generacion':trace.get('metricas',{}).get('done_reason'),
                    'rechazos':metric.get('rechazos_deterministas',[]),'fuentes':refs,**g}
            records.append(record)
            lines += ['### '+('Antes: configuración activa' if mode=='activa' else 'Después: candidata'),
                      r.get('respuesta','Sin respuesta.'),
                      f"**{g['resultado']}**, {d['latencia_http_segundos']:.2f} s; estado API: `{r.get('estado')}`.",
                      g['motivo'], 'Error grave: '+(g['error_grave'] or 'Ninguno identificado.'),
                      'Omisión o matiz: '+(g['omision_o_matiz'] or 'Ninguno relevante identificado.'),
                      'Dimensiones: '+json.dumps(g['dimensiones'],ensure_ascii=False),
                      'Rechazos deterministas: `'+json.dumps(record['rechazos'],ensure_ascii=False)+'`',
                      '### Fuentes utilizadas']
            for ref in refs:
                if 'referencia' not in ref:
                    lines += ['- Referencia cuantitativa trazable: `'+json.dumps(ref,ensure_ascii=False)+'`']
                    continue
                s=ref['referencia'];page=s.get('pagina_inicio');block=s.get('linea_inicio')
                lines += [f"- {ref.get('evidencia_id')}: [{s['titulo']}]({s['url']}); página {page}, bloque {block}; documento `{s['documento_id']}`; SHA-256 `{s['archivo_sha256']}`. {ref['licencia']}. {ref['condicion']}"]
            if not refs:lines += ['Sin referencias documentales publicadas; consultar cálculos o aclaración de la respuesta.']
            if r.get('calculos'):lines += ['### Cálculos ejecutados', '```json\n'+json.dumps(r['calculos'],ensure_ascii=False,indent=2)+'\n```']
            if r.get('limitaciones'):lines += ['### Limitaciones publicadas', '\n'.join('- '+x for x in r['limitaciones'])]
            private += ['## '+key,'### Salida original',trace.get('texto_json','Sin salida recibida; consultar número de llamadas y estado de error.'),
                        '### Borrador normalizado','```json\n'+json.dumps(trace.get('borrador',{}),ensure_ascii=False,indent=2)+'\n```',
                        '### Todos los pasajes recibidos','```json\n'+json.dumps(trace.get('pasajes',{}),ensure_ascii=False,indent=2)+'\n```']
    aggregates={}
    for mode in ('activa','candidata'):
        rows=[r for r in records if r['modo']==mode]
        aggregates[mode]={'preguntas':len(rows),'generaciones':sum(r['llamadas_llm'] for r in rows),
                          'resultados':dict(Counter(r['resultado'] for r in rows)),
                          'errores_graves':sum(bool(r['error_grave']) for r in rows),
                          'media_segundos':mean(r['segundos'] for r in rows),
                          'casos_tokens_desconocidos':sum(r['tokens_desconocidos'] for r in rows),'tokens_entrada':sum(r['tokens_entrada'] for r in rows),'tokens_salida':sum(r['tokens_salida'] for r in rows)}
    save(DOC/'resultados.json',{'agregados':aggregates,'casos':records,'limite':'Muestra exploratoria, no estimación poblacional.'})
    (DOC/'respuestas_completas.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    (OUT/'evidencias_revision.md').write_text('\n\n'.join(private)+'\n',encoding='utf-8')
    print(json.dumps(aggregates,ensure_ascii=False))

if __name__=='__main__':main()
