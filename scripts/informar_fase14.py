"""Informe de las trazas existentes; no recupera documentos ni llama al LLM."""
import json
from collections import Counter
from pathlib import Path
from statistics import mean

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'outputs/fase14';DOC=ROOT/'docs/fase14'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    ledger=load(OUT/'reservas.json');paths=sorted((OUT/'respuestas').glob('*.json'))
    if len(ledger)!=12 or len(paths)!=13:raise ValueError('Verificar los checkpoints: doce inferencias y un intento sin LLM.')
    judges=load(DOC/'juicios.json');records=[];groups={};paired=[]
    lines=['# Fase 14 — respuestas completas antes y después',
           'Comparación adaptativa: diez generaciones con síntesis ampliada y dos con síntesis conservadora. '
           'U6 pidió una aclaración sin llamar al modelo; R6 conserva exactamente la pregunta y realiza su primera generación tras corregir el alcance. '
           'Los seis controles anteriores son registros de fase13, no llamadas repetidas. '
           'No atribuir todos los resultados a la configuración activa: la síntesis ampliada se descartó.']
    evidence=['# Fase 14 — evidencias literales de revisión privada',
              'Este archivo local no se publica en GitHub ni se ingiere en el corpus. Conserva extractos ya autorizados, con su fuente y condiciones.']
    for path in paths:
        d=load(path);key=path.stem;r=d['respuesta'];grade=judges[key];rawpath=OUT/'brutas'/path.name
        raw=load(rawpath) if rawpath.exists() else {}
        mode=d.get('configuracion','ampliada');called=rawpath.exists()
        lines += [f'## {key} — {mode} — {grade["resultado"]}',d['caso']['pregunta']]
        if key.startswith('T'):
            old=load(ROOT/'outputs/fase13/respuestas'/(key+'_estable.json'))
            lines += ['### Antes: generador estable de fase 13',old['respuesta']['respuesta'],
                      f"Tiempo registrado antes: {old['latencia_completa_segundos']:.2f} s, incluida recuperación."]
            paired.append({'id':key,'antes_segundos':old['latencia_completa_segundos'],'despues_con_contexto_guardado_segundos':d['segundos'],
                           'antes_resultado':load(ROOT/'docs/fase13/juicios.json')[key+'_estable']['resultado'],'despues_resultado':grade['resultado']})
        lines += ['### Salida original del modelo',raw.get('texto_json','(Sin llamada al modelo.)'),
                  '### Respuesta final del experimento',r['respuesta'],
                  f"Tiempo medido: {d['segundos']:.2f} s. "+('Contexto recuperado en fase13 y reutilizado; excluye una nueva recuperación.' if d['recuperacion_reutilizada'] else 'Incluye recuperación, cálculos, generación y validación; excluye preparación en frío.'),
                  '### Evaluación',grade['motivo'],
                  'Error grave: '+(grade['error_grave'] or 'Ninguno identificado.'),
                  'Omisión/matiz: '+(grade['omision_o_matiz'] or 'Ninguno relevante identificado.'),
                  'Rechazos: `'+json.dumps(r['metricas'].get('rechazos_deterministas',[]),ensure_ascii=False)+'`']
        sources=[];ctxpath=OUT/'contextos'/path.name
        if ctxpath.exists():
            context=load(ctxpath)
            lines += ['### Fuentes recuperadas']
            evidence += [f'## {key}',d['caso']['pregunta']]
            for e in context['evidencias']:
                ref=e['referencia'];p=e['permiso'];s={'id':e['evidencia_id'],**{k:ref.get(k) for k in ('documento_id','titulo','url','archivo_sha256','fecha_publicacion','pagina_inicio','linea_inicio')},
                    'licencia':p['licencia'],'offset_inicio':e['offset_extracto_inicio'],'offset_fin':e['offset_extracto_fin']}
                sources.append(s)
                description=f"{s['id']}: [{s['titulo']}]({s['url']}); documento {s['documento_id']}; página {s['pagina_inicio']}, bloque {s['linea_inicio']}; offsets de extracto {s['offset_inicio']}–{s['offset_fin']}; SHA-256 {s['archivo_sha256']}; {s['licencia']}."
                lines += ['- '+description]
                evidence += ['### '+description,e['texto'],'Condiciones: '+p['condicion']]
        g=r['metricas'].get('generacion',{})
        record={'id':key,'pregunta':d['caso']['pregunta'],'configuracion':mode,'llamada_llm':called,'segundos':d['segundos'],
                'recuperacion_reutilizada':d['recuperacion_reutilizada'],**grade,'tokens_entrada':g.get('tokens_entrada',0),
                'tokens_salida':g.get('tokens_salida',0),'tokens_total':r['metricas'].get('tokens_total',0),'fuentes':sources,'calculos':r.get('calculos',[])}
        records.append(record)
        if called:groups.setdefault(mode,[]).append(record)
    aggregates={mode:{'generaciones':len(rows),'resultados':dict(Counter(r['resultado'] for r in rows)),
                      'media_segundos':mean(r['segundos'] for r in rows),'tokens':sum(r['tokens_total'] for r in rows)} for mode,rows in groups.items()}
    save(DOC/'resultados.json',{'generaciones_nuevas':len(ledger),'intentos_sin_llm':1,
        'advertencia':'No agrupar las diez generaciones ampliadas descartadas con las dos conservadoras activas. Estas últimas son parciales; no demuestran calidad histórica global. T1–T6 reutilizan recuperación y no son nuevas latencias extremo a extremo.',
        'agregados':aggregates,'pares':paired,'casos':records})
    (DOC/'respuestas_completas.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    (OUT/'evidencias_revision.md').write_text('\n\n'.join(evidence)+'\n',encoding='utf-8')
    print(json.dumps(aggregates,ensure_ascii=False))


if __name__=='__main__':main()
