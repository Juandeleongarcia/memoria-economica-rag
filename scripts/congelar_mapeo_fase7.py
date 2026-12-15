"""Congela el candidato antes de la validación de preguntas fuera del diseño."""
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from memoria_economica.rag.motor.esquemas import Borrador
from memoria_economica.rag.motor.validacion import validar
from mapeo_fase7 import MAP,leer

def main():
    rows=[]
    for cid in ('P1','P2'):
        old=leer(MAP/'resultados'/(cid+'.json'));context=leer(MAP/'contextos'/(cid+'.json'))
        claims=[]
        for part in old['salida_original']['partes']:
            fid,e=next(iter(part['fuentes'].items()))
            claims.append({'texto':part['texto'],'evidencia_id':fid,'cita_literal':e['texto'],'causal':False})
        valid,rejected=validar(Borrador.model_validate({'afirmaciones':claims,'aspectos_sin_evidencia':[]}),context['evidencias'])
        rows.append({'id':cid,'pregunta':old['pregunta'],'respuesta_revalidada':'\n\n'.join(a.texto+' ['+a.evidencia_id+']' for _,a in valid),
                     'rechazos':rejected,'nueva_generacion':False})
    guardar(MAP/'revalidacion_determinista.json',rows)
    files=['config/historico_fundamentado.json','src/memoria_economica/llm/por_pasaje.py',
        'src/memoria_economica/rag/motor/fundamentado.py','src/memoria_economica/rag/motor/validacion.py',
        'src/memoria_economica/rag/motor/cantidades.py','config/permisos_contexto.json','indexes/e5/activo.json']
    path=MAP/'seleccion.json'
    if path.exists():raise RuntimeError('Selección ya congelada, no se reajusta')
    guardar(path,{'modelo':'qwen3.5:4b','estrategia':'tres mapeos independientes sin revisor LLM',
        'motivo':'Bretton Woods responde diseño, tensiones y transición con citas correspondientes. Gran Depresión conserva dos aportes parciales y el guardado determinista excluye la negación invertida. El revisor LLM se descarta por falsos rechazos. Validar fuera del diseño antes de activar.',
        'huellas':{f:sha(RAIZ/f) for f in files}})
    print('Congelado. Dos pilotos conservados; revalidación separada sin nuevas generaciones.')

if __name__=='__main__':main()
