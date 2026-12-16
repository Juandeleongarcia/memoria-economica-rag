"""Mismo lanzador, con conexiones del proceso limitadas a loopback.

No modifica adaptadores ni el acceso de otras aplicaciones. No falsifica
respuestas: un intento de acceso externo falla y se registra su recuento.
"""
import json
import socket
import runpy
import sys
from pathlib import Path
from ipaddress import ip_address

ROOT=Path(__file__).resolve().parents[1]
LOG=ROOT/'outputs/fase17/red.json'
stats={'conexiones_locales':0,'intentos_externos_bloqueados':0,'alcance':'Aislamiento de salida del proceso; no desconexión física del adaptador.'}
original_connect=socket.socket.connect;original_ex=socket.socket.connect_ex;original_dns=socket.getaddrinfo

def allowed(host):
    if isinstance(host,bytes):host=host.decode('ascii')
    if host=='localhost':return True
    try:return ip_address(host).is_loopback
    except ValueError:return False

def check(host):
    if not allowed(host):
        stats['intentos_externos_bloqueados']+=1;LOG.write_text(json.dumps(stats,indent=2),encoding='utf-8')
        raise OSError('Salida de red externa bloqueada para esta comprobación local.')

def connect(self,address):
    if isinstance(address,tuple):check(address[0]);stats['conexiones_locales']+=1;LOG.write_text(json.dumps(stats,indent=2),encoding='utf-8')
    return original_connect(self,address)

def connect_ex(self,address):
    if isinstance(address,tuple):check(address[0]);stats['conexiones_locales']+=1;LOG.write_text(json.dumps(stats,indent=2),encoding='utf-8')
    return original_ex(self,address)

def dns(host,*args,**kwargs):
    if host is not None:check(host)
    return original_dns(host,*args,**kwargs)

if __name__=='__main__':
    LOG.parent.mkdir(parents=True,exist_ok=True)
    socket.socket.connect=connect;socket.socket.connect_ex=connect_ex;socket.getaddrinfo=dns
    sys.argv=[str(ROOT/'scripts/iniciar_app.py'),'--sin-navegador']
    runpy.run_path(sys.argv[0],run_name='__main__')
