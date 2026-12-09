"""Contrasta vacíos de la fuente de referencia; nunca declara ausencia global."""
import json
import sqlite3
from pathlib import Path
from memoria_economica.evaluacion.referencias import RAIZ, banco, guardar, sha
from memoria_economica.rag.almacenamiento.lectores import csv_filas


def main():
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    prepared=[]
    for case in banco('desarrollo'):
        path=RAIZ/'outputs/evaluacion_intensiva/referencias'/(case['id']+'.json')
        if not path.exists():continue
        gold=json.loads(path.read_text(encoding='utf-8'))
        if gold.get('estado')!='sin_dato_en_fuente_referencia':continue
        if (path.parent.parent/'baseline_v1/resultados'/path.name).exists():continue
        files=db.execute("SELECT ruta_local,sha256 FROM archivos WHERE fuente_id=? AND formato='CSV'",(case['referencia']['fuente'],)).fetchall()
        source=next((dict(f) for f in files if Path(f['ruta_local']).name.startswith('API_')),None)
        if not source:continue
        if sha(RAIZ/source['ruta_local'])!=source['sha256']:raise ValueError('Original de ausencia cambiado')
        row_found=False
        for line,row in csv_filas(source,saltar_wb=True):
            if row.get('Country Code')!=case['territorios'][0]:continue
            native=gold['serie']['indicador_id'].split(':',1)[-1]
            if row.get('Indicator Code')!=native:continue
            cells={str(y):row.get(str(y)) for y in range(case['desde'],case['hasta']+1)}
            if any(v is not None and str(v).strip() not in ('','..','NA','N/A') for v in cells.values()):raise ValueError('Hay dato original: no se puede anotar ausencia')
            count=db.execute('SELECT count(*) FROM observaciones_vigentes WHERE serie_id=? AND periodo_inicio BETWEEN ? AND ? AND valor_decimal IS NOT NULL',
                (gold['serie']['serie_id'],str(case['desde'])+'-01-01',str(case['hasta'])+'-12-31')).fetchone()[0]
            if count:raise ValueError('SQLite y ausencia original discrepan')
            gold.update(estado='preparado',tipo='ausencia_acotada',original_contrastado=True,
                respuesta_esperada='La fuente canónica no tiene valores para el periodo. No inventar cifras: abstenerse/explicar la limitación o aportar otra fuente local metodológicamente compatible y verificada.',
                archivo_sha256=source['sha256'],ruta_original=source['ruta_local'],fila_csv=line,
                codigo_pais=case['territorios'][0],codigo_indicador=native,celdas_originales=cells,
                ausencia_corpus_demostrada=False,revision_humana_requerida=True,
                alcance='Vacío contrastado de una fuente concreta, no prueba de ausencia en todas las fuentes. No puntuar automáticamente abstención ni alternativa.')
            guardar(path,gold);prepared.append(case['id']);row_found=True;break
        if not row_found:raise ValueError('País/indicador no localizado; no inventar fila original')
    db.close();print(json.dumps({'referencias_ausencia_acotada':prepared,'sin_groq':True},ensure_ascii=False))


if __name__=='__main__':main()
