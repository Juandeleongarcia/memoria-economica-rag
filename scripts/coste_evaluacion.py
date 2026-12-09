"""Usage y esperas guardadas, con límites explícitos; sin solicitudes remotas."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar
from memoria_economica.evaluacion.metricas import distribucion


def main():
    run=RAIZ/'outputs/evaluacion_intensiva/baseline_v1'
    previous=json.loads((run/'conservacion_79.json').read_text(encoding='utf-8'))
    cases={c['id']:c for c in banco('desarrollo')+banco('final')}
    calls=[json.loads(line) for line in (run/'llamadas.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    attempts=[json.loads(p.read_text(encoding='utf-8')) for p in (run/'intentos').rglob('*.json')]
    results=[json.loads(p.read_text(encoding='utf-8')) for p in (run/'resultados').glob('*.json')]
    limits=Counter();waiting=defaultdict(float);http_errors=Counter()
    for r in attempts:
        waiting[r['id']]=max(waiting[r['id']],r['espera_acumulada_segundos'])
        if r['respuesta']['estado']=='limite_uso':
            if r.get('limites_remotos'):
                for event in r['limites_remotos']:limits[event['categoria']]+=1
            else:limits['sin_429_remoto_registrado_presupuesto_local_posible']+=1
    # Los errores del último resultado no se suman sobre todos los intentos: pueden
    # arrastrarse de una etapa cacheada y duplicar el mismo fallo.
    for r in results:
        for error in r['respuesta'].get('metricas',{}).get('errores_http',[]):
            http_errors[str(error.get('http_status'))+':'+str(error.get('codigo'))]+=1
    def usage(rows):
        return {'llamadas_con_usage':len(rows),'tokens_entrada':sum(r['tokens_entrada'] for r in rows),
            'tokens_salida':sum(r['tokens_salida'] for r in rows),'tokens_total':sum(r['tokens_total'] for r in rows),
            'latencia_llamada_segundos':distribucion(r.get('latencia_segundos') for r in rows)}
    categories=defaultdict(list)
    for call in calls:categories[cases[call['id']]['tipo']].append(call)
    added=[r for r in results if r['id'] not in previous['resultados_previos']]
    report={'fecha_utc':datetime.now(timezone.utc).isoformat(),'acumulado':usage(calls),
        'bloque_20261209':{'inicio_contraste_utc':previous['fecha_utc'],
            'resultados_anteriores':len(previous['resultados_previos']),'resultados_nuevos':len(added),
            **usage([r for r in calls if r['fecha_utc']>=previous['fecha_utc']]),
            'espera_acumulada_guardada_resultados_nuevos_segundos':sum(r['espera_acumulada_segundos'] for r in added)},
        'por_categoria_usage':{k:usage(v) for k,v in categories.items()},
        'intentos_limitados':dict(limits),
        'espera_maxima_guardada_por_uuid_suma_segundos':sum(waiting.values()),
        'errores_http_en_resultados_terminales':dict(http_errors),
        'limites':['Usage no equivale a contador de cuota: Groq excluye tokens de prompt cacheados; ese detalle no se registró.',
            'Error de red o HTTP sin usage no tiene consumo de tokens conocido. No es factura.',
            'La suma de esperas máximas por UUID es cota inferior si la misma pregunta se interrumpe en varios procesos/días.',
            'Intentos sin 429 remoto registrado pueden proceder del presupuesto local conservador; no atribuirlos todos a Groq.',
            'No sumar errores_http de todos los intentos: una etapa cacheada puede conservar el mismo error.']}
    report['limites'].append('Los errores HTTP listados son registros conservados, no un conteo completo de SDK: el último fallo de reparación puede no añadir otra entrada. No inferir requests totales solo desde usage.')
    report['limites'].append('El usage incluye etapas completadas de preguntas aún interrumpidas; no dividirlo por resultados como coste exclusivo de respuestas terminadas.')
    guardar(RAIZ/'docs/evaluacion/coste.json',report)
    print(json.dumps({k:v for k,v in report.items() if k not in ('por_categoria_usage','limites')},ensure_ascii=False))


if __name__=='__main__':main()
