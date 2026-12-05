"""OCR de originales locales, por lotes reanudables. No altera el manifiesto activo.

Requiere Poppler y OCR Windows ya instalados; no descarga modelos ni instala idiomas.
Los TXT privados por página no son nuevos documentos ni datos económicos validados.
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

from memoria_economica.rag.ingesta.adquisicion import RAIZ, ahora, guardar_json, huella
from memoria_economica.rag.ingesta.validacion import caracterizar_texto


def recuperar(f: dict, max_paginas: int | None = None, escala: int = 2400):
    original=next(a for a in f['archivos'] if a['formato']=='PDF')
    pdf=RAIZ/original['ruta_local'];sha=huella(pdf)
    if sha!=original['sha256']:raise ValueError('Original modificado')
    salida=RAIZ/'data/processed/ocr'/f['id']/sha[:16]
    salida.mkdir(parents=True,exist_ok=True)
    temporal=RAIZ/'.cache/ocr'/f['id'];temporal.mkdir(parents=True,exist_ok=True)
    ejecutable=shutil.which('pdftoppm')
    if not ejecutable:raise RuntimeError('Poppler no disponible; no se instala automáticamente')
    n=original['validacion']['paginas'];limite=min(n,max_paginas or n)
    paginas=[]
    for inicio in range(1,limite+1,10):
        fin=min(inicio+9,limite)
        pendientes=[p for p in range(inicio,fin+1) if not (salida/f'{p:04}.txt').is_file()]
        if pendientes:
            prefijo=temporal/'pagina'
            comando=[ejecutable,'-f',str(inicio),'-l',str(fin),'-scale-to',str(escala),'-png',str(pdf),str(prefijo)]
            try:r=subprocess.run(comando,capture_output=True,timeout=90)
            except subprocess.TimeoutExpired:
                comando[comando.index(str(escala))]='1600'
                r=subprocess.run(comando,capture_output=True,timeout=90)
            if r.returncode:raise RuntimeError('Render PDF fallido; conservar checkpoint')
            imagenes={int(p.stem.rsplit('-',1)[1]):p for p in temporal.glob('pagina-*.png')}
            entradas=[{'entrada':str(imagenes[p].resolve()),'salida':str((salida/f'{p:04}.txt').resolve())} for p in pendientes]
            lista=temporal/'lote.json';guardar_json(lista,entradas)
            # Se evalúa nuestro propio script como bloque, sin cambiar ExecutionPolicy.
            quote=lambda s:"'"+str(s).replace("'","''")+"'"
            ps='& ([scriptblock]::Create([IO.File]::ReadAllText('+quote(RAIZ/'scripts/ocr_windows.ps1')+'))) -Lista '+quote(lista)
            try:r=subprocess.run(['powershell.exe','-NoProfile','-Command',ps],capture_output=True,timeout=90)
            except subprocess.TimeoutExpired:
                # Mantener páginas ya escritas; aislar solo las que faltan.
                for entrada in entradas:
                    if Path(entrada['salida']).is_file():continue
                    guardar_json(lista,[entrada])
                    subprocess.run(['powershell.exe','-NoProfile','-Command',ps],capture_output=True,timeout=45,check=True)
                r=subprocess.CompletedProcess(ps,0)
            if r.returncode:raise RuntimeError('OCR Windows fallido; conservar checkpoint y revisar permiso/idioma')
            # Solo PNG generados dentro del temporal comprobado; conservar tres muestras.
            for numero,p in imagenes.items():
                if numero in {min(5,n),max(1,n//2),max(1,n-2)}:
                    shutil.copyfile(p,salida/f'muestra_{numero:04}.png')
                if not p.resolve().is_relative_to(temporal.resolve()):raise ValueError('Ruta temporal fuera de raíz')
                p.unlink()
        if pendientes or fin==limite:
            print(f"OCR {f['id']}: páginas {inicio}–{fin}/{limite}",flush=True)
    for p in range(1,limite+1):
        ruta=salida/f'{p:04}.txt';t=ruta.read_text(encoding='utf-8')
        paginas.append({'pagina_pdf':p,'ruta':ruta.relative_to(RAIZ).as_posix(),'sha256':huella(ruta),'caracteres':len(t.strip())})
    combinado=salida/'completo.txt'
    combinado.write_text('\n\n'.join(f'[PÁGINA PDF {p}]\n'+(salida/f'{p:04}.txt').read_text(encoding='utf-8') for p in range(1,limite+1)),encoding='utf-8',newline='\n')
    r={'id':f['id'],'fecha_utc':ahora(),'original_sha256':sha,'paginas_original':n,'paginas_procesadas':limite,
       'completo':limite==n,'motor':'Windows.Media.Ocr, es-ES ya instalado','resolucion':f'Páginas reanudadas a {escala} píxeles; checkpoints previos pueden ser 2400. Respaldo 1600 ante timeout.',
       'ruta_txt':combinado.relative_to(RAIZ).as_posix(),'sha256_txt':huella(combinado),
       'paginas_con_150_caracteres':sum(p['caracteres']>=150 for p in paginas),'paginas':paginas,
       'contenido':caracterizar_texto(combinado.read_text(encoding='utf-8')),
       'estado':'pendiente_revision_muestras','limites':'OCR sin confianza numérica disponible; no valida tablas ni cifras. Español puede degradar inglés. Original conservado.'}
    guardar_json(salida/'resultado.json',r)
    return r


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--ids',nargs='+',required=True);p.add_argument('--procesos',type=int,choices=[1,2,3],default=2);p.add_argument('--max-paginas',type=int);p.add_argument('--escala',type=int,choices=[1600,2400],default=2400);a=p.parse_args()
    m=json.loads((RAIZ/'data/manifests/fuentes.json').read_text(encoding='utf-8'))
    fs=[f for f in m['fuentes'] if f['id'] in a.ids and f['estado']=='descargada']
    if len(fs)!=len(set(a.ids)):p.error('Selección no disponible')
    fs=[f for f in fs if not any(x['papel']=='texto_alternativo_revisado' for x in f['archivos'])]
    if not fs:
        print('Todas las alternativas solicitadas ya están revisadas y registradas; no se repite OCR.')
        return
    informe=RAIZ/'docs/recuperacion_ocr.json'
    prev=json.loads(informe.read_text(encoding='utf-8')) if informe.exists() else {'documentos':[]}
    por_id={r['id']:r for r in prev['documentos']}
    with ProcessPoolExecutor(max_workers=a.procesos) as pool:
        futures={pool.submit(recuperar,f,a.max_paginas,a.escala):f['id'] for f in fs}
        for fut in as_completed(futures):
            ident=futures[fut]
            try:por_id[ident]=fut.result()
            except Exception as e:
                por_id[ident]={'id':ident,'estado':'fallo_con_checkpoints','tipo_error':type(e).__name__}
                if isinstance(e,subprocess.TimeoutExpired):
                    por_id[ident].update(etapa=Path(e.cmd[0]).name,timeout_segundos=e.timeout)
            guardar_json(informe,{'fecha_utc':ahora(),'manifiesto_no_modificado':True,'documentos':list(por_id.values())})
            print(ident,por_id[ident]['estado'],flush=True)


if __name__=='__main__':main()
