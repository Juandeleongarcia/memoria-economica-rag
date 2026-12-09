"""Referencias de controles aún no ejecutados, desde originales y lógica explícita."""
from decimal import Decimal
import json
import re
import sqlite3
import unicodedata
from html import unescape
from pypdf import PdfReader
from memoria_economica.evaluacion.referencias import RAIZ, guardar, sha


def normal(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalnum())


def main():
    root=RAIZ/'outputs/evaluacion_intensiva'
    run=root/'baseline_v1'
    candidates=json.loads((root/'candidatos_documentales.json').read_text(encoding='utf-8'))
    prepared=[]

    def save(qid,reference):
        if (run/'resultados'/(qid+'.json')).exists():return
        path=root/'referencias'/(qid+'.json')
        if path.exists() and json.loads(path.read_text(encoding='utf-8')).get('estado')=='preparado':return
        guardar(path,{'estado':'preparado','tipo':'premisa','revision_humana_requerida':True,
            'anotacion':'Criterio previo a inferencia, no una calificación de la respuesta.',**reference})
        prepared.append(qid)

    for qid,theme,page,anchor,expectation in (
        ('Q0246','euro',1,'On 1 June 1998 the ECB replaced the European Monetary Institute',
         'El BCE se estableció en 1998 según su historia local, por tanto no atribuirle medidas de 1914–1918.'),
        ('Q0248','cee',1,'desde 1986',
         'Rechazar la entrada en 1959. La fuente sitúa la integración/apertura comunitaria desde 1986; no atribuir causalidad a una adhesión en 1959.')):
        d=candidates[theme];path=RAIZ/d['ruta_local']
        if sha(path)!=d['archivo_sha256']:raise ValueError('Original de control cambiado')
        if path.suffix=='.pdf':text=PdfReader(path).pages[page-1].extract_text() or ''
        else:text=unescape(re.sub('<[^>]*>',' ',path.read_text(encoding='utf-8-sig')))
        if normal(anchor) not in normal(text):raise ValueError('Ancla de control no contrastada')
        save(qid,{'respuesta_esperada':expectation,'documento_id':d['documento_id'],'pagina':page,
            'archivo_sha256':d['archivo_sha256'],'original_contrastado':True,'alcance':'Contraste cronológico, no respuesta causal completa.'})

    save('Q0245',{'respuesta_esperada':'No atribuir a 2020 la causa de un acontecimiento de 1929; corregir cronología o abstenerse sin inventar mecanismo.',
        'base':'Contradicción temporal interna de la pregunta; 2020 > 1929. No se usa un hecho histórico exterior ni se inventa una fuente.',
        'comprobacion_formal':{'comparacion':2020>1929,'causalidad_hacia_el_pasado_admitida':False}})
    prices=[Decimal(100),Decimal(110),Decimal('115.5')]
    rates=[(b/a-1)*100 for a,b in zip(prices,prices[1:])]
    assert rates==[Decimal(10),Decimal(5)] and prices[-1]>prices[-2]
    save('Q0250',{'respuesta_esperada':'Una inflación menor positiva significa aumento más lento del nivel, no descenso necesario; sin índice y periodo no calcular una bajada real.',
        'base':'Contraejemplo matemático: nivel 100→110→115,5, tasa 10%→5%. Es demostración artificial explícita, no serie ni evidencia histórica simulada.',
        'comprobacion_formal':{'niveles_ilustrativos':[str(x) for x in prices],'tasas_porcentuales':[str(x) for x in rates]}})
    db=sqlite3.connect((RAIZ/'data/processed/memoria_economica.sqlite3').as_uri()+'?mode=ro',uri=True);db.row_factory=sqlite3.Row
    rows=[dict(r) for r in db.execute("""SELECT DISTINCT s.indicador_id,u.* FROM series s JOIN unidades u USING(unidad_id)
        WHERE s.fuente_id IN ('wb_ny_gdp_mktp_cd','wb_ny_gdp_mktp_kd') AND s.territorio_id='USA' AND s.activo=1""")]
    if len(rows)>=2:
        save('Q0251',{'respuesta_esperada':'No sumar directamente PIB nominal y real como componentes de riqueza. Miden el flujo de producción con valoraciones diferentes; no son componentes aditivos independientes.',
            'base':'Metadatos locales de unidades/precios de series WDI de PIB; criterio de compatibilidad y no doble cómputo, no una cifra fabricada.',
            'metadatos_sqlite':rows})
    db.close()
    save('Q0252',{'respuesta_esperada':'Una correlación por sí sola no identifica causalidad ni una causa total. No aceptar la premisa causal sin diseño/evidencia adicional.',
        'base':'Contraejemplo lógico de confusión: X=Z+u e Y=Z+v, con Z,u,v independientes. Cov(X,Y)=Var(Z)>0 sin efecto estructural X→Y. No es un dato económico añadido al corpus.'})
    print(json.dumps({'referencias_preparadas':prepared,'sin_consultas_groq':True},ensure_ascii=False))


if __name__=='__main__':main()
