"""Inspección local de contexto automático, sin generar ni reservar extractos."""
import json
import sys
from pathlib import Path
from unittest.mock import patch
from memoria_economica.rag.motor.local import MotorLocal
from memoria_economica.rag.motor.periodos import consulta_documental
from memoria_economica.rag.motor.simple import validar_contexto_local

ROOT=Path(__file__).resolve().parents[1]

def main():
    m=MotorLocal();m.preparar()
    try:
        cases=json.loads((ROOT/'docs/fase17/diseno.json').read_text(encoding='utf-8'))['preguntas']
        for case in cases:
            if case['id'] not in (sys.argv[1:] or ('R2','R3','R6')):continue
            p=m.interpretar_local(case['pregunta']);q=consulta_documental(case['pregunta']) if p.intencion=='mixta' else case['pregunta']
            def comprobar(payload,r,policy,**kwargs):return validar_contexto_local(payload,r,policy,reservar=False)
            # Mismas comprobaciones de identidad/permisos; sin reservar porque
            # no se llama al LLM y el texto no sale de la inspección privada.
            with patch('memoria_economica.rag.motor.simple.validar_contexto_local',comprobar):ev,diag=m.contexto.recuperar(p.model_copy(update={'pregunta_resuelta':q}))
            folder=ROOT/'outputs/fase17/contextos_revisados';folder.mkdir(exist_ok=True)
            (folder/(case['id']+'.json')).write_text(json.dumps({'caso':case,'evidencias':ev,'diagnostico':diag},ensure_ascii=False,indent=2),encoding='utf-8')
            print(case['id'],[(e['evidencia_id'],e['referencia']['titulo']) for e in ev],flush=True)
    finally:m.cerrar()

if __name__=='__main__':main()
