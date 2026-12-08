"""Contrasta los resultados reales con archivos, fragmentos y páginas de SQLite."""
import hashlib
import json
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.recuperacion.indice import json_atomico
from memoria_economica.rag.ingesta.adquisicion import RAIZ,ahora,huella


def main():
    privado=RAIZ/'data/processed/pruebas_recuperacion_completas.json'
    datos=json.loads(privado.read_text(encoding='utf-8'));db=conectar(solo_lectura=True)
    archivos={};fallos=[];n=0;fragmentos=set()
    for r in datos['resultados']:
        for f in r['resultados']:
            n+=1;cid=f['fragmento_id'];fragmentos.add(cid)
            fila=db.execute('''SELECT f.texto,f.sha256_texto,d.documento_id,a.ruta_local,a.sha256 FROM fragmentos_vigentes f
                JOIN documentos d USING(documento_id) JOIN archivos a USING(archivo_id) WHERE f.fragmento_id=?''',(cid,)).fetchone()
            if not fila or fila['texto']!=f['texto'] or hashlib.sha256(f['texto'].encode()).hexdigest()!=fila['sha256_texto']:
                fallos.append({'fragmento_id':cid,'motivo':'texto_o_sha'});continue
            ruta=fila['ruta_local']
            if ruta not in archivos:archivos[ruta]=huella(RAIZ/ruta)
            if archivos[ruta]!=fila['sha256'] or fila['sha256']!=f['referencia']['archivo_sha256']:fallos.append({'fragmento_id':cid,'motivo':'archivo_original'})
            partes=[]
            for ref in f['referencia']['paginas_offsets']:
                p=db.execute('SELECT texto_limpio,documento_id,numero FROM paginas WHERE pagina_id=?',(ref['pagina_id'],)).fetchone()
                a,b=ref['inicio_en_pagina'],ref['fin_en_pagina']
                if not p or p['documento_id']!=fila['documento_id'] or p['numero']!=ref['numero'] or not 0<=a<b<=len(p['texto_limpio']):
                    fallos.append({'fragmento_id':cid,'motivo':'pagina_offset'});continue
                partes.append(p['texto_limpio'][a:b])
            if ' '.join(f['texto'].split()) not in ' '.join('\n\n'.join(partes).split()):fallos.append({'fragmento_id':cid,'motivo':'contenido_no_localizable_en_offsets'})
    db.close();reporte={'fecha_utc':ahora(),'correcto':not fallos,'resultados_contrastados':n,'fragmentos_distintos':len(fragmentos),
        'archivos_originales_hash_verificados':len(archivos),'fallos':fallos,
        'alcance':'Texto exacto y SHA del fragmento, hash del archivo original, documento/página/offsets y contenido localizable; no certifica que el fragmento responda la pregunta.'}
    json_atomico(RAIZ/'docs/trazabilidad_recuperacion.json',reporte);print(reporte)
    raise SystemExit(0 if not fallos else 1)


if __name__=='__main__':main()
