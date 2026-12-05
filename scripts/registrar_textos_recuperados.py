"""Registra solo alternativas completas cuyas muestras se han revisado expresamente."""
import argparse
import json
import shutil
from pathlib import Path

from memoria_economica.rag.ingesta.adquisicion import RAIZ, ahora, guardar_json, huella, registro_archivo
from memoria_economica.rag.ingesta.validacion import validar


def registrar(ident,fuente,informe):
    original=next(a for a in fuente['archivos'] if a['formato']=='PDF')
    assert huella(RAIZ/original['ruta_local'])==original['sha256']
    if ident=='hfs_hiperinflacion':
        carpeta=RAIZ/'data/processed/alternativo'/ident/original['sha256'][:16]
        objeto=json.loads((carpeta/'paginas.json').read_text(encoding='utf-8'))
        paginas=objeto['paginas'];motor=objeto['motor'];versiones=objeto['versiones']
        ocr_dir=RAIZ/'data/processed/ocr'/ident/original['sha256'][:16]
        if ocr_dir.is_dir():
            destino=(RAIZ/'.cache/ocr_resultados'/ident/original['sha256'][:16]).resolve()
            assert ocr_dir.resolve().is_relative_to(RAIZ/'data/processed/ocr')
            assert destino.is_relative_to(RAIZ/'.cache/ocr_resultados') and not destino.exists()
            destino.parent.mkdir(parents=True,exist_ok=True);shutil.move(str(ocr_dir),str(destino))
            r=informe[ident];r['estado']='resuelto_pdfminer_ocr_no_elegido';r['alternativa_elegida']=(carpeta/'completo.txt').relative_to(RAIZ).as_posix()
            for pagina in r['paginas']:pagina['ruta']=str((destino/Path(pagina['ruta']).name).relative_to(RAIZ).as_posix())
    else:
        r=informe[ident]
        if not r.get('completo') or r['estado'] not in {'pendiente_revision_muestras','registrado_tras_revision'}:raise ValueError('OCR incompleto: no registrar como evidencia')
        assert r['original_sha256']==original['sha256']
        carpeta=RAIZ/Path(r['ruta_txt']).parent
        paginas=[{'pagina_pdf':x['pagina_pdf'],'texto':(RAIZ/x['ruta']).read_text(encoding='utf-8'),'caracteres':x['caracteres']} for x in r['paginas']]
        # Checkpoints e imágenes de revisión no forman parte del corpus activo.
        destino=(RAIZ/'.cache/ocr_resultados'/ident/original['sha256'][:16]).resolve()
        assert carpeta.resolve().is_relative_to(RAIZ/'data/processed/ocr')
        assert destino.is_relative_to(RAIZ/'.cache/ocr_resultados')
        if destino.exists():raise ValueError('Checkpoint de destino ya existe: revisar sin sobrescribir')
        destino.parent.mkdir(parents=True,exist_ok=True)
        shutil.move(str(carpeta),str(destino))
        carpeta.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(destino/'completo.txt',carpeta/'completo.txt')
        guardar_json(carpeta/'paginas.json',{'original_sha256':original['sha256'],'motor':r['motor'],'paginas':paginas})
        motor=r['motor'];versiones={'idioma':'es-ES','render':'Poppler local, lado mayor 2400; respaldo 1600'}
        r['estado']='registrado_tras_revision';r['checkpoints_privados']=destino.relative_to(RAIZ).as_posix()
        # Los localizadores finales quedan en paginas.json; los checkpoints son auxiliares.
        for pagina in r['paginas']:pagina['ruta']=str((destino/Path(pagina['ruta']).name).relative_to(RAIZ).as_posix())
    if len(paginas)!=original['validacion']['paginas']:raise ValueError('No están todas las páginas')
    caracteres=[len(p['texto'].strip()) for p in paginas]
    if sum(c>=150 for c in caracteres)<len(paginas)*.7:raise ValueError('Insuficiente texto aprovechable: revisar manualmente')
    txt=carpeta/'completo.txt';v=validar(txt,'TXT')
    excluidas=fuente.get('control_calidad',{}).get('paginas_excluidas_revision',[])
    v.update(alternativa_revisada=True,texto_util=True,requiere_ocr=False,motor=motor,versiones_motor=versiones,
        paginas=len(paginas),paginas_texto_aprovechable=sum(c>=150 and n not in excluidas for n,c in enumerate(caracteres,start=1)),paginas_sin_texto=sum(c<50 for c in caracteres),caracteres_por_pagina=caracteres,paginas_excluidas_revision=excluidas,
        revision_muestras={'fecha_utc':ahora(),'paginas_pdf':[5,7,10] if ident=='hfs_hiperinflacion' else sorted({min(5,len(paginas)),max(1,len(paginas)//2),max(1,len(paginas)-2)}),'criterio':'Cotejo visual de muestras y lectura de texto de inicio, centro y final. No es revisión íntegra ni validación de cifras/tablas.'},
        advertencia='Usar narrativa y localizadores revisados. OCR no valida cifras ni tablas; cotejar el PDF antes de cualquier cálculo.')
    archivos=[a for a in fuente['archivos'] if a['papel'] not in {'texto_alternativo_revisado','paginas_texto_alternativo'}]
    archivos.append(registro_archivo(txt,'TXT',v,'texto_alternativo_revisado',original['sha256']))
    meta=carpeta/'paginas.json';archivos.append(registro_archivo(meta,'JSON',validar(meta,'JSON'),'paginas_texto_alternativo',original['sha256']))
    fuente['archivos']=archivos


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ids',nargs='+',required=True);p.add_argument('--muestras-revisadas',action='store_true',required=True);a=p.parse_args()
    mp=RAIZ/'data/manifests/fuentes.json';m=json.loads(mp.read_text(encoding='utf-8'))
    rp=RAIZ/'docs/recuperacion_ocr.json';r=json.loads(rp.read_text(encoding='utf-8'));por_id={d['id']:d for d in r['documentos']}
    for ident in a.ids:
        f=next(f for f in m['fuentes'] if f['id']==ident)
        if any(x['papel']=='texto_alternativo_revisado' for x in f['archivos']):print(ident,'ya registrado; no se repite');continue
        registrar(ident,f,por_id);guardar_json(mp,m);guardar_json(rp,r);print(ident,'texto alternativo registrado',flush=True)


if __name__=='__main__':main()
