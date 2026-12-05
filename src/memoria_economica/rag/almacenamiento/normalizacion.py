"""Equivalencias explícitas; unidades y metodologías siguen separando las series."""
import json
import re
from functools import lru_cache

from ..ingesta.adquisicion import RAIZ
from .tipos import canonico, identidad, normalizar_nombre, unidad

CONCEPTOS={
 'pib_nominal':('PIB nominal','nominal',['pib nominal','nominal gdp','producto interior bruto nominal']),
 'pib_real':('PIB real','real',['pib real','real gdp','producto interior bruto real']),
 'pib_pc_real':('PIB real por habitante','real',['pib real per capita','real gdp per capita']),
 'pib_crecimiento':('Crecimiento del PIB real','tasa',['crecimiento del pib','gdp growth']),
 'poblacion':('Población','conteo',['poblacion','population']),
 'inflacion':('Inflación de precios de consumo','tasa',['inflacion','inflation','ipc variacion anual']),
 'ipc':('Índice de precios de consumo','indice',['ipc','cpi','consumer price index']),
 'desempleo':('Tasa de desempleo','tasa',['desempleo','paro','unemployment rate']),
 'deuda_pib':('Deuda pública sobre PIB','ratio',['deuda publica porcentaje pib','government debt percent gdp']),
 'tipo_oficial':('Tipo de interés oficial','tasa',['tipo de interes oficial','central bank policy rate']),
 'cuenta_corriente_pib':('Cuenta corriente sobre PIB','ratio',['cuenta corriente porcentaje pib','current account percent gdp']),
 'gini':('Coeficiente de Gini','ratio',['gini','desigualdad gini']),
}
MAPAS={
 'banco_mundial_zip':{'NY.GDP.MKTP.CD':'pib_nominal','NY.GDP.MKTP.CN':'pib_nominal','NY.GDP.MKTP.KD':'pib_real','NY.GDP.MKTP.KN':'pib_real','NY.GDP.MKTP.PP.KD':'pib_real','NY.GDP.PCAP.KD':'pib_pc_real','NY.GDP.PCAP.PP.KD':'pib_pc_real','NY.GDP.MKTP.KD.ZG':'pib_crecimiento','SP.POP.TOTL':'poblacion','FP.CPI.TOTL.ZG':'inflacion','FP.CPI.TOTL':'ipc','SL.UEM.TOTL.ZS':'desempleo','GC.DOD.TOTL.GD.ZS':'deuda_pib','BN.CAB.XOKA.GD.ZS':'cuenta_corriente_pib','SI.POV.GINI':'gini'},
 'gmd':{'nGDP':'pib_nominal','nGDP_USD':'pib_nominal','rGDP':'pib_real','rGDP_USD':'pib_real','rGDP_pc':'pib_pc_real','rGDP_pc_USD':'pib_pc_real','pop':'poblacion','infl':'inflacion','CPI':'ipc','unemp':'desempleo','gen_govdebt_GDP':'deuda_pib','cbrate':'tipo_oficial','CA_GDP':'cuenta_corriente_pib'},
 'imf_serie':{'NGDPD':'pib_nominal','NGDP_RPCH':'pib_crecimiento','LP':'poblacion','PCPIPCH':'inflacion','LUR':'desempleo','GGXWDG_NGDP':'deuda_pib','d':'deuda_pib','BCA_NGDPD':'cuenta_corriente_pib'},
 'fred':{'GDP':'pib_nominal','GDPC1':'pib_real','CPIAUCSL':'ipc','UNRATE':'desempleo','M0892AUSM156SNBR':'desempleo'},
 'mpd_2023':{'gdppc':'pib_pc_real','pop':'poblacion'},
 'jst_r6':{'pop':'poblacion','cpi':'ipc','rgdpmad':'pib_pc_real'},
 'ine_paro':{'paro':'desempleo'},'ocde':{'CPI':'inflacion'},
}


