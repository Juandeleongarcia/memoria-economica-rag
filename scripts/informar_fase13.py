"""Cierre offline: lee resultados completos existentes; no recupera ni genera."""
from collections import Counter
from statistics import mean
from pathlib import Path
import json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'outputs/fase13';DOC=ROOT/'docs/fase13'


def load(p):return json.loads(p.read_text(encoding='utf-8'))
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    paths=sorted((OUT/'respuestas').glob('*.json'));ledger=load(OUT/'reservas.json')
    if len(paths)!=12 or len(ledger)!=12:raise ValueError('Verificar los checkpoints; no generar para completar este informe.')
    judges=load(DOC/'juicios.json');records=[];groups={};lines=['# Fase 13 — respuestas completas',
        'Doce generaciones locales ya realizadas, seis parejas con la misma recuperación automática. '
        'El control es el generador estable sobre la recuperación nueva, no el pipeline de producción antiguo completo. '
        'Latencia de consulta incluye recuperación, cálculos, generación y validación; excluye arranque en frío y cola/HTTP de la interfaz. '
        'Juicios manuales exploratorios por dimensiones; las citas y el estado del programa no certifican exactitud.']
    for path in paths:
        d=load(path);key=path.stem;r=d['respuesta'];ctx=load(OUT/'evaluacion_contextos'/path.name);raw=load(OUT/'brutas'/path.name)
        grade=judges[key];m=r['metricas'];g=m.get('generacion',{})
        lines += [f'## {key} — {grade["resultado"]}',d['caso']['pregunta'],
                  f"Latencia completa de consulta: {d['latencia_completa_segundos']:.2f} s. Recuperación: {ctx['diagnostico']['segundos']:.3f} s.",
                  '### Salida original anterior al parser y validación',
                  raw.get('texto_json',raw.get('texto','(No disponible.)')),
                  '### Respuesta final',r['respuesta'],'### Revisión',grade['motivo'],
                  'Dimensiones: `'+json.dumps(grade['dimensiones'],ensure_ascii=False)+'`',
                  'Rechazos: `'+json.dumps(m.get('rechazos_deterministas',[]),ensure_ascii=False)+'`',
                  '### Fuentes recuperadas']
        refs=[]
        for e in ctx['evidencias']:
            ref=e['referencia'];p=e['permiso']
            record={'id':e['evidencia_id'],**{k:ref.get(k) for k in ('documento_id','fuente_id','titulo','url','archivo_sha256','fecha_publicacion','pagina_inicio','pagina_fin','linea_inicio','linea_fin')},
                    'licencia':p['licencia'],'offset_extracto_inicio':e['offset_extracto_inicio'],'offset_extracto_fin':e['offset_extracto_fin']}
            refs.append(record)
            lines += [f"- {record['id']}: [{record['titulo']}]({record['url']}); documento {record['documento_id']}; página {record['pagina_inicio']}, bloque {record['linea_inicio']}; offsets de extracto {record['offset_extracto_inicio']}–{record['offset_extracto_fin']}; SHA-256 {record['archivo_sha256']}; {record['licencia']}."]
        record={'id':key,'pregunta':d['caso']['pregunta'],**grade,'latencia_completa_segundos':d['latencia_completa_segundos'],
                'recuperacion_segundos':ctx['diagnostico']['segundos'],'tokens_entrada':g.get('tokens_entrada',0),
                'tokens_salida':g.get('tokens_salida',0),'tokens_total':m.get('tokens_total',0),'calculos':r.get('calculos',[]),'fuentes':refs}
        records.append(record);groups.setdefault(d['modo'],[]).append(record)
    aggregates={mode:{'n':len(rows),'resultados':dict(Counter(r['resultado'] for r in rows)),
                      'latencia_media_segundos':mean(r['latencia_completa_segundos'] for r in rows),
                      'recuperacion_media_segundos':mean(r['recuperacion_segundos'] for r in rows),
                      'tokens_total':sum(r['tokens_total'] for r in rows)} for mode,rows in groups.items()}
    save(DOC/'resultados.json',{'limite':'Seis formulaciones nuevas de temas de desarrollo; no estimación poblacional ni evaluación de las 60 reservadas.',
                              'generaciones_totales':len(ledger),'agregados':aggregates,'casos':records})
    (DOC/'respuestas_completas.md').write_text('\n\n'.join(lines)+'\n',encoding='utf-8')
    source=load(DOC/'recuperacion.json')['casos'];table=[]
    for method in ('A','B','C','D','E'):
        positions=[p for c in source for p in c['medidas'][method]['posiciones_soporte']]
        if method=='E':
            after=[p for c in source for p in c['medidas'][method]['posiciones_tras_compactar']]
            context=sum(p is not None for p in positions);compact=sum(p is not None for p in after)
        else:
            context=sum(p is not None for c in source for p in c['presupuestos'][method+'_4_900']['soportes']);compact=None
        table.append({'metodo':method,'soportes_en_ranking':sum(p is not None for p in positions),
                      'soportes_top10':sum(p is not None and p<=10 for p in positions),'contexto':context,'tras_compactacion':compact})
    variants=load(DOC/'contextos.json')['soportes_recuperados_sobre12']
    table += [{'metodo':'I: híbrida federada sin reranker, sin ajuste','contexto':variants['I_k60_fit0_4_900']},
              {'metodo':'I: híbrida federada sin reranker, con ajuste','contexto':variants['I_k60_fit1_4_900']}]
    save(DOC/'tabla_recuperacion.json',{'denominador':12,'advertencia':'Soportes literales conocidos, no número de respuestas correctas. Rankings de tamaños distintos: A/B hasta100, C hasta200, D64; E contexto acotado.', 'filas':table})
    print(json.dumps({'agregados':aggregates,'recuperacion':table},ensure_ascii=False))


if __name__=='__main__':main()
