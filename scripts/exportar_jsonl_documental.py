"""Exportación local bajo demanda: no duplica el corpus en SQLite ni altera FAISS."""
import argparse,json
from pathlib import Path
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.recuperacion.buscador import Recuperador
from memoria_economica.rag.motor.permisos import PoliticaPermisos
from memoria_economica.rag.almacenamiento.estructura_documental import proyectar


def main():
    p=argparse.ArgumentParser();p.add_argument('--fuente',required=True)
    p.add_argument('--salida',type=Path,default=Path('outputs/fase3/jsonl'));a=p.parse_args()
    folder=(RAIZ/a.salida).resolve()
    if not folder.is_relative_to((RAIZ/'outputs').resolve()):raise ValueError('Exportaciones textuales solo en outputs privado')
    folder.mkdir(parents=True,exist_ok=True)
    if not a.fuente.replace('_','').isalnum():raise ValueError('ID inválido')
    target=folder/(a.fuente+'.jsonl');tmp=target.with_suffix('.tmp');policy=PoliticaPermisos();count=0
    with Recuperador() as r,tmp.open('w',encoding='utf-8') as out:
        for did,d in r.documentos.items():
            if d['fuente_id']!=a.fuente:continue
            rights=policy.documento(d['archivo_sha256'],did,d['fuente_id'])
            if not rights or not rights['recuperacion_textual']:raise ValueError('Exportación textual local bloqueada por permisos')
            meta=r.db.execute('SELECT contenido_json FROM metadatos_documentos WHERE documento_id=?',(did,)).fetchone()
            document=json.loads(meta[0]) if meta else None
            ids=[x[0] for x in r.db.execute('SELECT fragmento_id FROM fragmentos_vigentes WHERE documento_id=? ORDER BY ordinal',(did,))]
            for start in range(0,len(ids),100):
                for f in r._filas(ids[start:start+100]).values():
                    obj=proyectar(f,document,d.get('clase'));obj['procedencia']['fecha_editorial_evidencia']=d['metadata'].get('fecha_publicacion_evidencia')
                    obj['permisos']={'licencia':rights['licencia'],'condicion':rights['condicion'],'llm_local_extractos':rights.get('llm_local_extractos',rights['groq_extractos']),'groq_extractos':rights['groq_extractos'],'uso':'privado local; no permiso de redistribución'}
                    out.write(json.dumps(obj,ensure_ascii=False)+'\n');count+=1
    tmp.replace(target);print(json.dumps({'fragmentos':count,'salida':target.relative_to(RAIZ).as_posix(),'observaciones_modificadas':0,'vectores_modificados':0}))


if __name__=='__main__':main()
