"""Sondeo HTTP local de solo lectura; no consulta conversaciones ni Groq."""
from datetime import datetime, timezone
import json
from urllib.request import urlopen
from urllib.error import HTTPError
from memoria_economica.evaluacion.referencias import RAIZ, guardar


def main():
    rows=[]
    for route in ('/','/api/salud','/api/estado','/api/recursos','/api/openapi.json','/openapi.json'):
        try:
            with urlopen('http://127.0.0.1:8000'+route,timeout=10) as response:
                data=response.read();record={'ruta':route,'http':response.status,'bytes':len(data)}
                if route=='/api/salud':record['salud']=json.loads(data)
                if route=='/api/openapi.json':record['rutas_openapi']=len(json.loads(data)['paths'])
        except HTTPError as error:record={'ruta':route,'http':error.code}
        record['esperado']=404 if route=='/openapi.json' else 200
        record['correcto']=record['http']==record['esperado'];rows.append(record)
    report={'fecha_utc':datetime.now(timezone.utc).isoformat(),'metodo':'GET local real; sin leer historial ni crear conversaciones',
            'correcto':all(r['correcto'] for r in rows),'resultados':rows}
    guardar(RAIZ/'docs/evaluacion/http_local.json',report)
    print(json.dumps(report,ensure_ascii=False))
    if not report['correcto']:raise SystemExit(1)


if __name__=='__main__':main()
