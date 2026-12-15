"""Informe de resultados existentes; no genera texto ni consulta servicios."""
import json,statistics
from collections import Counter
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.explicativa import DIR,IDX,leer
from memoria_economica.rag.recuperacion.lexico import normalizar

OUT=RAIZ/'outputs/fase9';DOC=RAIZ/'docs/fase9'
RATINGS={
 'P1_A':('abstencion_injustificada','El contexto estable no recupera la fuente pertinente existente. Abstenerse es prudente con ese contexto, pero el fallo de recuperación impide responder.'),
 'P1_B':('incorrecta','La respuesta publicada se centra en el BIS y consecuencias posteriores, sin explicar suficientemente las finanzas y tensiones de los años veinte.'),
 'P1_C':('parcial','Conserva el circuito préstamos–reparaciones–deudas. Se pierden tensiones e hiperinflación; la salida bruta atribuye el préstamo a Francia/Bélgica en vez de Alemania, y se descarta ese párrafo.'),
 'P2_A':('parcial','Antecedentes y contracción monetaria, pero sin desarrollar las políticas de combate solicitadas.'),
 'P2_B':('incorrecta','Atribuye la rigidez al abandono temporal del patrón oro, cuando el pasaje la atribuye al intento de restablecerlo. Omite las políticas pese a tener una evidencia pertinente.'),
 'P2_C':('abstencion_injustificada','Hay causas y políticas explícitas. Se rechazan años veinte expresados como 20 frente a 1920s y la identificación de Segunda Guerra Mundial donde la ventana solo dice world war. La traducción Nuevo Plan por New Deal es además deficiente.'),
 'P3_A':('incorrecta','Añade consenso y liberalización no respaldados por la cita. La limitación incorpora CECA en 1948 sin respaldo.'),
 'P3_B':('parcial','Explica industrialización, inversión y mercados; falta financiación y cautela sobre impacto. El contexto incluye un distractor de colectivización china.'),
 'P3_C':('incorrecta','El segundo párrafo útil está respaldado; el último convierte rechazo o falta de voluntad soviética en incapacidad, que el pasaje no afirma.'),
 'V1':('parcial','Primer párrafo pertinente sobre comercio y cooperación; los restantes se desvían a oferta agregada y banca. No desarrolla los mecanismos comerciales suficientemente.'),
 'V2':('parcial','Recupera reforma agraria y desmantelamiento de zaibatsu, pero el modelo elige narrar desmilitarización. Solo desarrolla medidas fiscales y antiinflacionarias genéricas.'),
 'V3':('incorrecta','Una explicación histórica se encamina como variación numérica por un alias sectorial. Solicita aclaración innecesaria; no se llama al LLM.'),
 'V4':('incorrecta','No explica deuda y ajuste latinoamericanos de los ochenta; rellena con Chile de otros periodos y teoría fiscal estadounidense. No demuestra ausencia de evidencia en todo el corpus.'),
 'V5':('parcial','Describe Japón y su ocupación, pero no completa la comparación económica con Alemania.'),
 'V6':('correcta','Diferencia determinista entre estimaciones WDI 2015 y 2008: 22.057 − 11.254 = 10.803 puntos porcentuales. Observaciones contrastadas en SQLite; no generación.'),
 'V7':('parcial','Cifras, extremos y variaciones verificables; explicación documental centrada en recuperación de 2023 y energía, sin desarrollar suficientemente el impacto inicial de la pandemia.'),
 'V8':('correcta','Comparación de tasas WDI 2020 con fuente y unidades: España −10,94%, Francia −7,44%, Alemania −4,13%. No se generan cifras.'),
 'V3_corregida':('incorrecta','Encaminamiento histórico corregido, pero el modelo inventa una vinculación causal directa entre eliminación de colectividades e inversión extranjera y mezcla contenido entre citas. No mejora demostrada de exactitud histórica.')}

