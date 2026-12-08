"""Valida la revisión explícita por SHA. NUNCA concede permisos automáticamente.

--fragmentos cuenta ventanas narrativas candidatas; no garantiza pertinencia ni
autoría de terceros no señalada. Solo lectura sobre el corpus; informe privado.
"""
import argparse
from collections import Counter
import hashlib
import json
import re
from memoria_economica.rag.almacenamiento.base import conectar
from memoria_economica.rag.ingesta.adquisicion import RAIZ
from memoria_economica.rag.motor.contexto import extracto
from memoria_economica.rag.motor.permisos import PoliticaPermisos,narrativo_propio


def ventana_admisible(texto,maximo):
    # Enumerar comienzos de oración: prueba existencia, no selección temática.
    for a in [0,*[m.end() for m in re.finditer(r'[.!?]\s+',texto)]]:
        t,_,_=extracto(texto[a:],'',maximo)
        if narrativo_propio(t):return True
    return False


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--fragmentos',action='store_true');args=p.parse_args()
    politica=PoliticaPermisos();db=conectar(solo_lectura=True);activos={};errores=[]
    for r in db.execute('SELECT d.documento_id,d.fuente_id,a.sha256 FROM documentos d JOIN archivos a USING(archivo_id) WHERE d.activo=1'):
        d=politica.documento(r['sha256'],r['documento_id'],r['fuente_id'])
        if not d:errores.append({'fuente_id':r['fuente_id'],'error':'Versión sin revisión: denegada por defecto'});continue
        activos[r['documento_id']]=d
        for prueba in d['paginas_avisos_revisadas']:
            fila=db.execute('SELECT texto_limpio FROM paginas WHERE documento_id=? AND numero=?',(r['documento_id'],prueba['pagina'])).fetchone()
            if not fila or hashlib.sha256(fila[0].encode()).hexdigest()!=prueba['sha256_texto']:errores.append({'fuente_id':r['fuente_id'],'error':'Aviso local no coincide'})
    informe={'fecha':'2026-12-08','registro_sha256':hashlib.sha256(politica.ruta.read_bytes()).hexdigest(),'documentos_activos':len(activos),'documentos_registrados':len(politica.documentos),
        'documentos_groq':sum(d['groq_extractos'] for d in activos.values()),'documentos_local_exclusivo':sum(d['local_extractos'] and not d['groq_extractos'] for d in activos.values()),
        'documentos_saldo_previo_no_certificado':sum(d.get('saldo_previo_no_certificado',False) for d in activos.values()),
        'categorias':dict(Counter(d['categoria'] for d in activos.values())),'errores':errores,
        'fragmentos_por_permiso':{},'fragmentos_con_ventana':{},'cobertura_editorial':[]}
    porpermiso=Counter();ventanas=Counter();porfuente={}
    if args.fragmentos:
        for r in db.execute('SELECT documento_id,texto FROM fragmentos_vigentes'):
            d=activos.get(r['documento_id'])
            if not d:clase='sin_revision'
            elif not d['recuperacion_textual']:clase='excluido_recuperacion'
            elif d.get('saldo_previo_no_certificado'):clase='saldo_previo_no_certificado'
            elif d['groq_extractos']:clase='groq_extractos'
            elif d['local_extractos']:clase='local_exclusivo'
            else:clase='solo_referencia'
            porpermiso[clase]+=1
            pf=porfuente.setdefault(d['fuente_id'] if d else 'sin_revision',Counter());pf[clase]+=1
            if clase in ('groq_extractos','local_exclusivo','saldo_previo_no_certificado') and ventana_admisible(r['texto'],1000 if clase=='groq_extractos' else 400):ventanas[clase]+=1
        informe['fragmentos_por_permiso']=dict(porpermiso);informe['fragmentos_con_ventana']=dict(ventanas)
        informe['fragmentos_por_fuente']={k:dict(v) for k,v in porfuente.items()}
        for r in db.execute('SELECT documento_id,fuente_id,cobertura_desde,cobertura_hasta,geografia_json FROM documentos WHERE activo=1'):
            informe['cobertura_editorial'].append({**dict(r),'groq':activos[r['documento_id']]['groq_extractos']})
        (RAIZ/'outputs/auditoria_permisos.json').write_text(json.dumps(informe,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    db.close()
    print(json.dumps({k:v for k,v in informe.items() if k not in ('cobertura_editorial','fragmentos_por_fuente')},ensure_ascii=False,indent=2))
    return bool(errores)


if __name__=='__main__':raise SystemExit(main())
