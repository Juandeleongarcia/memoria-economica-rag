"""Publica métricas y respuestas ya guardadas: sin inferencias, red ni nueva evaluación."""
import json
import statistics
from collections import Counter
from pathlib import Path
from memoria_economica.evaluacion.referencias import RAIZ, guardar, sha

OUT=RAIZ/'outputs/fase8'
DOC=RAIZ/'docs/fase8'

# Revisión asistida de las ocho salidas completas frente a sus evidencias reales.
# No se importa desde recuperación ni generación; no constituye un gold de producción.
REVISION={
 'Q0038':('parcial','Responde con medidas y límites, pero omite explicar suficientemente las tensiones. El descarte causal elimina la mención a Lehman; la frase en euros se atribuye a P2 aunque el apoyo estaba en P1.','recuperación/validación/generación'),
 'Q0058':('parcial','Identifica inflación y desequilibrio exterior. La segunda frase mezcla la ineficiencia de P1 con una cita a P2. Se descartan divisas y paridad por la comprobación de monedas; cobertura incompleta y citas por corregir.','vinculación/validación'),
 'Q0067':('parcial','Apertura comercial y cifras correctas en P2; la primera frase mezcla modernización de P2 con periodización de P1. La última expresa una pregunta del documento, no demuestra convergencia.','selección/generación/vinculación'),
 'G4':('incorrecta','Atribuye al G10 el aumento del 41% que P2 atribuye a países desarrollados FUERA del G10, y pierde el periodo 1978 y la cautela «hasta ahora» del informe de 1979. Comparación de causas incompleta.','contexto temporal/generación/validación'),
 'G5':('incorrecta','Recupera Dawes y deudas interaliadas, pero transforma la nota británica en una obligación de los aliados equivalente a su deuda con EE. UU.: el original habla de lo que Londres reclamaría equivalente a SU deuda. Limitación excesiva pese a evidencia útil.','selección/generación/vinculación'),
 'G6':('incorrecta','Invierte la condición de ajuste: los desequilibrios fundamentales permitían ajustes de paridad, no eran un estado que debía mantenerse para estabilizar el sistema. Omite ruptura y flotación.','compactación/generación/validación'),
 'G7':('parcial','Recupera antecedentes, patrón oro y coordinación; no explica políticas para combatirla. Endurece la atribución «parece» de P2 y no presenta el carácter debatido de los orígenes. Rechazo de otra frase con error temporal.','selección/compactación/generación'),
 'G8':('incorrecta','El contenido sobre agricultura está en P2, pero se publica con P1. Además endurece «may have facilitated» a «facilitó». El segundo párrafo, sustancialmente respaldado por P2, se elimina con recomendacion_no_acredita_hecho. Comercio insuficiente.','vinculación/modalidad/validación'),
}

def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))

