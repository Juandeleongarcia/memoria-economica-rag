"""Chat provisional: /nueva, /fuentes, /locales, /salir. No exporta corpus."""
import argparse
import json
import sys
from uuid import uuid4
from memoria_economica.rag.motor.servicio import ServicioRAG, ServicioNoDisponible


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stderr.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--pregunta',help='Consulta única; omitir para chat interactivo')
    parser.add_argument('--busqueda-local',help='Solo referencias y extractos literales permitidos; cero llamadas a Groq')
    parser.add_argument('--json',action='store_true',help='Respuesta completa para inspección local')
    args=parser.parse_args()
    servicio=ServicioRAG();ultima=None;sid=None;pregunta_anterior=None
    try:
        print('Preparando recursos locales una vez por proceso…',file=sys.stderr)
        if args.busqueda_local:
            print(json.dumps(servicio.ejecutar('buscar_local',args.busqueda_local),ensure_ascii=False,indent=2));return 0
        cid=servicio.ejecutar('conversaciones.nueva')['conversacion_id']
        print('Conversación: '+cid,file=sys.stderr)
        while True:
            try:pregunta=args.pregunta if args.pregunta else input('Tú> ').strip()
            except (EOFError,KeyboardInterrupt):break
            if not pregunta:continue
            if pregunta=='/salir':break
            if pregunta=='/nueva':
                cid=servicio.ejecutar('conversaciones.nueva')['conversacion_id'];ultima=None
                print('Conversación nueva: '+cid);continue
            if pregunta=='/fuentes':
                print(json.dumps(ultima.referencias if ultima else [],ensure_ascii=False,indent=2));continue
            if pregunta=='/locales':
                print(json.dumps(ultima.evidencias_locales if ultima else [],ensure_ascii=False,indent=2));continue
            if pregunta.startswith('/buscar-local '):
                print(json.dumps(servicio.ejecutar('buscar_local',pregunta[len('/buscar-local '):]),ensure_ascii=False,indent=2));continue
            if not (ultima and ultima.estado in ('limite_uso','error_tecnico') and pregunta==pregunta_anterior):sid=str(uuid4())
            pregunta_anterior=pregunta
            ultima=servicio.ejecutar('preguntar',cid,sid,pregunta)
            if args.json:print(ultima.model_dump_json(indent=2))
            else:
                print(f'\n[{ultima.estado}] {ultima.respuesta}')
                for ref in ultima.referencias:
                    b=ref.get('referencia',ref)
                    print(f'  [{ref["evidencia_id"]}] '+str(b.get('titulo',b.get('fuente_nombre',b.get('fuente_id'))))+' — '+str(b.get('url_original','')))
                if ultima.limitaciones:print('Limitaciones: '+'; '.join(ultima.limitaciones))
                if ultima.evidencias_locales:print('Referencias de consulta local (no enviadas a Groq): '+str(len(ultima.evidencias_locales))+'; use /locales para verlas.')
                print('Métricas: '+json.dumps({k:v for k,v in ultima.metricas.items() if k in ('tokens_total','numero_llamadas','total_segundos')},ensure_ascii=False))
            if args.pregunta:break
    except ServicioNoDisponible:
        print('Motor no disponible. Ejecute las comprobaciones de recursos y configuración sin compartir claves.',file=sys.stderr)
        return 1
    finally:servicio.cerrar()
    return 0


if __name__=='__main__':raise SystemExit(main())
