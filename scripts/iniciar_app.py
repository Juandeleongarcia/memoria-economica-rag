"""Arranque local Windows y PowerShell: sin descargas, ingesta ni claves en logs."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import socket
import sys
import threading
import time
import webbrowser

RAIZ=Path(__file__).resolve().parents[1]


def preparar_motor(url):
    """Carga única del servicio existente, sin inferencias Groq ni ingesta."""
    import httpx
    print('Preparando el motor con los recursos locales…')
    try:
        respuesta=httpx.post(url+'/api/preparar',timeout=240,trust_env=False)
        respuesta.raise_for_status()
        print('Motor preparado. La aplicación está lista.')
        return True
    except httpx.HTTPError:
        print('No se pudo completar la preparación. Abre la aplicación para reintentarlo; comprueba los recursos locales y que Ollama esté iniciado.')
        return False


def comprobar_recursos():
    if Path(sys.prefix).resolve()!=(RAIZ/'.venv').resolve():raise ValueError('Utiliza el Python de .venv del proyecto.')
    if sys.version_info[:2]!=(3,13):raise ValueError('El proyecto requiere Python 3.13.')
    for r in ['data/processed/memoria_economica.sqlite3','config/permisos_contexto.json','indexes/e5/activo.json','frontend/index.html','frontend/js/app.js','frontend/js/core.js','frontend/css/app.css']:
        if not (RAIZ/r).is_file():raise ValueError('Falta el recurso local '+r+'. No se descarga ni reconstruye automáticamente.')
    pointer=json.loads((RAIZ/'indexes/e5/activo.json').read_text(encoding='utf-8'))
    generation=(RAIZ/'indexes/e5'/pointer['generacion']).resolve()
    if not generation.is_relative_to((RAIZ/'indexes/e5').resolve()) or not (generation/'indice.faiss').is_file():raise ValueError('No se encuentra el índice FAISS activo.')
    model=json.loads((RAIZ/'config/modelo_e5.json').read_text(encoding='utf-8'))
    folder=(RAIZ/model['ruta_local']).resolve()
    if not folder.is_relative_to((RAIZ/'models').resolve()) or any(not (folder/f['archivo']).is_file() for f in model['archivos']):raise ValueError('El modelo E5 local está incompleto. No se descargará automáticamente.')
    manifest=json.loads((RAIZ/'frontend/assets/vendor/manifest.json').read_text(encoding='utf-8'))
    for nombre,f in manifest['archivos'].items():
        p=(RAIZ/'frontend/assets/vendor'/nombre).resolve()
        if not p.is_relative_to((RAIZ/'frontend/assets/vendor').resolve()) or not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=f['sha256']:raise ValueError('La biblioteca local Plotly está ausente o alterada.')
    from memoria_economica.llm.ollama import ClienteOllama
    from memoria_economica.rag.motor.permisos import PoliticaPermisos
    client=ClienteOllama()
    try:client.comprobar()
    except Exception:
        import shutil,subprocess,os
        exe=shutil.which('ollama') or str(Path(os.environ.get('LOCALAPPDATA',''))/'Programs/Ollama/ollama.exe')
        if not Path(exe).is_file():raise ValueError('No se encuentra Ollama. Inícialo manualmente; no se instalará ni descargará nada.')
        subprocess.Popen([exe,'serve'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=subprocess.CREATE_NO_WINDOW if sys.platform=='win32' else 0)
        for _ in range(30):
            try:client.comprobar();break
            except Exception:time.sleep(1)
    try:client.comprobar()
    finally:client.cerrar()
    PoliticaPermisos()
    return {'correcto':True,'python':sys.version.split()[0],'plotly':manifest['version'],'descargas':False,'reconstrucciones':False,'generaciones':0}


def main():
    sys.stdout.reconfigure(encoding='utf-8');sys.stderr.reconfigure(encoding='utf-8')
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--puerto',type=int,default=8000);parser.add_argument('--sin-navegador',action='store_true');parser.add_argument('--comprobar',action='store_true');a=parser.parse_args()
    try:
        if not 1024<=a.puerto<=65535:raise ValueError('El puerto debe estar entre 1024 y 65535.')
        resultado=comprobar_recursos()
        if a.comprobar:print(json.dumps(resultado,ensure_ascii=False));return 0
        import httpx
        url=f'http://127.0.0.1:{a.puerto}'
        with socket.socket() as sock:ocupado=sock.connect_ex(('127.0.0.1',a.puerto))==0
        if ocupado:
            try:existente=httpx.get(url+'/api/salud',timeout=2,trust_env=False).json().get('servicio')=='memoria-economica'
            except Exception:existente=False
            if not existente:raise ValueError('El puerto está ocupado por otra aplicación. Utiliza --puerto 8001 o cierra ese servicio.')
            print('La Memoria Económica ya está abierta en '+url+'. Cierra su consola original para detenerla.')
            preparar_motor(url)
            if not a.sin_navegador:webbrowser.open(url)
            return 0
        terminado=threading.Event()
        def abrir():
            for _ in range(120):
                if terminado.is_set():return
                try:
                    if httpx.get(url+'/api/salud',timeout=1,trust_env=False).status_code==200:
                        preparar_motor(url)
                        if not a.sin_navegador:webbrowser.open(url)
                        return
                except httpx.HTTPError:pass
                terminado.wait(.5)
            print('El servidor no respondió a tiempo. Revisa la consola; puedes abrir '+url+' manualmente.')
        print('\nLA MEMORIA ECONÓMICA\n'+url+'\nMantén esta ventana abierta. Pulsa Ctrl+C para cerrar correctamente el servidor.\nLa primera preparación del motor puede tardar varios segundos.\n')
        threading.Thread(target=abrir,daemon=True).start()
        import uvicorn
        try:uvicorn.run('memoria_economica.backend.app:app',host='127.0.0.1',port=a.puerto,workers=1,access_log=False,log_level='warning',timeout_graceful_shutdown=30)
        finally:terminado.set()
        return 0
    except ValueError as e:print('No se pudo iniciar: '+str(e));return 1
    except Exception:print('No se pudo iniciar. Comprueba los recursos locales y el servicio Ollama con qwen3.5:4b.');return 1


if __name__=='__main__':raise SystemExit(main())
