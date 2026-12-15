"""Lee diagnósticos existentes del revisor descartado. Cero inferencias."""
from mapeo_fase7 import MAP,leer

def main():
    for cid in ('P1','P2'):
        path=MAP/'revision_pilotos'/(cid+'.json')
        if not path.exists():raise FileNotFoundError('Falta el diagnóstico original; no se regenera.')
        record=leer(path)
        print(cid,record['revision']['texto'])

if __name__=='__main__':main()
