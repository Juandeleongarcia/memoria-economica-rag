"""Cruza inventario auditado, banco y ejecución sin inferencia ni nuevas descargas."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
import json
from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar


def main():
    inventory = json.loads((RAIZ/'docs/cobertura_sqlite.json').read_text(encoding='utf-8'))
    cases = banco('desarrollo') + banco('final')
    run = RAIZ/'outputs/evaluacion_intensiva/baseline_v1'
    results = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in (run/'resultados').glob('*.json')}
    refs = {p.stem: json.loads(p.read_text(encoding='utf-8')) for p in (run.parent/'referencias').glob('*.json')}
    policy = json.loads((RAIZ/'config/permisos_contexto.json').read_text(encoding='utf-8'))
    documents = list(policy['documentos'].values()) if isinstance(policy['documentos'], dict) else policy['documentos']

    def summarize(rows):
        used = [results[c['id']] for c in rows if c['id'] in results]
        return {'banco': len(rows), 'desarrollo': sum(c['particion']=='desarrollo' for c in rows),
                'final': sum(c['particion']=='final' for c in rows),
                'referencia_preparada': sum(refs.get(c['id'], {}).get('estado')=='preparado' for c in rows),
                'ejecutadas': len(used), 'estados_declarados_motor': dict(Counter(r['respuesta']['estado'] for r in used)),
                'calidad_semantica': 'Pendiente de revisión humana; suficiente no equivale a correcto.'}

    themes, geographies = defaultdict(list), defaultdict(list)
    for c in cases:
        themes[c['tema']].append(c)
        for territory in c.get('territorios', []): geographies[territory].append(c)
    periods = []
    for lo, hi in ((1900,1913),(1914,1918),(1919,1938),(1939,1945),(1946,1959),(1960,1972),
                   (1973,1989),(1990,2007),(2008,2019),(2020,2026)):
        rows = [c for c in cases if isinstance(c.get('desde'),int) and isinstance(c.get('hasta'),int)
                and c['desde']<=hi and c['hasta']>=lo]
        annual = [r for r in inventory['cobertura_economica_normalizada_por_anio'] if lo<=r['anio']<=hi]
        periods.append({'desde':lo,'hasta':hi, **summarize(rows),
                        'observaciones_normalizadas_inventario':sum(r['observaciones'] for r in annual),
                        'indicadores_inventario':sorted({r['indicador_id'] for r in annual}),
                        'nota':'Conteos de presencia; no garantizan continuidad, metodología compatible ni respuesta.'})
    pending = defaultdict(list)
    for c in cases:
        if c['id'] in results: continue
        status = refs.get(c['id'], {}).get('estado','sin_preparar')
        pending['final_reservado' if c['particion']=='final' else 'ejecutable_pendiente' if status=='preparado' else status].append(c['id'])
    report = {'fecha_utc':datetime.now(timezone.utc).isoformat(), 'estado':'evaluación parcial, no certificación final',
        'inventario_fecha':inventory['fecha_utc'], 'inventario_reutilizado_tras_auditoria_integridad':True,
        'economia':{k:inventory['economia'][k] for k in ('observaciones_vigentes','series_con_observaciones_vigentes',
            'indicadores_normalizados_con_datos','territorios_con_datos','territorios_por_tipo','fuentes_integradas','estados')},
        'documentos':{'activos':inventory['documental']['documentos_activos'],'fragmentos':inventory['documental']['fragmentos_activos'],
            'paginas_incluidas_virtuales_html':inventory['documental']['paginas_incluidas_virtuales_html'],
            'remoto_registrado':sum(d['groq_extractos'] for d in documents),
            'remoto_operativo_sin_saldos_inciertos':sum(d['groq_extractos'] and not d.get('saldo_previo_no_certificado') for d in documents),
            'solo_local_textual':sum(not d['groq_extractos'] and d['recuperacion_textual'] for d in documents),
            'solo_bibliografia':sum(not d['recuperacion_textual'] for d in documents)},
        'resumen':summarize(cases), 'temas':{k:summarize(v) for k,v in themes.items()},
        'geografias_intencion_banco':{k:summarize(v) for k,v in geographies.items()},
        'periodos':periods, 'pendientes_por_motivo':dict(pending),
        'limites':['Geografías y fechas del banco son intención del diseño, no pertinencia acreditada de las respuestas.',
            'Una pregunta puede aparecer en varios territorios y periodos; no sumar como preguntas distintas.',
            'Los metadatos de documentos no prueban cobertura temática del contenido.',
            'Sin referencia suficiente no se atribuye ausencia a todo el corpus.',
            'Los datos no_clasificado no se convierten en observados; previsiones no son historia realizada.']}
    guardar(RAIZ/'docs/evaluacion/matriz_cobertura.json',report)
    print(json.dumps({'ejecutadas':len(results),'pendientes':{k:len(v) for k,v in pending.items()}},ensure_ascii=False))


if __name__=='__main__':main()
