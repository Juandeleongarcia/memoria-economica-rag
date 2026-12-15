"""Consolida ensayos existentes; dos comprobaciones numéricas, cero generaciones."""
import json
from pathlib import Path
import statistics
import uuid
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.motor.esquemas import Borrador
from memoria_economica.rag.motor.validacion import validar
from memoria_economica.rag.motor.local import (MotorLocal,causalidad_categorica_sin_cita,
    deictico_sin_anclaje,objetivo_como_resultado,recomendacion_como_hecho,comparacion_sin_periodos)
from memoria_economica.rag.motor.conversaciones import Conversaciones
from memoria_economica.rag.motor.pasajes import seleccionar

OUT=RAIZ/'outputs/fase5c'
JUICIOS={
 'T2':'Piloto parcial con recomendación de otra crisis; no cubre políticas adoptadas. Revalidación elimina la recomendación posterior.',
 'T3':'Piloto parcial con mezcla de hechos de 1967/1971. Revalidación descarta la afirmación que mezcla entidades y fechas.',
 'T4':'Abstención: el modelo combina capitales y política monetaria bajo una cita que no respalda ambas cosas; traduce quantitative easing como encarecimiento cuantitativo. No se aprueba.',
 'T5':'Error técnico de referencia de pasaje inexistente. No hay respuesta económica publicada. Enum corregido después, sin nueva generación.',
 'T7':'Error técnico de referencia de pasaje inexistente. Evidencia parcial sí recuperada; no se demuestra una síntesis corregida.',
 'T8':'Análisis numérico conservado; explicación parcial con propuesta presentada como medida aplicada. Revalidación elimina esta última.',
 'Q0004':'Consulta fuera del ajuste: error técnico de referencia. No evaluable como respuesta económica.',
 'Q0068':'Consulta fuera del ajuste: respuesta parcial, mezcla contexto bancario anterior y posterior a la adhesión. El validador automático no detecta todo el problema de alcance.',
}


