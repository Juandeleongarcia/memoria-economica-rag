"""Congelar selección previa a las ocho consultas generativas, sin volver a buscar."""
from memoria_economica.evaluacion.referencias import RAIZ,guardar,sha
from evaluar_recuperacion_fase8 import OUT,leer

def main():
    target=OUT/'seleccion.json'
    if target.exists():print('Selección conservada; no reajustar.');return
    summary=leer(OUT/'resumen_recuperacion.json')
    if summary['pendientes']:raise RuntimeError('Faltan comprobaciones de recuperación')
    files=['config/recuperacion_fase8.json','config/lexico_bilingue_ampliado.json',
        'src/memoria_economica/rag/recuperacion/bilingue.py','src/memoria_economica/rag/recuperacion/jerarquica.py',
        'src/memoria_economica/rag/recuperacion/seleccion_conceptual.py','src/memoria_economica/rag/motor/documental_fase8.py',
        'src/memoria_economica/llm/fundamentado.py','src/memoria_economica/rag/motor/validacion.py',
        'src/memoria_economica/rag/recuperacion/calidad.py','config/permisos_contexto.json','config/modelo_e5.json',
        'indexes/e5/activo.json','indexes/jerarquico_fase8/manifest.json']
    guardar(target,{'estrategia':'contexto_conceptual','motivo':'Mayor recall conocido @20 (39,24% frente a 32,99%); cobertura de anclas 27,08% frente a 18,75%. Re-selección conserva dos pasajes complementarios de Dawes frente a uno, sin cambiar rankings. Persisten distractores y cobertura baja; no se declara resuelto.',
        'resumen_recuperacion':summary['resumen'],'sha_muestra':sha(OUT/'muestra.json'),
        'huellas':{f:sha(RAIZ/f) for f in files},'sin_preguntas_finales':True,
        'validacion':'Ocho consultas, cinco no usadas para elegir la configuración de recuperación; no evaluación final independiente.'})
    print('Selección congelada antes de generar.')

if __name__=='__main__':main()
