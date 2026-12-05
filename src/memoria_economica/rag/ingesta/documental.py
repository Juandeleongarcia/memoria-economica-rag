"""Selección explícita de texto auditado; sin recuperación de información."""


def evidencia_textual(fuente: dict):
    archivos=fuente.get('archivos',[])
    alternativa=next((a for a in archivos if a['formato']=='TXT' and a['validacion'].get('alternativa_revisada')),None)
    return alternativa or next((a for a in archivos if a['formato']=='TXT'),None) or next((a for a in archivos if a['formato']=='PDF'),None)


def texto_apto(fuente: dict, archivo: dict | None) -> bool:
    if not archivo:return False
    v=archivo['validacion']
    excluido=fuente.get('control_calidad',{}).get('excluir_texto',False) and not v.get('alternativa_revisada',False)
    return v.get('texto_util',v.get('caracteres',v.get('caracteres_extraibles',0))>=300) and not v.get('requiere_ocr',False) and not excluido