def main():
    rows=[];full=['# Fase 5C: respuestas completas de los ocho intentos',
        'Ensayos v1/v2 del generador ampliado, finalmente retirado. No son ocho respuestas de la configuración activa final. Las revalidaciones indicadas son deterministas, sin volver a generar. Resultados de desarrollo, no evaluación final independiente.']
    ledger=json.loads((OUT/'intentos_generativos.json').read_text(encoding='utf-8'))
    assert len(ledger)==8 and len({r['id'] for r in ledger})==8
    for entry in ledger:
        qid,rev=entry['id'],entry['revision'];folder=OUT/rev/'generacion';path=folder/(qid+'.json')
        if not path.exists():raise ValueError('Falta el resultado de un intento; no inventar cierre')
        r=json.loads(path.read_text(encoding='utf-8'));m=r['metricas'];g=m.get('generacion')
        record={'id':qid,'revision':rev,'pregunta':r['pregunta'],'estado_motor':r['estado'],
            'total_segundos':m['total_segundos'],'generacion':g,'recuperacion_segundos':m.get('recuperacion_segundos'),
            'validacion_segundos':m.get('validacion_segundos'),'juicio_asistido_no_independiente':JUICIOS[qid],
            'tokens_conocidos':g is not None,'resultado_privado':path.relative_to(RAIZ).as_posix()}
        contexts=json.loads((folder/(qid+'_contexto.json')).read_text(encoding='utf-8'))['evidencias']
        record['fuentes_en_contexto']=[{'id':e['evidencia_id'],**{k:e['referencia'].get(k) for k in ('titulo','autor','institucion','pagina_inicio','pagina_fin','url')}} for e in contexts]
        # Referencias históricas: no se vuelven a generar ni se llaman comparación
        # controlada si proceden de una configuración experimental anterior.
        baseline={'T2':'outputs/fase4/v2/aceptacion/P1.json','T3':'outputs/fase4/v2/aceptacion/P2.json',
            'T4':'outputs/fase5a/v1/G1.json','T7':'outputs/fase5b/validacion/H2.json',
            'T8':'outputs/fase5b/validacion/M1.json','Q0068':'outputs/fase5b/validacion/H1.json'}.get(qid)
        before=None
        if baseline and (RAIZ/baseline).exists():
            old=json.loads((RAIZ/baseline).read_text(encoding='utf-8'));before=old['respuesta'] if isinstance(old.get('respuesta'),dict) else old
        if qid=='T5':
            old=json.loads((RAIZ/'outputs/fase5a/v1/antes.json').read_text(encoding='utf-8'))
            before=next(x['respuesta_guardada'] for x in old if x['id']=='A2');baseline='outputs/fase5a/v1/antes.json (A2)'
        record['antes']={'origen':baseline,'estado_motor':before.get('estado'),'segundos':before.get('metricas',{}).get('total_segundos'),
            'advertencia':'Referencia histórica; no inferir causalidad de la diferencia de tiempos. T2/T3/T4 tienen código generativo/validación anteriores.'} if before else None
        full.extend(['\n## '+qid+' — '+r['pregunta'],f"Revisión {rev}; estado {r['estado']}; {m['total_segundos']:.2f} s.",
                     '**Evaluación:** '+JUICIOS[qid], '\n### Respuesta original obtenida\n',r['respuesta']])
        full.append('\nFuentes recuperadas y enviadas al modelo (no equivale a afirmar que respaldan su salida):')
        for e in contexts:
            b=e['referencia'];full.append(f"- {e['evidencia_id']}: {b.get('titulo')}; páginas {b.get('pagina_inicio')}–{b.get('pagina_fin')}; {b.get('url')}")
        for ref in r['referencias']:
            if 'texto' not in ref:continue
            b=ref.get('referencia',{});p=ref.get('permiso',{})
            full.append(f"- {ref['evidencia_id']}: {b.get('autor') or b.get('institucion')}; {b.get('titulo')}; páginas {b.get('pagina_inicio')}–{b.get('pagina_fin')}; {b.get('url')}. {p.get('licencia')}. {p.get('condicion')}")
        draft_path=folder/(qid+'_borrador.json')
        if draft_path.exists():
            draft=Borrador.model_validate_json(draft_path.read_text(encoding='utf-8'))
            evidence=json.loads((folder/(qid+'_contexto.json')).read_text(encoding='utf-8'))['evidencias']
            valid,rejected=validar(draft,evidence)
            for i,a in list(valid):
                reason=None
                if causalidad_categorica_sin_cita(a):reason='causalidad_categorica_no_literal'
                elif deictico_sin_anclaje(a.texto,r['pregunta']):reason='deictico_temporal_sin_anclaje'
                elif objetivo_como_resultado(a):reason='objetivo_no_acredita_resultado'
                elif recomendacion_como_hecho(a):reason='recomendacion_no_acredita_hecho'
                if reason:rejected.append({'indice':i,'motivo':reason})
            invalid={x['indice'] for x in rejected if 'indice' in x};valid=[(i,a) for i,a in valid if i not in invalid]
            text='\n\n'.join(a.texto+' ['+a.evidencia_id+']' for _,a in valid)
            revalidated={'origen':str(path.relative_to(RAIZ)),'sin_nueva_generacion':True,'texto_documental':text,
                'rechazos':rejected,'afirmaciones_aceptadas':len(valid),
                'limite':'Literalidad, cifras, entidades y anclas no certifican toda relación semántica. No modifica la respuesta original ni mide latencia nueva.'}
            guardar(OUT/'revalidacion'/(qid+'.json'),revalidated)
            record['revalidacion_sin_llm']={'aceptadas':len(valid),'rechazos':rejected}
            full.extend(['\n### Comprobación posterior sin nueva generación\n',text or 'Ninguna afirmación documental supera estos controles.',
                         'Rechazos: '+json.dumps(rejected,ensure_ascii=False)])
        entry['resultado_guardado']=path.relative_to(RAIZ).as_posix();entry['estado_motor']=r['estado']
        if entry['estado']=='iniciada':entry['estado']='finalizada_con_error'
        rows.append(record)
    guardar(OUT/'intentos_generativos.json',ledger)
    (OUT/'respuestas_completas.md').write_text('\n\n'.join(full)+'\n',encoding='utf-8')
    known=[r['generacion'] for r in rows if r['generacion']]
    summary={'intentos_reales':len(ledger),'resultados':rows,'modelos':'E5 Small + qwen3.5:4b; índice original',
        'generador_ampliado':'Descartado; restaurados dos aportes, 40 palabras y campos descriptivos del contrato estable, con enum de referencias y descarte seguro añadido.',
        'tokens_registrados_5_de_8':{'entrada':sum(g['tokens_entrada'] for g in known),'salida':sum(g['tokens_salida'] for g in known)},
        'tokens_faltantes':'No registrados en tres errores de referencia del ensayo. No se presentan como cero ni se estiman.',
        'decodificacion_sobre_total_5_de_8':sum(g['decodificacion_segundos'] for g in known)/sum(r['total_segundos'] for r in rows if r['generacion']),
        'advertencia':'La configuración ampliada ensayada no se adopta. Enum final probado con transporte simulado; no se vuelve a inferir por el límite de ocho. No se ha resuelto la calidad histórica global.'}
    guardar(RAIZ/'docs/fase5c/resultados.json',summary)
    # Dos consultas interpretativas reales, protegiendo el presupuesto generativo.
    folder=OUT/'interpretacion';folder.mkdir(parents=True,exist_ok=True)
    cases=[('I1','¿Cómo evolucionó el PIB real de España durante la pandemia y la recuperación posterior?'),
           ('I1b','¿Cómo evolucionó el PIB real de España durante la pandemia y la recuperación posterior?'),
           ('I2','¿Cómo evolucionó el crecimiento del PIB real mundial entre 2019 y 2023 y cómo se comparó con el de Europa y Asia?')]
    m=MotorLocal(preparar=False,conversaciones=Conversaciones(folder/'conversaciones.sqlite3'))
    def prohibida(*a,**kw):raise AssertionError('No se autorizan generaciones adicionales')
    m.cliente.generar_local=prohibida
    try:
        for qid,question in cases:
            p=folder/(qid+'.json')
            if not p.exists():
                cid=m.conversaciones.nueva()['conversacion_id'];response=m.preguntar(cid,str(uuid.uuid4()),question).model_dump(mode='json');guardar(p,response)
            r=json.loads(p.read_text(encoding='utf-8'));assert r['metricas']['numero_llamadas']==0
            print(qid,r['estado'],r['metricas']['total_segundos'],r['respuesta'][:350],flush=True)
    finally:m.cerrar()
    interpretation=[]
    for qid,_ in cases:
        r=json.loads((folder/(qid+'.json')).read_text(encoding='utf-8'))
        interpretation.append({'id':qid,'estado':r['estado'],'llamadas_llm':r['metricas']['numero_llamadas'],
            'segundos':r['metricas']['total_segundos'],'periodo':{k:r['metricas']['parametros'][k] for k in ('desde','hasta','fuentes','territorios')},
            'observaciones':len(r['evidencias_cuantitativas'])})
    guardar(RAIZ/'docs/fase5c/interpretacion.json',interpretation)
    print('Ocho intentos consolidados; ninguna generación adicional.',flush=True)


if __name__=='__main__':main()
