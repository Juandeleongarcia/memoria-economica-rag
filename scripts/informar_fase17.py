"""Consolida salidas HTTP guardadas: no consulta el corpus ni llama al modelo."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/fase17';DOC=ROOT/'docs/fase17'

def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def fuentes(r):
    result={}
    for ref in r.get('referencias',[]):
        if 'referencia' in ref:
            s=ref['referencia'];key=s['documento_id']
            row=result.setdefault(key,{'titulo':s['titulo'],'url':s['url'],'fuente_id':s['fuente_id'],'paginas':[],'evidencias':[],
                                      'licencia':ref.get('licencia'),'condicion':ref.get('condicion')})
            row['evidencias'].append(ref.get('evidencia_id'))
            page=s.get('pagina_inicio') or s.get('linea_inicio')
            if page not in row['paginas']:row['paginas'].append(page)
        elif ref.get('serie_id'):
            key=ref['serie_id'];row=result.setdefault(key,{'titulo':ref.get('codigo_original',ref['fuente_id']),
                    'fuente_id':ref['fuente_id'],'serie_id':key,'edicion_id':ref.get('edicion_id'),'url':ref.get('url_original'),
                    'archivo_sha256':ref.get('archivo_sha256'),'periodos':[],'evidencias':[]})
            row['periodos'].append(ref.get('periodo_original'));row['evidencias'].append(ref.get('evidencia_id'))
        elif ref.get('evidencia_id'):
            result[ref['evidencia_id']]={k:v for k,v in ref.items() if k!='texto'}
    return list(result.values())

def main():
    design=load(DOC/'diseno.json');juicios=load(DOC/'juicios.json')
    before={r['consulta_id']:json.loads(r['respuesta']) for r in load(OUT/'manuales_antes.json')}
    lines=['# Fase 17 — respuestas completas y revisión factual',
           '16 de diciembre de 2026. Antes: consultas reales del usuario, recuperadas del historial. '
           'Resultados: solicitudes reales a `/api/preguntas`, con recuperación automática; sin contextos elegidos manualmente. '
           'R2, R3, N1 y N2 muestran el candidato RECHAZADO, no la producción. R1, R4, R5, R6, N3, N4, N5 y N6 son comprobaciones del comportamiento conservado/activo. '
           'Los tiempos anteriores son métricas internas del servidor; los nuevos son tiempo HTTP completo, excluida la preparación en frío. '
           'No son magnitudes idénticas. Los juicios humanos no equivalen al estado automático de la API. '
           'Las respuestas siguientes son salidas del sistema, incluso cuando contienen errores señalados; no constituyen una explicación histórica corregida por el evaluador.']
    records=[]
    for case in design['preguntas']:
        d=load(OUT/'respuestas'/(case['id']+'.json'));r=d['respuesta'];g=juicios[case['id']]
        profile='candidata_rechazada' if case['id'] in {'R2','R3','N1','N2'} else 'activa'
        old=before.get(case.get('antes_consulta_id'));record={'id':case['id'],'pregunta':case['pregunta'],'perfil':profile,
            'antes':None if not old else {'respuesta':old['respuesta'],'segundos_servidor':old['metricas'].get('total_segundos'),'fuentes':fuentes(old)},
            'despues':{'respuesta':r.get('respuesta'),'segundos_http':d['segundos'],'estado_api':r.get('estado'),
                      'fuentes':fuentes(r),'limitaciones':r.get('limitaciones',[]),'llamadas':r.get('metricas',{}).get('numero_llamadas',0),
                      'traza':r.get('metricas',{}).get('generacion',{}).get('traza_evaluacion'),
                      'rechazos':r.get('metricas',{}).get('rechazos_deterministas',[])},'revision':g}
        records.append(record);lines+=['## '+case['id']+' — '+case['pregunta']]
        if old:lines+=['### Antes — historial del usuario',old['respuesta'],f"Tiempo registrado por el servidor: {record['antes']['segundos_servidor']:.3f} s.",
                      'Fuentes anteriores: `'+json.dumps(fuentes(old),ensure_ascii=False)+'`']
        else:lines+=['### Antes','Pregunta nueva; no existe respuesta anterior comparable.']
        lines+=['### Resultado medido — '+profile,r.get('respuesta','Sin respuesta.'),
                f"**{g['resultado']}**, {d['segundos']:.3f} s HTTP. Estado API: `{r.get('estado')}`.",
                g['motivo'],'Error grave: '+(g.get('error_grave') or 'Ninguno identificado.'),
                '### Fuentes y trazabilidad','```json\n'+json.dumps(fuentes(r),ensure_ascii=False,indent=2)+'\n```']
        if r.get('limitaciones'):lines+=['### Limitaciones publicadas','\n'.join('- '+s for s in r['limitaciones'])]
    traces=[load(p) for p in (OUT/'trazas').glob('*.json')]
    stats={'preguntas_distintas':len(records),'resultados':dict(Counter(r['revision']['resultado'] for r in records)),
           'media_http_segundos':mean(r['despues']['segundos_http'] for r in records),
           'advertencia_perfiles':'Los doce registros reúnen ocho controles activos y cuatro candidatos rechazados; no son una tasa de éxito de la aplicación activa.',
           'por_perfil':{p:dict(Counter(r['revision']['resultado'] for r in records if r['perfil']==p)) for p in ['activa','candidata_rechazada']},
           'generaciones_totales_perfiles':len(traces),'trazas_terminadas':sum('texto_json' in t for t in traces),
           'tokens_entrada_registrados':sum(t.get('metricas',{}).get('prompt_eval_count',0) for t in traces),
           'tokens_salida_registrados':sum(t.get('metricas',{}).get('eval_count',0) for t in traces),
           'advertencia':'Muestra exploratoria de desarrollo; no acredita el 80 % ni generalización. Las trazas incluyen todos los perfiles, no solo el cierre.'}
    save(DOC/'resultados.json',{'resumen':stats,'casos':records})
    (DOC/'respuestas_completas.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    discarded=['# Fase 17 — ensayos conservados, no activados',
               'Salidas HTTP originales de perfiles descartados o sustituidos. No incorporar al corpus ni a ejemplos del prompt. '
               'La síntesis ampliada y por apartados se descartó por errores de ámbito, atribución y flujo/stock. '
               'Algunos registros son reutilizaciones explícitas, no generaciones adicionales. El recuento único está en resultados.json.']
    for folder in sorted(list(OUT.glob('perfil_*'))+[OUT/'cierre_candidato']):
        for path in sorted((folder/'respuestas').glob('*.json')):
            d=load(path);r=d['respuesta']
            discarded+=['## '+folder.name+' / '+path.stem,d['caso']['pregunta'],r.get('respuesta','Sin respuesta.'),
                        f"{d.get('segundos',0):.3f} s HTTP; estado {r.get('estado')}. "
                        +('Registro reutilizado; no llamada nueva.' if d.get('reutilizado_de') else ''),
                        'Fuentes: `'+json.dumps(fuentes(r),ensure_ascii=False)+'`']
    (DOC/'ensayos_descartados.md').write_text('\n\n'.join(discarded)+'\n',encoding='utf-8')
    print(json.dumps(stats,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
