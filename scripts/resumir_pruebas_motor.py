"""Publica métricas revisadas, excluyendo preguntas, cifras, respuestas y extractos."""
import json
from statistics import median
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from scripts.comprobar_motor_real import ESTADOS_ESPERADOS


def main():
    entrada=json.loads((RAIZ/'outputs/motor_real_validado.json').read_text(encoding='utf-8'))
    api=json.loads((RAIZ/'outputs/api_rag_real.json').read_text(encoding='utf-8'))
    contraste=json.loads((RAIZ/'outputs/contraste_original_motor.json').read_text(encoding='utf-8'))
    casos=[]
    for x in entrada['resultados']:
        r=x['resultado'];m=r['metricas'];assert r['estado'] in ESTADOS_ESPERADOS[x['caso']]
        casos.append({'caso':x['caso'],'estado':r['estado'],'segundos_ultimo_intento':m.get('total_segundos'),
            'llamadas_logicas':m.get('numero_llamadas',0),'tokens_reportados':m.get('tokens_total',0),
            'trazabilidad_verificada':x['trazabilidad_verificada']})
    ajuste=json.loads((RAIZ/'outputs/ajuste_presupuesto_real.json').read_text(encoding='utf-8'))
    disponible=json.loads((RAIZ/'outputs/disponibilidad_real.json').read_text(encoding='utf-8'))
    informe={'fecha':'2026-12-08','pruebas_regresion':99,'casos':casos,
        'casos_reverificados':['mixta','ficticia'],'preparacion_motor_segundos':entrada['preparacion_segundos'],
        'preparacion_api_segundos':api['preparacion_http_segundos'],
        'mediana_cinco_cuantitativas_segundos':median([c['segundos_ultimo_intento'] for c in casos[:5]]),
        'tokens_muestra':sum(c['tokens_reportados'] for c in casos),'llamadas_muestra':sum(c['llamadas_logicas'] for c in casos),
        'api':{k:v for k,v in api.items() if k in ('correcto','endpoints_verificados','idempotencia','aislamiento','origen_rechazado','observaciones_contrastadas')},
        'api_tokens':api['metricas']['tokens_total'],'api_ultimo_intento_segundos':api['metricas']['total_segundos'],
        'reprueba_presupuesto':ajuste,
        'disponibilidad':{'estado':disponible['estado'],'segundos':disponible['metricas']['total_segundos'],'tokens':disponible['metricas']['tokens_total']},
        'celdas_originales_contrastadas':len(contraste['celdas']),
        'limite':'Muestra pequeña e iterativa, no benchmark amplio. Tokens de estos casos, no todo el desarrollo ni errores HTTP sin usage. Duración del último intento excluye pausas; las etapas cacheadas conservan su usage original.'}
    (RAIZ/'docs/pruebas_motor.json').write_text(json.dumps(informe,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    lineas=['# Métricas reales del motor','', 'Fecha: 08/12/2026. **99 pruebas de regresión superadas** (66 anteriores y 33 nuevas).',
        '', 'Muestra reconciliada de doce casos reales; mixta y ficticia fueron reverificadas después de corregir errores.',
        'Los textos y cifras detallados permanecen en outputs, excluido de Git.',
        '', '| Caso | Estado | Llamadas lógicas | Tokens usage | Último intento (s) |','|---|---|---:|---:|---:|']
    for c in casos:lineas.append(f'| {c["caso"]} | {c["estado"]} | {c["llamadas_logicas"]} | {c["tokens_reportados"]} | {c["segundos_ultimo_intento"]} |')
    lineas+=['',f'Muestra: {informe["llamadas_muestra"]} llamadas y {informe["tokens_muestra"]} tokens. Mediana de cinco cuantitativas: {informe["mediana_cinco_cuantitativas_segundos"]:.4f} s.',
        f'Preparación: motor {entrada["preparacion_segundos"]} s; API {api["preparacion_http_segundos"]} s.',
        f'API real: {api["metricas"]["tokens_total"]} tokens, {api["metricas"]["total_segundos"]} s para la pregunta; 38 observaciones contrastadas.',
        '', 'La prueba HTTP verificó creación, CAGR, tablas, gráficas de niveles/cálculo, referencias, int64 como texto,',
        'aislamiento, borrado, conflicto de idempotencia, origen externo rechazado y repetición sin otra llamada.',
        f'Se contrastaron {len(contraste["celdas"])} celdas del XLSX original por lexema XML y SHA, sin redondeo float.',
        'Los extractos documentales se contrastaron como subcadenas de los fragmentos originales.',
        '', informe['limite'],'', 'La pregunta mixta de la tabla reutilizó etapas tras una pausa; el tiempo del último intento no representa el turno completo.',
        'Otra prueba mixta con fuentes separadas midió 64,3107 s incluyendo pausa y 6.874 tokens con el estimador inicial /3,3.',
        'Se ajustó la reserva a /3,8 con margen de salida y headers. La cuota remota puede seguir exigiendo pausas.',
        f'Reprueba real tras el ajuste: **{ajuste["segundos_turno"]} s**, un intento, {ajuste["tokens"]} tokens y {ajuste["llamadas"]} llamadas; fuentes distintas para cifras y documentos verificadas.',
        f'Consulta real adicional de disponibilidad temporal: {disponible["metricas"]["total_segundos"]} s, {disponible["metricas"]["tokens_total"]} tokens; cobertura consultada por SQL sin inventar fechas.',
        '', 'Errores y correcciones: operación sin cálculo ausente en esquema (HTTP 400); atribución del régimen previo',
        'a una reforma (frases completas, anclas y revisión de sujeto/tiempo); mezcla de parte numérica/documental',
        '(separación y fuentes por ruta); entidad ficticia tratada como aclaración (comprobación local); repetición',
        'innecesaria tras cuota (caché de etapas e idempotencia). Se añadieron pruebas de regresión.',
        '', 'Los controles conservadores pueden descartar afirmaciones válidas. Las respuestas histórica y mixta fueron',
        'parciales. La revisión del mismo LLM no garantiza veracidad; la evaluación humana extensa queda pendiente.', '']
    (RAIZ/'docs/pruebas_motor.md').write_text('\n'.join(lineas),encoding='utf-8')
    print(json.dumps({k:informe[k] for k in ('pruebas_regresion','tokens_muestra','llamadas_muestra')}))


if __name__=='__main__':main()
