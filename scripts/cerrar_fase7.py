"""Consolida checkpoints reales, sin consultas generativas ni cambios del corpus."""
import json
from collections import Counter
import subprocess
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.motor.permisos import PoliticaPermisos

OUT=RAIZ/'outputs/fase7';MAP=OUT/'mapeo_r3';DOC=RAIZ/'docs/fase7'
def leer(p):return json.loads(p.read_text(encoding='utf-8-sig'))
JUICIOS={
 'q35_P1':('parcial','Aportes más amplios y medidas latinoamericanas; no resuelve toda la explicación y añade material posterior que el límite de cuatro deja fuera.'),
 'q35_P2':('incorrecta','Mezcla América Latina bajo el pasaje español; precio de 35 dólares por onza convertido en 35 onzas; cierre sin soporte rechazado.'),
 'q35_P3':('parcial','Solo queda una diferencia de actividad/demanda; se rechazan otros párrafos con fechas no presentes en su extracto.'),
 'q25_P1':('incorrecta','Cuerpo parcial sin medidas latinoamericanas recibidas; en limitaciones invierte abandono del oro en adopción en 1933.'),
 'q25_P2':('incorrecta','Atribuye a un extracto que solo da antecedentes la eliminación de paridad/devaluación; hay además traducción y cronología defectuosas.'),
 'q25_P3':('abstencion_injustificada','El contexto sí permite una comparación parcial; los borradores contienen inversiones salariales, países/periodos y citas erróneos.'),
 'map_P1':('parcial','La salida original contiene negación invertida sobre el abandono del oro. Revalidación determinista separada descarta ese párrafo; conserva dos aportes, sin explicar suficientemente los factores de origen.'),
 'map_P2':('correcta','Diseño, tensiones y tránsito de suspensión de 1971 a flotación de 1973 respaldados por tres extractos correspondientes; alcance breve revisado.'),
 'map_G1':('incorrecta','No explica reparaciones. Recupera regulación bancaria, financiación bélica y comercio español de otro periodo. El LLM responde con antecedentes no pertinentes en lugar de abstenerse.'),
 'map_G2':('parcial','Conserva pudieron/contribuiría y evidencia real de reformas; el papel del comercio queda reducido a una referencia prospectiva al acceso a la OMC. No se califica como explicación completa.'),
}

