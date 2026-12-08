"""Comparación controlada de permisos. Resultados y textos permanecen privados.

Ejecutar --fase antes antes de cambiar registro/código y --fase despues al terminar.
Sin --groq solo hace recuperación local. No adquiere conocimiento económico remoto.
"""
import argparse
import json
import sys
import time
from uuid import uuid4
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.motor.esquemas import Plan
from memoria_economica.rag.motor.motor import MotorRAG

PREGUNTAS=[
 '¿Qué mecanismos internacionales contribuyeron a la Gran Depresión?',
 '¿Qué cambios monetarios se acordaron en Bretton Woods?',
 '¿Cómo afectaron las crisis del petróleo a la economía internacional durante los años setenta?',
 '¿Qué problemas económicos motivaron las reformas de India de 1991?',
 '¿Qué problemas explican la crisis de deuda latinoamericana de los años ochenta?',
 '¿Cómo evolucionó la política económica en la reconstrucción japonesa de posguerra?',
 '¿Qué efectos tuvo la crisis del ducado de Zorvania de 1973 sobre su moneda?',
]


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fase',required=True,choices=['antes','despues']);p.add_argument('--groq',action='store_true');args=p.parse_args()
    m=MotorRAG();resultado={'fase':args.fase,'recursos':m.estado(),'recuperacion':[],'respuestas':[]}
    destino=RAIZ/f'outputs/permisos_{args.fase}.json'
    def guardar():destino.write_text(json.dumps(resultado,ensure_ascii=False,indent=2),encoding='utf-8')
    try:
        for pregunta in PREGUNTAS:
            plan=Plan(intencion='historica',pregunta_resuelta=pregunta,territorios=[],indicadores=[],desde=None,hasta=None,acontecimientos=[],fuentes=[],operacion='ninguna',frecuencia=None,incluir_previsiones=False,documentos=[],tabla=False,grafico=False,aclaracion=None,idioma='es')
            evidencias,diag=m.contexto.recuperar(plan)
            registro={'pregunta':pregunta,'evidencias':evidencias,'diagnostico':diag}
            resultado['recuperacion'].append(registro);guardar()
            print(json.dumps({'fase':args.fase,'pregunta':pregunta,'evidencias_contexto':len(evidencias),'fuentes':[e['referencia']['fuente_id'] for e in evidencias]},ensure_ascii=False),flush=True)
        if args.groq:
            for pregunta in PREGUNTAS[:2]:
                cid=m.conversaciones.nueva()['conversacion_id'];sid=str(uuid4());inicio=time.perf_counter()
                for intento in range(3):
                    r=m.preguntar(cid,sid,pregunta)
                    if r.estado!='limite_uso':break
                    espera=min(61,max(1,r.reintentar_en_segundos or 61))+1
                    print(json.dumps({'pausa_indicada':espera},ensure_ascii=False),flush=True)
                    for _ in range(int(espera)):time.sleep(1)
                resultado['respuestas'].append({'pregunta':pregunta,'resultado':r.model_dump(),'segundos_turno':round(time.perf_counter()-inicio,4)});guardar()
                print(json.dumps({'fase':args.fase,'estado':r.estado,'referencias':len(r.referencias),'tokens':r.metricas.get('tokens_total'),'respuesta':r.respuesta},ensure_ascii=False),flush=True)
    finally:m.cerrar()


if __name__=='__main__':main()
