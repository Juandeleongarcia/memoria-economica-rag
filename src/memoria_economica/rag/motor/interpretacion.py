"""Contratos semánticos del plan; nunca añade hechos ni cifras de respuesta."""
import re
from ..almacenamiento.tipos import normalizar_nombre


def ajustar_plan(plan, pregunta, anterior=None):
    n=normalizar_nombre(pregunta).lstrip('¿¡ ');changes=[]
    if plan.intencion=='ambigua' and not plan.indicadores and plan.acontecimientos and re.match(r'^(?:como|por que|que (?:factores|caracterizo|papel|consecuencias|efectos|desequilibrios|relacion))\b',n) and not re.search(r'\b(?:cuanto|cuantos|cifra|valor|tasa|nivel)\b',n):
        plan.intencion='historica';plan.aclaracion=None;plan.operacion='ninguna'
        changes.append('explicacion_historica_con_tema_explicito_no_exige_pais')
    previous=(anterior or {}).get('parametros_anteriores',{})
    follow=bool(previous and re.search(r'^(?:y\b|para\b.*\bahora\b|pon\b|muestra\b|calcula\b|compara\b)|\b(?:esa evolucion|manteniendo|mismo indicador|definicion anterior)\b',n))
    numeric=plan.intencion in ('cuantitativa','mixta') or (follow and previous.get('intencion') in ('cuantitativa','mixta'))
    if numeric and follow:
        # Heredar solo parámetros que el usuario no esté sustituyendo.
        new_concept=bool(re.search(r'\b(?:inflacion|desempleo|poblacion|salario|deuda|pib|nominal|real|interes|exportacion|importacion)\b',n))
        if not plan.indicadores and not new_concept:
            plan.indicadores=previous.get('indicadores',[]);changes.append('indicador_del_ultimo_resultado_valido')
        if not plan.territorios and re.search(r'\b(?:esa|ese|misma|mismo)\b',n):
            plan.territorios=previous.get('territorios',[]);changes.append('territorio_del_ultimo_resultado_valido')
        years=re.findall(r'\b(?:19|20)\d{2}\b',pregunta)
        if re.search(r'\bhasta\b',n) and len(years)==1:
            plan.hasta=years[0]
            if not plan.desde:plan.desde=previous.get('desde');changes.append('inicio_del_ultimo_resultado_valido')
        elif not years and re.search(r'\b(?:esa evolucion|mismo periodo|manteniendo|anterior)\b',n):
            plan.desde=plan.desde or previous.get('desde');plan.hasta=plan.hasta or previous.get('hasta')
            changes.append('intervalo_del_ultimo_resultado_valido')
        if re.search(r'\b(?:tabla|grafico)\b',n):plan.operacion='serie'
    if numeric:
        if plan.operacion=='disponibilidad' and re.search(r'\b(?:cuanto|cual fue|cual era)\b',n) and not re.search(r'\b(?:disponible|disponibles|cobertura|disponibilidad)\b',n):
            plan.operacion='valor';changes.append('dato_solicitado_no_es_inventario_temporal')
        if 'puntos porcentuales' in n:plan.operacion='puntos_porcentuales';changes.append('operacion_explicita_pp')
        elif re.search(r'\b(?:cambio|variacion|aumento|reduccion|caida)\b.*\bporcentual\b',n):
            plan.operacion='porcentual';changes.append('operacion_explicita_porcentual')
        if follow and plan.intencion=='ambigua' and plan.indicadores and plan.territorios and plan.desde and plan.hasta and not new_concept:
            plan.intencion='cuantitativa';plan.aclaracion=None;changes.append('elipsis_resuelta_con_parametros_verificados')
    if plan.intencion=='historica' and plan.aclaracion:
        rationale=normalizar_nombre(plan.aclaracion)
        if re.match(r'(?:la pregunta|se trata de|no se solicitan|no requiere)',rationale):
            plan.aclaracion=None;changes.append('justificacion_no_es_aclaracion')
    # La reformulación del LLM no puede sustituir la pregunta por su respuesta.
    plan.pregunta_resuelta=pregunta
    return plan,changes