def main():
    DOC.mkdir(parents=True,exist_ok=True);ledger=leer(OUT/'llamadas.json');validation=leer(OUT/'llamadas_validacion.json')
    assert len(ledger)==12 and len(validation)==8
    assert all(x['estado']=='recibida' for x in ledger+validation)
    rows=[];full=['# Fase 7 — preguntas y respuestas completas',
        'Resultados reales conservados; no se han vuelto a generar. Los estados operativos del motor no equivalen a calificaciones. Juicio asistido por comparación de pregunta, texto y evidencias; no evaluación final independiente.']
    revalidations={x['id']:x for x in leer(MAP/'revalidacion_determinista.json')}
    for path in sorted((OUT/'resultados').glob('*.json'))+sorted((MAP/'resultados').glob('*.json')):
        x=leer(path);mapped='id' in x;ident='map_'+x['id'] if mapped else x['job'];r=x['resultado'];grade,note=JUICIOS[ident]
        finaltext=revalidations[x['id']]['respuesta_revalidada'] if mapped and x['id'] in revalidations else r['respuesta']
        metrics=x['salida_original']['metricas'];sources=[]
        context=leer(MAP/'contextos'/(x['id']+'.json')) if mapped else leer(OUT/'contextos'/(x['job'].split('_')[1]+'.json'))
        for e in context['evidencias']:
            ref=e['referencia'];sources.append({'evidencia_id':e['evidencia_id'],**{k:ref.get(k) for k in ('titulo','documento_id','archivo_sha256','url','pagina_inicio','pagina_fin','linea_inicio','linea_fin')}})
        row={'id':ident,'pregunta':x['pregunta'],'calificacion_asistida':grade,'diagnostico':note,
            'respuesta_original_motor':r['respuesta'],'respuesta_candidata_revalidada':finaltext,
            'limitaciones_originales':r['limitaciones'],'salida_original_llm':x['salida_original']['texto'],
            'total_segundos_registrado':x['segundos'],'metricas_generacion':metrics,'fuentes':sources,
            'rechazos_originales':r['metricas'].get('rechazos_deterministas',[]),'sha_checkpoint':sha(path)}
        rows.append(row)
        full.extend(['## '+ident+' — '+grade,x['pregunta'],
            f"Tiempo registrado: {x['segundos']:.2f} s; primer token: {metrics['ttft_segundos']:.2f} s; tokens entrada/salida: {metrics['tokens_entrada']}/{metrics['tokens_salida']}.",
            '**Respuesta completa original del motor:**',r['respuesta']])
        if finaltext!=r['respuesta']:full.extend(['**Revalidación determinista posterior, sin nueva generación:**',finaltext])
        full.extend(['**Limitaciones originales:**',*['- '+v for v in r['limitaciones']],
            '**Salida completa original del LLM (puede contener errores rechazados):**','```text\n'+x['salida_original']['texto']+'\n```',
            '**Diagnóstico:** '+note,'**Referencias del contexto:**',*['- '+s['evidencia_id']+' — '+str(s['titulo'])+'; p. '+str(s['pagina_inicio'])+'; '+str(s['url']) for s in sources]])
    # Comparación de cuerpos ya existentes; no volver a preguntar al motor anterior.
    previous=leer(RAIZ/'docs/fase6/resultados.json')['resultados'];comparisons=[]
    for oldid,newid in [('B_S3_natural','map_P1'),('A_S1_json','map_P2')]:
        before=next(r for r in previous if r['id']==oldid);after=next(r for r in rows if r['id']==newid)
        comparisons.append({'pregunta':after['pregunta'],'antes_fase6_id':oldid,'antes':before['respuesta_publicada'],
            'despues':after['respuesta_candidata_revalidada'],'calificacion_despues':after['calificacion_asistida'],
            'limite':'Cambio de recuperación y generación; no comparación aislada de un componente. Gran Depresión compara con candidato B fase 6, no con su motor estable A (no había ensayo A para esa pregunta).'})
        full.extend(['## Antes y después — '+after['pregunta'],'**Antes (fase 6, '+oldid+'):**',before['respuesta_publicada'],
                     '**Después (candidato fase 7; revalidación identificada cuando procede):**',after['respuesta_candidata_revalidada']])
    records=[leer(p) for p in (OUT/'salidas_originales').glob('*.json')]+[leer(p) for p in (MAP/'salidas_originales').glob('*.json')]
    assert len(records)==20
    counts=Counter(r['calificacion_asistida'] for r in rows if r['id'].startswith('map_'))
    guardar(DOC/'resultados.json',{'base':'e0ae7c2','llamadas_iniciales':12,'llamadas_posteriores':8,'inferencias_totales':20,
        'generaciones_en_continuacion':0,'respuestas_experimentales':len(rows),'respuestas_candidato_final':4,
        'calificaciones_candidato':dict(counts),'calificaciones_validacion_fuera_diseno':dict(Counter(r['calificacion_asistida'] for r in rows if r['id'].startswith('map_G'))),
        'tokens_entrada_totales':sum(r['metricas']['tokens_entrada'] for r in records),'tokens_salida_totales':sum(r['metricas']['tokens_salida'] for r in records),
        'decisión':'No activar el candidato; mantener MotorLocal con qwen3.5:4b. Sin revisor semántico LLM en código productivo.',
        'limitacion_mediciones':'Contextos automáticos preparados y reutilizados fuera del cronómetro de generación; tiempos no equivalen a latencia HTTP completa. Sin aislamiento ni repeticiones. Pico de China no explicado con los registros disponibles.',
        'resultados':rows,'comparaciones':comparisons})
    (DOC/'respuestas_completas.md').write_text('\n\n'.join(full)+'\n',encoding='utf-8')
    # Sondeo puntual solo de lectura: no demuestra suficiencia ni cobertura exhaustiva.
    with Recuperador() as r:
        ids=[x[0] for x in r.db.execute('''SELECT f.fragmento_id FROM fragmentos_fts JOIN fragmentos_vigentes f ON f.fragmento_id=fragmentos_fts.rowid
           WHERE fragmentos_fts MATCH ? ORDER BY bm25(fragmentos_fts) LIMIT 20''',('"reparations" OR "reparaciones"',))]
        policy=PoliticaPermisos();findings=[]
        for f in r._filas(ids).values():
            ref=f['referencia'];d=policy.documento(ref['archivo_sha256'],f['documento_id'],ref['fuente_id'])
            if d and d.get('llm_local_extractos',d['groq_extractos']) and d['recuperacion_textual']:
                findings.append({'fragmento_id':f['fragmento_id'],'titulo':ref['titulo'],'pagina':ref['pagina_inicio'],
                    'archivo_sha256':ref['archivo_sha256'],'url':ref['url'],'texto':f['texto']})
        guardar(OUT/'sondeo_reparaciones_privado.json',findings)
        guardar(DOC/'sondeo_cobertura.json',{'metodo':'FTS local: reparations OR reparaciones; 20 candidatos, filtrados por permisos; no LLM',
            'limite':'Una mención no prueba explicación suficiente ni periodo pertinente; el sondeo no es exhaustivo.',
            'coincidencias_autorizadas':[{k:v for k,v in x.items() if k!='texto'} for x in findings]})
    pointer=leer(RAIZ/'indexes/e5/activo.json');index=RAIZ/'indexes/e5'/pointer['generacion']/'indice.faiss'
    assert sha(index)=='01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281'
    protected=['frontend','src/memoria_economica/rag/almacenamiento','src/memoria_economica/rag/motor/cuantitativo.py','src/memoria_economica/rag/motor/servicio.py','config/permisos_contexto.json','config/modelo_e5.json']
    diff=subprocess.check_output(['git','diff','--name-only','e0ae7c2','--',*protected],cwd=RAIZ,text=True)
    assert not diff.strip()
    guardar(DOC/'preservacion.json',{'indice_sha256':sha(index),'vectores':79537,'dimension':384,
        'fuentes_nuevas_en_continuacion':0,'modelos_nuevos_en_continuacion':0,'documentos_embedding_recalculados':0,
        'preguntas_finales_ejecutadas':0,'inferencias_repetidas_en_continuacion':0,'componentes_protegidos_sin_diff':protected,
        'motor_candidato_activo':leer(RAIZ/'config/historico_fundamentado.json')['activo'],
        'revisor_semantico':'Retirado del módulo productivo; script diagnóstico solo lee resultados previos.',
        'nota_checkpoint':'La retirada del revisor opcional cambia la huella del archivo posterior a la congelación; la opción no estaba habilitada en ninguna validación. Se conserva el checkpoint de selección original sin reescribir hashes.'})
    print('Consolidadas',len(rows),'respuestas y',len(records),'inferencias anteriores; nuevas: 0. Candidato:',dict(counts))

if __name__=='__main__':main()