def main():
    DOC.mkdir(exist_ok=True);records=[]
    for folder in ('piloto','validacion'):
        for path in sorted((OUT/folder).glob('*.json')):
            key=path.stem;x=leer(path);r=x['respuesta'];rating,reason=RATINGS[key];m=r['metricas'];g=m.get('generacion',{})
            ctxpath=OUT/'contextos'/f'{key}.json' if folder=='piloto' else OUT/'contextos_validacion'/f'{key}.json'
            ctx=leer(ctxpath) if ctxpath.exists() else {'evidencias':[],'segundos':None}
            record={'id':key,'grupo':folder,'caso':x['caso'],'calificacion_asistida':rating,'diagnostico':reason,
                'respuesta_completa':r['respuesta'],'limitaciones':r['limitaciones'],'estado_motor':r['estado'],
                'salida_bruta':x.get('bruta',{}).get('texto') if x.get('bruta') else None,
                'recuperacion_segundos':ctx.get('segundos'),'generacion_segundos':g.get('segundos'),
                'total_registrado_segundos':x['segundos'],'tokens_entrada':g.get('tokens_entrada',0),'tokens_salida':g.get('tokens_salida',0),
                'llamadas':m.get('numero_llamadas',0),'rechazos':m.get('rechazos_deterministas',[]),
                'fuentes':[e['referencia'] for e in ctx['evidencias']],
                'condiciones':list(dict.fromkeys(e['permiso']['condicion'] for e in ctx['evidencias'])),
                'calculos':r['calculos'],'evidencias_cuantitativas':r['evidencias_cuantitativas'],'tablas':r['tablas'],'sha_checkpoint':sha(path)}
            records.append(record)
    corrected=leer(OUT/'correccion_v3.json');r=corrected['respuesta'];g=r['metricas'].get('generacion',{});ctx=leer(OUT/'contexto_v3_corregida.json');rating,reason=RATINGS['V3_corregida']
    records.append({'id':'V3_corregida','grupo':'correccion','caso':corrected['caso'],'calificacion_asistida':rating,'diagnostico':reason,
        'respuesta_completa':r['respuesta'],'salida_bruta':corrected['bruta']['texto'],'limitaciones':r['limitaciones'],
        'estado_motor':r['estado'],'recuperacion_segundos':r['metricas'].get('recuperacion_segundos'),'generacion_segundos':g.get('segundos'),
        'total_registrado_segundos':corrected['segundos'],'tokens_entrada':g.get('tokens_entrada',0),'tokens_salida':g.get('tokens_salida',0),
        'llamadas':r['metricas'].get('numero_llamadas',0),'rechazos':r['metricas'].get('rechazos_deterministas',[]),
        'fuentes':[e['referencia'] for e in ctx['evidencias']],'condiciones':list(dict.fromkeys(e['permiso']['condicion'] for e in ctx['evidencias']))})
    groups={}
    for group in ('piloto','validacion','correccion'):
        rr=[r for r in records if r['grupo']==group];counts=Counter(r['calificacion_asistida'] for r in rr)
        groups[group]={'n':len(rr),'calificaciones':dict(counts),'porcentajes':{k:100*v/len(rr) for k,v in counts.items()},
             'mediana_total_registrada':statistics.median(r['total_registrado_segundos'] for r in rr)}
    guardar(DOC/'resultados.json',{'fecha':'2026-12-15','metodo':'Revisión asistida completa frente a evidencias, sin segundo adjudicador. No mezclar los tres grupos ni presentar 18 casos como preguntas independientes.',
        'grupos':groups,'llamadas_totales':sum(r['llamadas'] for r in records),
        'tokens_entrada':sum(r['tokens_entrada'] for r in records),'tokens_salida':sum(r['tokens_salida'] for r in records),'resultados':records})
    text=['# Preguntas y respuestas completas — fase 9','',
        'Las salidas siguientes son resultados experimentales y pueden contener errores. Se muestra también el texto bruto rechazado para auditarlo. Revisión asistida; no adjudicación independiente.',
        '', 'A: contexto estable. B: contexto explicativo automático. C: evidencia manual diagnóstica, aislada de producción. Las nueve inferencias usan el mismo modelo, prompt y validación. '
        'La recuperación del piloto se midió antes y su contexto se reutilizó: el total registrado del piloto NO es latencia completa de extremo a extremo. C no tiene tiempo de recuperación automático.',
        '', 'Cada síntesis/traducción es propia, sin aval institucional. Condiciones de cada adaptación al pie del caso. Las adaptaciones de manuales Saylor se comparten bajo CC BY-NC-SA 3.0; otras fuentes conservan sus condiciones. La licencia del código es independiente.','']
    for row in records:
        text.extend([f"## {row['id']} — {row['calificacion_asistida']}",'',row['caso']['pregunta'],'',
          f"Recuperación: {row.get('recuperacion_segundos')} s; generación: {row.get('generacion_segundos')} s; total registrado: {row['total_registrado_segundos']:.2f} s.",
          '', '**Revisión:** '+row['diagnostico'],'','### Respuesta publicada completa','',row['respuesta_completa'],'','### Limitaciones publicadas','',
          *['- '+v for v in row['limitaciones']],'','### Texto bruto del modelo','',row['salida_bruta'] or 'Sin llamada generativa.','','### Fuentes recibidas',''])
        for ref in row['fuentes']:
            text.append(f"- [{ref['titulo']}]({ref['url']}); documento {ref['documento_id']}; página {ref.get('pagina_inicio')}; bloque/lineador persistido {ref.get('linea_inicio')}; tipo {ref.get('referencia_tipo')}. En HTML/XML esos ordinales son bloques, no líneas del archivo original.")
        text.extend(['',f"Rechazos: `{json.dumps(row['rechazos'],ensure_ascii=False)}`",'',*['- Condición: '+v for v in row['condiciones']],''])
        if row.get('calculos'):text.extend(['### Cálculos y trazabilidad','', '```json',json.dumps(row['calculos'],ensure_ascii=False,indent=2),'```',''])
    (DOC/'respuestas_completas.md').write_text('\n'.join(text).rstrip()+'\n',encoding='utf-8')
    # Métricas sobre pasajes diagnósticos, no qrels exhaustivos ni ajuste del recuperador.
    metrics=[]
    for case in ('P1','P2','P3'):
        gold=leer(OUT/'contextos'/f'{case}_C.json')['evidencias'];b=leer(OUT/'contextos'/f'{case}_B.json');ranking=b['diagnostico']['ranking'];ids={e['fragmento_id'] for e in gold}
        row={'caso':case,'mrr20':next((1/(i+1) for i,fid in enumerate(ranking[:20]) if fid in ids),0)}
        for k in (5,10,20):row['recall_pasajes_'+str(k)]=len(ids&set(ranking[:k]))/len(ids)
        for mode in ('A','B','C','B2'):
            p=OUT/'contextos'/f'{case}_{mode}.json'
            if not p.exists():continue
            ev=leer(p)['evidencias'];joined=normalizar(' '.join(e['texto'] for e in ev))
            row['cobertura_literal_inicio_'+mode]=sum(normalizar(e['texto'])[:100] in joined for e in gold)/len(gold)
        metrics.append(row)
    guardar(DOC/'recuperacion_diagnostica.json',{'limite':'Tres preguntas de desarrollo y positivos manuales incompletos. Recall por ID solo B, con unidades distintas del estable; A/B/C comparan adicionalmente presencia literal de prefijos, que no certifica significado ni completitud. B2 se descartó sin más inferencias.',
        'casos':metrics,'macro':{k:statistics.mean(r[k] for r in metrics) for k in metrics[0] if k!='caso'}})
    docs=leer(DIR/'documentos.json');lines=['# Fuentes y cobertura — fase 9','','39 representaciones: 18 capítulos de dos manuales, una lección INTEF y 20 artículos Milestones. 14 URL ya existían; 25 son nuevas. No son 39 manuales completos.','',
        '| Documento | Institución / autor | Edición | Idioma | Permiso |','|---|---|---|---|---|']
    for d in docs:lines.append(f"| [{d['titulo']}]({d['url']}) | {d['institucion']} / {d['autor'] or 'no atribuido individualmente'} | {d['fecha_publicacion'] or 'no confirmada'} | {d['idioma']} | [{d['licencia']}]({d['licencia_url']}) |")
    (DOC/'fuentes.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    sample=next(json.loads(s) for s in (DIR/'unidades.jsonl').read_text(encoding='utf-8').splitlines() if json.loads(s)['fragmento_id']==393175170097256610)
    (DOC/'ejemplo_cc0.jsonl').write_text(json.dumps(sample,ensure_ascii=False)+'\n',encoding='utf-8')
    guardar(DOC/'configuracion_piloto.json',leer(OUT/'configuracion_piloto.json'))
    guardar(DOC/'configuracion_validacion.json',leer(OUT/'configuracion_validacion.json'))
    print(json.dumps(groups,ensure_ascii=False));print('Llamadas',sum(r['llamadas'] for r in records))

if __name__=='__main__':main()
