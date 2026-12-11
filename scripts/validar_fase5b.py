"""Tres consultas locales con checkpoint; máximo tres generaciones, sin Groq."""
import json
import time
import uuid
from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar, sha
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.conversaciones import Conversaciones

OUT = RAIZ/'outputs/fase5b/validacion'


def main():
    cases = {q['id']: q for q in banco('desarrollo')}
    queries = [('H1', cases['Q0068']['pregunta']), ('H2', cases['Q0081']['pregunta']),
               ('M1', '¿Qué consecuencias tuvo la crisis financiera de 2008 sobre el desempleo español?')]
    manifest = {'modelo': 'qwen3.5:4b', 'configuracion': 'A estable; índice original',
                'casos': [list(q) for q in queries], 'max_generaciones': 3,
                'preguntas_fuera_ajuste': ['Q0068', 'Q0081'],
                'fuera_ajuste_no_es_test_independiente': True,
                'sha256': {s: sha(RAIZ/s) for s in ['config/contexto_local.json', 'config/modelo_e5.json',
                    'config/permisos_contexto.json', 'indexes/e5/activo.json',
                    'src/memoria_economica/rag/motor/local.py', 'src/memoria_economica/llm/ollama.py']}}
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT/'manifest.json'
    if path.exists() and json.loads(path.read_text(encoding='utf-8')) != manifest:
        raise ValueError('Configuración distinta: no mezclar respuestas')
    guardar(path, manifest)
    if all((OUT/(qid+'.json')).exists() for qid, _ in queries):
        print('Tres resultados conservados; no se repiten.', flush=True)
        return
    m = MotorLocal(preparar=False, conversaciones=Conversaciones(OUT/'conversaciones.sqlite3'))
    try:
        start = time.perf_counter()
        m.preparar()
        guardar(OUT/'precarga.json', {'segundos': time.perf_counter()-start})
        actual = m.contexto.recuperar
        current = [None]
        def recuperar(plan, *args, **kwargs):
            evidence, diag = actual(plan, *args, **kwargs)
            guardar(OUT/(current[0]+'_contexto.json'), {'evidencias': evidence, 'diagnostico': diag})
            return evidence, diag
        m.contexto.recuperar = recuperar
        generar = m.cliente.generar_local
        attempts = OUT/'intentos.json'
        ledger = json.loads(attempts.read_text(encoding='utf-8')) if attempts.exists() else []
        def limitada(*args, **kwargs):
            if len(ledger) >= 3:
                raise RuntimeError('Presupuesto agotado; no repetir una generación interrumpida automáticamente')
            ledger.append({'id': current[0], 'estado': 'iniciada'})
            guardar(attempts, ledger)  # Se reserva antes de inferir, incluso si hay corte.
            result = generar(*args, **kwargs)
            ledger[-1]['estado'] = 'completada'
            guardar(attempts, ledger)
            return result
        m.cliente.generar_local = limitada
        for qid, question in queries:
            target = OUT/(qid+'.json')
            if target.exists():
                continue
            if any(x['id'] == qid for x in ledger):
                print(qid, 'ya iniciado sin resultado: revisión manual; no se repite.', flush=True)
                continue
            current[0] = qid
            cid = m.conversaciones.nueva()['conversacion_id']
            response = m.preguntar(cid, str(uuid.uuid4()), question).model_dump(mode='json')
            guardar(target, response)
            print(qid, response['estado'], response['metricas'], flush=True)
    finally:
        m.cerrar()


if __name__ == '__main__':
    main()
