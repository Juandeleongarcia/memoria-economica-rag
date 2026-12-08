"""Repite la actualización real bloqueando toda inferencia y contrasta archivos."""
import json
import time
from memoria_economica.rag.recuperacion.indice import actualizar,leer_activo,DIRECTORIO,json_atomico
from memoria_economica.rag.recuperacion.modelo import configuracion_modelo
from memoria_economica.rag.ingesta.adquisicion import RAIZ,huella,ahora


def main():
    inicio=time.perf_counter();meta,carpeta=leer_activo();conf,clave=configuracion_modelo()
    rutas={'indice':carpeta/'indice.faiss','puntero':DIRECTORIO/'activo.json','cache':DIRECTORIO/clave/'embeddings.sqlite3'}
    def estado():return {k:{'bytes':p.stat().st_size,'mtime_ns':p.stat().st_mtime_ns,'sha256':huella(p)} for k,p in rutas.items()}
    antes=estado();intentos=[]
    def inferencia_prohibida(**_):
        intentos.append(True);raise AssertionError('La repetición sin cambios no puede cargar el encoder')
    c=json.loads((RAIZ/'config/recuperacion.json').read_text(encoding='utf-8'))
    r=actualizar(lote=c['lote_embeddings'],hilos=c['hilos_cpu'],modelo_factory=inferencia_prohibida)
    despues=estado();correcto=antes==despues and not intentos and r['generados']==0 and r['estado']=='sin_cambios'
    reporte={'fecha_utc':ahora(),'correcto':correcto,'encoder_bloqueado':True,'intentos_de_inferencia':len(intentos),
        'antes':antes,'despues':despues,'actualizacion':r,'segundos':round(time.perf_counter()-inicio,3)}
    json_atomico(RAIZ/'docs/idempotencia_indice.json',reporte)
    print(json.dumps(reporte,ensure_ascii=False,indent=2));raise SystemExit(0 if correcto else 1)


if __name__=='__main__':main()