def interpretar_unidad(etiqueta,**extra):
    """Solo patrones inequívocos. El texto nativo completo se conserva siempre."""
    u=unidad(etiqueta);s=normalizar_nombre(etiqueta)
    if '%' in s or 'percent' in s or s in {'pc','pc_gdp','pa','rt'}:u.update(magnitud='porcentaje',precios='no_aplica',ajuste_ppa='no')
    if 'percentage point' in s or s=='pps':u.update(magnitud='puntos_porcentuales',precios='no_aplica')
    if 'index' in s or 'indice' in s:u['magnitud']='indice'
    if 'person' in s or s in {'people','population'}:u.update(magnitud='personas',precios='no_aplica',ajuste_ppa='no')
    if 'ratio' in s or 'fraction' in s:u.update(magnitud='ratio',precios='no_aplica',ajuste_ppa='no')
    for moneda,patron in [('USD',r'us\$|\busd\b|us dollar'),('EUR',r'\beur\b|euro'),('GBP',r'£|pound sterling'),('ESP',r'peseta')]:
        if re.search(patron,s):u.update(moneda_iso=moneda,magnitud='moneda_por_persona' if 'per capita' in s or 'per person' in s else 'moneda')
    for palabra,n in [('billion',9),('miles de millones',9),('million',6),('millones',6),('thousand',3),('miles',3)]:
        if palabra in s:u['escala_decimal']=n;break
    if 'current' in s or 'corriente' in s:u.update(precios='corrientes',ajuste_ppa='no')
    if 'constant' in s or 'constante' in s:u['precios']='constantes'
    if 'chain' in s or 'encadenad' in s:u['precios']='encadenados'
    if 'ppp' in s or 'ppa' in s or 'international $' in s or 'int$' in s:u.update(ajuste_ppa='si',moneda_iso='INT$',magnitud='moneda_por_persona' if 'per capita' in s else 'moneda')
    if 'real gdp' in s:u['precios']='constantes'
    base=re.search(r'(?:constant(?:es)?|reference year|base|precios)\s*(\d{4})|(\d{4})\s*(?:prices|=\s*100)',s)
    if base:u['anio_base']=int(next(x for x in base.groups() if x))
    u.update(extra);return u