def main():
    DOC.mkdir(exist_ok=True)
    summary=leer(OUT/'resumen_recuperacion.json')
    guardar(DOC/'metricas_recuperacion.json',summary)
    guardar(DOC/'seleccion_experimental.json',leer(OUT/'seleccion.json'))
    cases=leer(OUT/'muestra.json')
    guardar(DOC/'muestra_recuperacion.json',cases)
    records=[];full=['# Ocho respuestas completas — fase 8','',
        '15 de diciembre de 2026. Revisión asistida, sin segundo evaluador independiente. '
        'Se conservan texto bruto, respuesta publicada, rechazos y referencias. El estado interno «parcial» '
        'no es una calificación de corrección. No se repiten llamadas. Cinco preguntas no se utilizaron '
        'en el ajuste de recuperación; no constituyen una prueba ciega ni las 60 reservadas.','',
        'Las salidas pueden contener errores: se muestran para auditar el sistema. Las síntesis y traducciones '
        'son propias, sin aval institucional. Condiciones de cada fuente al pie de cada caso; '
        'las adaptaciones de ICE se comparten bajo CC BY-NC-SA 4.0, independientemente de la licencia del código.','']
    for case in leer(OUT/'generativas_plan.json'):
        identifier=case['id'];p=OUT/'generacion'/(identifier+'.json');x=leer(p);r=x['respuesta'];raw=x['salida_original'];m=r['metricas'];g=raw['metricas']
        rating,comment,stage=REVISION[identifier]
        contexts=leer(OUT/'contextos_generacion'/(identifier+'.json'))['evidencias']
        refs={e['evidencia_id']:e['referencia'] for e in contexts}
        row={'id':identifier,**case,'calificacion_asistida':rating,'diagnostico':comment,'etapas_deficientes':stage,
             'estado_motor':r['estado'],'respuesta_publicada':r['respuesta'],'salida_bruta':raw['texto'],
             'limitaciones_publicadas':r['limitaciones'],'rechazos':m.get('rechazos_deterministas',[]),
             'recuperacion_segundos':m['recuperacion_segundos'],'generacion_segundos':g['segundos'],
             'total_segundos':x['segundos'],'tokens_entrada':g['tokens_entrada'],'tokens_salida':g['tokens_salida'],
             'sha_checkpoint':sha(p),'fuentes':[{'etiqueta':k,'id':v['id'],'titulo':v['titulo'],'referencia':refs.get(v['id'],{})} for k,v in raw['fuentes'].items()],
             'condiciones':list(dict.fromkeys(e['permiso']['condicion'] for e in contexts))}
        records.append(row)
        full.extend([f'## {identifier} — {rating}', '',case['pregunta'],'',
            f"Recuperación {row['recuperacion_segundos']:.2f} s; generación {row['generacion_segundos']:.2f} s; total {row['total_segundos']:.2f} s.",
            '',f'**Revisión:** {comment}','','### Respuesta publicada completa','',r['respuesta'],'',
            '### Limitaciones publicadas','',*['- '+v for v in r['limitaciones']],'',
            '### Salida bruta completa del LLM','',raw['texto'],'','### Referencias recibidas','',
            *[f"- {k} → {v['id']}: [{v['titulo']}]({refs.get(v['id'],{}).get('url','')}); páginas {refs.get(v['id'],{}).get('pagina_inicio')}–{refs.get(v['id'],{}).get('pagina_fin')}; líneas {refs.get(v['id'],{}).get('linea_inicio')}–{refs.get(v['id'],{}).get('linea_fin')}." for k,v in raw['fuentes'].items()],
            '',f"Rechazos: `{json.dumps(row['rechazos'],ensure_ascii=False)}`",'',
            *['- Condición: '+v for v in row['condiciones']],''])
    previous=leer(RAIZ/'docs/fase7/resultados.json')
    full.extend(['## Comparaciones históricas conservadas','',
        'Preguntas coincidentes, reutilizando resultados previos. Cambian contexto y formato; '
        'no es un ensayo A/B aislado ni demuestra una mejora general de latencia. La versión productiva '
        'estable y el candidato de fase 7 son distintos.',''])
    for row in records:
        matches=[v for v in previous['resultados'] if v['pregunta']==row['pregunta'] and v['id'].startswith(('q35','map_'))]
        if not matches:continue
        old=matches[-1]
        full.extend([f"### {row['id']} — antes ({old['id']})",'',
            f"Calificación registrada: {old['calificacion_asistida']}; total {old['total_segundos_registrado']:.2f} s.",
            '',old.get('respuesta_candidata_revalidada') or old['respuesta_original_motor'],'',
            f"Después: sección {row['id']} anterior; {row['calificacion_asistida']}.",''])
    (DOC/'respuestas_completas.md').write_text('\n'.join(full).rstrip()+'\n',encoding='utf-8')
    counts=Counter(r['calificacion_asistida'] for r in records)
    guardar(DOC/'resultados_generacion.json',{'fecha':'2026-12-15','modelo':'qwen3.5:4b','thinking':False,
        'llamadas':len(leer(OUT/'llamadas.json')),'n':len(records),'calificaciones':dict(counts),
        'metodo':'Revisión asistida completa contra contexto; no adjudicación independiente. Error factual/cita material = incorrecta; omisión o defecto parcial = parcial.',
        'tokens_entrada':sum(r['tokens_entrada'] for r in records),'tokens_salida':sum(r['tokens_salida'] for r in records),
        'medianas_segundos':{k:statistics.median(r[k] for r in records) for k in ('recuperacion_segundos','generacion_segundos','total_segundos')},
        'resultados':records,'decision':'No promover; candidato experimental, producción estable conservada.'})
    # Trazabilidad por etapa: positivos conocidos; no extrapolar precisión semántica.
    stages=['# Trazas de recuperación — positivos conocidos','',
        'Por consulta, número de fragmentos positivos encontrados. Las ramas se solapan: no se suman. '
        'La fusión contiene todos los candidatos; el recorte es anterior al reranker. Después del reranker '
        'se registra la lista completa, y top20 permite localizar pérdidas por rango. Contexto cuenta IDs, '
        'no certifica que el extracto contenga el hecho. Anclas es una comprobación literal adicional.','',
        '| Consulta | Positivos | Semántica ES/original | Semántica expandida (unión) | Títulos (unión) | FTS | Fusión | Recorte | Top20 | Contexto | Anclas |',
        '|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for c in cases:
        r=next(v for v in summary['resultados'] if v['id']==c['id'] and v['estrategia']=='contexto_conceptual');t=r['traza_positivos']
        def union(prefix):return len(set().union(*(set(v) for k,v in t.items() if k.startswith(prefix))))
        translated=set().union(*(set(v) for k,v in t.items() if k.startswith('semantica_') and k!='semantica_0'))
        stages.append(f"| {c['id']} | {len(c['fragmentos_positivos'])} | {len(t.get('semantica_0',[]))} | {len(translated)} | {union('titulos_')} | {len(t.get('lexica_bilingue_or',[]))} | {len(t['fusion'])} | {len(t['antes_reranking'])} | {len(t['top20'])} | {len(t['contexto'])} | {r['anclas_en_contexto']}/{r['anclas_totales']} |")
    (DOC/'trazas_recuperacion.md').write_text('\n'.join(stages)+'\n',encoding='utf-8')
    # Un ejemplo real CC0. El resto de JSONL queda local por permisos de los documentos.
    examples=[json.loads(line) for line in (OUT/'jsonl/G5.jsonl').read_text(encoding='utf-8').splitlines()]
    guardar(DOC/'ejemplo_jsonl_cc0.json',examples[0]|{'condiciones_ejemplo':{
        'licencia':'CC0 1.0, colección Milestones, artículo textual sin imágenes',
        'fuente':'https://history.state.gov/milestones/1921-1936/dawes',
        'licencia_oficial':'https://github.com/HistoryAtState/milestones/blob/master/LICENSE.md',
        'nota':'Representación de búsqueda y extracto seleccionados por el sistema; no resumen generado ni aval institucional.'}})
    print(json.dumps({'respuestas':len(records),'calificaciones':dict(counts),'llamadas':len(leer(OUT/'llamadas.json'))},ensure_ascii=False))

if __name__=='__main__':main()
