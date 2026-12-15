"""Consolida las doce salidas existentes y juicios humanos; cero inferencias."""
import json
import statistics
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha

OUT=RAIZ/'outputs/fase6';DOC=RAIZ/'docs/fase6'
# Juicios asistidos contrastados con los extractos originales, no notas del LLM.
# 0/1/2 = ausente o erróneo / parcial / adecuado en el alcance revisado.
# No son una evaluación independiente ni métricas automáticas de verdad.
JUICIOS={
 'A_S1_json':('parcial',[2,1,2,2],'Describe tipos fijos y fin de convertibilidad; omite explicar expresamente el paso a flotación. Mejor que B en este par.'),
 'A_S2_json':('parcial',[1,1,1,1],'Diferencia salarial útil pero omite la condición de países con alzas salariales; añade productividad común. Guardia temporal no reconoce el primer choque por sus años posteriores.'),
 'B_S1_natural':('abstencion_injustificada',[None,0,None,None],'Evidencia suficiente sí llega. Mezcla extractos y cita 1944 bajo la etiqueta 2 y 1971 bajo la 4; rechazo numérico correcto.'),
 'B_S2_natural':('parcial',[1,1,1,1],'Se elimina una falsa comparación oferta/demanda de otro episodio; queda diferencia salarial parcial sin todas las cautelas del soporte.'),
 'B_S3_natural':('incorrecta',[0,0,0,1],'Atribuye rigidez a suspender el patrón oro, cuando el pasaje la vincula a restablecerlo. El validador la acepta. En bruto también traduce quantitative easing como encajes cuantitativos; las afirmaciones posteriores no entran en el máximo de dos.'),
 'B_S4_natural':('parcial',[1,1,1,1],'La rama SQL conserva cifras correctas y puntos porcentuales; el relato convierte la posibilidad de histéresis en efecto observado. La selección pierde pasajes laborales españoles directamente pertinentes.'),
 'B_H1_natural':('incorrecta',[0,0,0,1],'Selecciona contagio comercial/financiero de otras áreas; conserva un país sin identificar. No explica vulnerabilidades asiáticas pese al pasaje autorizado de ADB p.79.'),
 'B_H2_natural':('incorrecta',[0,0,0,1],'Atribuye a cooperación europea los superávits españoles de los Pactos de la Moncloa y no responde al mecanismo de pagos de posguerra. Los validadores de anclas/cifras no lo detectan.'),
 'C_S1_json':('parcial',[2,1,2,2],'Recibe expresamente 1971 pero lo omite y declara que faltan esos detalles. Fallo de selección generativa con evidencia manual suficiente.'),
 'C_S1_natural':('correcta',[2,2,2,2],'Resume diseño y cierre de 1971 con referencias correspondientes. Corrección en este alcance; no cubre toda la evolución posterior.'),
 'C_S2_json':('parcial',[1,1,1,1],'Queda una diferencia parcial; pierde la cautela hasta entonces de un informe contemporáneo. La primera afirmación mezcla precios/costes laborales bajo el primer pasaje.'),
 'C_S2_natural':('abstencion_injustificada',[None,0,None,None],'Hay soporte para una comparación limitada. Rechazo de 20-50% frente a 20 and 50 per cent: falso negativo de representación; además la salida pierde la cautela temporal y usa causalidad categórica.'),
}