class Normalizador:
    def __init__(self,db,manifiesto):
        self.db=db;self.territorios={};self.codigos={};self.unidades={};self.claves_unidades={};self.series={}
        f=next(x for x in manifiesto['fuentes'] if x['id']=='wb_territorios')
        obj=json.loads((RAIZ/f['archivos'][0]['ruta_local']).read_text(encoding='utf-8'))
        for r in obj[1]:
            codigo=r['id'];tipo='mundo' if codigo=='WLD' else 'area_economica' if r['region']['id']=='NA' else 'territorio' if codigo in {'HKG','MAC','PRI','GIB','BMU','ABW','CYM','FRO','PYF','NCL','GRL','VIR','CUW','SXM','MAF','GUM','ASM'} else 'pais'
            db.execute('INSERT OR IGNORE INTO territorios(territorio_id,nombre,tipo,iso3,notas_fronteras) VALUES(?,?,?,?,?)',(codigo,r['name'],tipo,codigo if tipo in {'pais','territorio'} else None,'Geografía del catálogo BM; la metodología de cada serie puede tener fronteras distintas.'))
            for alias in (codigo,r.get('iso2Code',''),r['name']):self._alias(alias,codigo,'catálogo BM')
        for codigo,nombre,alias in [('ESP','España',['España','Spain']),('USA','Estados Unidos',['Estados Unidos','US','United States']),('GBR','Reino Unido',['Reino Unido','UK','United Kingdom']),('DEU','Alemania',['Alemania','Germany','DE']),('FRA','Francia',['Francia','France']),('ITA','Italia',['Italia','Italy']),('CHN','China',['China']),('IND','India',['India']),('JPN','Japón',['Japan','Japón']),('BRA','Brasil',['Brazil','Brasil'])]:
            for a in alias:self._alias(a,codigo,'alias revisado')
        for alias,codigo,nombre in [('USSR','HIST:USSR','Unión Soviética'),('SUN','HIST:USSR','Unión Soviética'),('YUG','HIST:YUG','Yugoslavia'),('CSK','HIST:CSK','Checoslovaquia'),('DDR','HIST:DDR','República Democrática Alemana')]:
            db.execute('INSERT OR IGNORE INTO territorios(territorio_id,nombre,tipo,notas_fronteras) VALUES(?,?,?,?)',(codigo,nombre,'historico','No equivale a países sucesores; conservar geografía de la fuente.'));self._alias(alias,codigo,'histórico revisado')
        for k,(nombre,naturaleza,aliases) in CONCEPTOS.items():
            db.execute('INSERT OR IGNORE INTO indicadores VALUES(?,?,?,?,?,1)',(k,nombre,k,'Equivalencia conceptual; no autoriza combinar unidades, fuentes ni metodologías.',naturaleza))
            for alias in aliases:db.execute('INSERT OR IGNORE INTO alias_indicadores VALUES(?,?,?,?)',(normalizar_nombre(alias),k,'es/en','vocabulario revisado'))
        db.commit()

    def sincronizar_equivalencias(self,fuentes):
        """Reclasifica conceptos revisados sin alterar cifras, ediciones ni IDs."""
        for r in self.db.execute('SELECT codigo_id,fuente_id,codigo_original,nombre_original FROM codigos_indicadores').fetchall():
            f=fuentes[r['fuente_id']];concepto=MAPAS.get(f.get('perfil') or f['id'],{}).get(r['codigo_original'])
            if f['id']=='bis_ws_cbpol':concepto='tipo_oficial'
            if not concepto:continue
            self.db.execute("UPDATE codigos_indicadores SET indicador_id=?,regla_equivalencia='código explícito; vocabulario versión 1' WHERE codigo_id=?",(concepto,r['codigo_id']))
            self.db.execute('UPDATE series SET indicador_id=? WHERE fuente_id=? AND codigo_original=?',(concepto,r['fuente_id'],r['codigo_original']))
            for alias in (r['codigo_original'],r['nombre_original']):
                self.db.execute('DELETE FROM alias_indicadores WHERE alias=? AND procedencia=? AND indicador_id<>?',(normalizar_nombre(alias),f['id'],concepto))
                self.db.execute('INSERT OR IGNORE INTO alias_indicadores VALUES(?,?,?,?)',(normalizar_nombre(alias),concepto,'original',f['id']))

    def _alias(self,alias,codigo,procedencia):
        if not alias:return
        a=normalizar_nombre(alias);self.territorios[a]=codigo
        self.db.execute('INSERT OR IGNORE INTO alias_globales_territorios VALUES(?,?,?,?)',(a,codigo,'original',procedencia))

    def territorio(self,f,r):
        clave=(f['id'],r.territorio)
        if clave in self.territorios:return self.territorios[clave]
        t=self.territorios.get(normalizar_nombre(r.territorio)) or self.territorios.get(normalizar_nombre(r.nombre_territorio))
        if not t:
            t=f['institucion_id'].upper()+':'+r.territorio
            tipo='region' if r.territorio.startswith('INE:') else 'historico' if r.territorio in {'BOE:England','BOE:Great Britain'} else 'area_economica' if r.territorio.startswith(('MPD_REGION:','OWID','ECB:EA','EU','EA')) else 'territorio'
            self.db.execute('INSERT OR IGNORE INTO territorios(territorio_id,nombre,tipo,notas_fronteras) VALUES(?,?,?,?)',(t,r.nombre_territorio or r.territorio,tipo,'Código nativo sin equivalencia territorial revisada; no suponer ISO actual.'))
        self.db.execute('INSERT OR IGNORE INTO alias_territorios VALUES(?,?,?)',(f['id'],r.territorio,t))
        self.db.execute('INSERT OR IGNORE INTO denominaciones_territorios VALUES(?,?,?,?)',(f['id'],r.territorio,r.nombre_territorio or r.territorio,t))
        self.territorios[clave]=t;return t

    def indicador(self,f,r):
        clave=(f['id'],r.codigo)
        if clave in self.codigos:return self.codigos[clave]
        concepto=MAPAS.get(f.get('perfil') or f['id'],{}).get(r.codigo)
        if f['id']=='bis_ws_cbpol':concepto='tipo_oficial'
        i=concepto or f['institucion_id']+':'+r.codigo
        if not concepto:self.db.execute('INSERT OR IGNORE INTO indicadores VALUES(?,?,?,?,?,0)',(i,r.nombre or r.codigo,'nativo',r.definicion or 'Definición no suministrada; consultar metodología original.','otro'))
        self.db.execute('''INSERT INTO codigos_indicadores VALUES(?,?,?,?,?,?,?) ON CONFLICT(codigo_id) DO UPDATE SET nombre_original=excluded.nombre_original,indicador_id=excluded.indicador_id,regla_equivalencia=excluded.regla_equivalencia,metadatos_json=excluded.metadatos_json''',(identidad(*clave),*clave,r.nombre or r.codigo,i,'código explícito' if concepto else 'sin equivalencia conceptual revisada',canonico(r.metadatos)))
        for alias in (r.codigo,r.nombre):
            if alias:self.db.execute('INSERT OR IGNORE INTO alias_indicadores VALUES(?,?,?,?)',(normalizar_nombre(alias),i,'original',f['id']))
        self.codigos[clave]=i;return i

    def unidad(self,f,r,territorio):
        u=dict(r.unidad)
        # Monedas locales/desconocidas y bases no especificadas nunca equivalen entre países/fuentes.
        ambigua=u['magnitud']=='otra' or u['precios']=='desconocido' or (u['precios'] in {'constantes','encadenados'} and not u['anio_base']) or (u['magnitud'].startswith('moneda') and not u['moneda_iso'])
        scope=(f['id'],territorio) if ambigua else None
        clave=(scope,tuple(sorted(u.items())))
        if clave in self.claves_unidades:return self.claves_unidades[clave]
        uid=identidad(u,scope)
        if uid not in self.unidades:
            self.db.execute('INSERT OR IGNORE INTO unidades VALUES(?,?,?,?,?,?,?,?,?,?)',(uid,*[u[k] for k in ('etiqueta','magnitud','moneda_iso','escala_decimal','precios','anio_base','ajuste_ppa','anio_ppa')],canonico({'nativa':u,'ambito':scope})))
            self.unidades[uid]=True
        self.claves_unidades[clave]=uid
        return uid