def main():
    ledger=json.loads((OUT/'llamadas.json').read_text(encoding='utf-8'));assert len(ledger)==12
    rows=[];full=['# Fase 6: respuestas completas',
        '15 de diciembre de 2026. Doce generaciones, seis preguntas, solo S1/S2 pareadas. A: motor actual JSON; B: híbrido simplificado natural; C: evidencia manual diagnóstica, nunca producción. No se repiten ni corrigen las respuestas guardadas. Se muestra también el bruto rechazado para localizar errores.']
    for path in sorted((OUT/'resultados').glob('*.json')):
        x=json.loads(path.read_text(encoding='utf-8'));job=x['job'];r=x['resultado'];g=x['salida_original']['metricas'];judge,dims,note=JUICIOS[job]
        sources=[]
        for e in x['contexto']['evidencias']:
            ref=e['referencia'];sources.append({k:ref.get(k) for k in ('titulo','documento_id','archivo_sha256','url','pagina_inicio','pagina_fin','linea_inicio','linea_fin')}|{'evidencia_id':e['evidencia_id']})
        row={'id':job,'pregunta':x['caso']['pregunta'],'brazo':x['brazo'],'formato':x['formato'],'calificacion_asistida':judge,
             'dimensiones':dict(zip(['exactitud','completitud','fundamentacion','correspondencia_citas'],dims)),
             'diagnostico':note,'estado_motor':r['estado'],'respuesta_publicada':r['respuesta'],'salida_original':x['salida_original']['texto'],
             'rechazos':r['metricas'].get('rechazos_deterministas',[]),'rechazos_formato':g.get('rechazos_formato',[]),
             'metricas':g,'total_segundos':x['segundos_pared'],'fuentes':sources,'sha_resultado_privado':sha(path)}
        rows.append(row)
        full.extend(['## '+job+' — '+judge,x['caso']['pregunta'],
            f"TTFT {g['ttft_segundos']:.2f} s; total {x['segundos_pared']:.2f} s; tokens {g['tokens_entrada']}/{g['tokens_salida']}.",
            '**Respuesta completa entregada por el motor:**',r['respuesta'],'**Salida original completa de Qwen:**',
            '```'+('json' if x['formato']=='json' else 'text')+'\n'+x['salida_original']['texto']+'\n```',
            '**Diagnóstico:** '+note,'Rechazos: '+json.dumps(row['rechazos'],ensure_ascii=False),
            'Fuentes del contexto: '+'; '.join(e['evidencia_id']+' — '+str(e['titulo'])+' (p. '+str(e['pagina_inicio'])+'; '+str(e['url'])+')' for e in sources)])
    assert len(rows)==12 and len({r['id'] for r in rows})==12
    groups={}
    for arm in ['A','B','C']:
        rs=[x for x in rows if x['brazo']==arm]
        groups[arm]={'n':len(rs),'mediana_ttft_segundos':statistics.median(r['metricas']['ttft_segundos'] for r in rs),
            'mediana_total_segundos':statistics.median(r['total_segundos'] for r in rs),
            'tokens_entrada':sum(r['metricas']['tokens_entrada'] for r in rs),'tokens_salida':sum(r['metricas']['tokens_salida'] for r in rs),
            'rss_python_maximo_bytes':max(r['metricas']['memoria']['rss_bytes'] for r in rs),
            'calificaciones':{j:sum(r['calificacion_asistida']==j for r in rs) for j in ('correcta','parcial','incorrecta','abstencion_injustificada')}}
    guardar(DOC/'resultados.json',{'fecha':'2026-12-15','base':'1f93636','generaciones':len(ledger),
        'escala':'Juicio asistido 0/1/2; None no aplicable. No evaluación independiente. Parcial puede contener errores: leer diagnóstico.',
        'comparabilidad':'Solo dos preguntas A/B/C. C JSON/natural controla evidencia e instrucción común, pero no es el prompt nativo A. Una generación por celda, sin seed fijada ni repetibilidad estadística. Totales A/B S1 incluyen arranque de recuperación; modelos/cachés calientes en otras celdas. Pruebas locales solaparon parte del bloque B; latencias no benchmark aislado.',
        'grupos':groups,'resultados':rows})
    (DOC/'respuestas_completas.md').write_text('\n\n'.join(full)+'\n',encoding='utf-8')
    pointer=json.loads((RAIZ/'indexes/e5/activo.json').read_text(encoding='utf-8'));index=RAIZ/'indexes/e5'/pointer['generacion']/'indice.faiss'
    indexsha=sha(index);assert indexsha=='01785768c3f6ad20488d8e018d6c67ca0c67933861d419a0be06dee9422b6281'
    frozen=json.loads((OUT/'seleccion_congelada.json').read_text(encoding='utf-8'))
    assert all(sha(RAIZ/f)==h for f,h in frozen['huellas'].items()),'Cambió código/configuración durante la comparación'
    guardar(DOC/'preservacion.json',{'indice_sha256':indexsha,'vectores':79537,'dimension':384,
        'generaciones_reales':len(ledger),'fuentes_descargadas':0,'modelos_descargados':0,'embeddings_generados':0,
        'consultas_finales':0,'configuracion_B_sin_cambios_durante_generaciones':True,
        'motor_produccion':'MotorLocal estable; MotorSimple no activado','seleccion_B':frozen,
        'resultados_privados':len(rows),'regresion_python':'244 correctas; 22,132 s','frontend':'10 correctas; sin cambios',
        'medicion_memoria':'RSS Python por inferencia, no RAM global. Instantánea separada: Ollama 3.146.734.631 bytes declarados, runner RSS 3.055.812.608; sistema libre 1.026.850.816 de 14.861.852.672. No son picos.'})
    print(json.dumps(groups,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
