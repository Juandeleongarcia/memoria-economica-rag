"""Catálogo superpuesto: no reescribe indicadores, unidades ni observaciones."""
from __future__ import annotations

import json
import re
import sqlite3
from ..ingesta.adquisicion import RAIZ
from ..almacenamiento.tipos import normalizar_nombre
from ..almacenamiento.consultas import EvidenciaInsuficiente, SeleccionAmbigua

GRUPOS_FUENTES={'banco mundial':'wb_','world bank':'wb_','maddison':'mpd_','mpd':'mpd_',
    'fred':'fred_','ine':'ine_','gmd':'gmd_','fmi':'imf_','imf':'imf_','weo':'imf_',
    'jst':'jst_','banco de espana':'bde_','banco de inglaterra':'boe_','bank of england':'boe_',
    'bis':'bis_','bpi':'bis_','banco de pagos internacionales':'bis_','eurostat':'eurostat_',
    'ocde':'ocde_','oecd':'ocde_','bce':'ecb_','banco central europeo':'ecb_',
    'fondo monetario internacional':'imf_','international monetary fund':'imf_',
    'instituto nacional de estadistica':'ine_',
    'cepal':'cepal_','oit':'ilo_','ilo':'ilo_','hfs':'hfs_','historical financial statistics':'hfs_',
    'wid':'wid_','world inequality database':'wid_','our world in data':'owid_','owid':'owid_'}


class Catalogo:
    def __init__(self, consultas):
        self.consultas = consultas
        self.db = consultas._db
        self.conceptos = json.loads((RAIZ/'config/conceptos_motor.json').read_text(encoding='utf-8'))['conceptos']
        self.alias = {}
        for clave, concepto in self.conceptos.items():
            for alias in [clave, concepto['nombre'], *concepto['alias']]:
                self.alias.setdefault(normalizar_nombre(alias), set()).add(clave)
        self.nativos = [dict(r) for r in self.db.execute('SELECT fuente_id,codigo_original,nombre_original,indicador_id FROM codigos_indicadores')]
        # FTS en RAM solo sobre metadatos: no duplica datos, textos ni vectores.
        self.fts = sqlite3.connect(':memory:')
        self.fts.execute("CREATE VIRTUAL TABLE catalogo USING fts5(texto, tokenize='unicode61 remove_diacritics 2')")
        self.fts.executemany('INSERT INTO catalogo(rowid,texto) VALUES (?,?)',
            ((i+1, ' '.join((r['codigo_original'], r['nombre_original'], r['fuente_id']))) for i,r in enumerate(self.nativos)))
        self.ids = {r[0] for r in self.db.execute('SELECT indicador_id FROM indicadores')}
        self.fuentes = {r['fuente_id']: dict(r) for r in self.db.execute('SELECT fuente_id,nombre,institucion FROM fuentes')}
        p=RAIZ/'config/productores_revisados.json'
        self.productores=json.loads(p.read_text(encoding='utf-8'))['productores'] if p.exists() else {}

    def cerrar(self):
        self.fts.close()

    def buscar(self, texto, limite=8):
        palabras = [p for p in re.findall(r'\w+', texto) if len(p)>2][:18]
        if not palabras:
            return []
        query = ' OR '.join('"'+p.replace('"','""')+'"' for p in palabras)
        return [self.nativos[r[0]-1] for r in self.fts.execute('SELECT rowid FROM catalogo WHERE catalogo MATCH ? ORDER BY bm25(catalogo) LIMIT ?', (query, limite))]

    def resolver(self, texto):
        if texto in self.ids:
            return [texto], 'Identidad nativa o equivalencia ya revisada en SQLite.'
        opciones = self.alias.get(normalizar_nombre(texto), set())
        if len(opciones)>1:
            raise SeleccionAmbigua('Concepto ambiguo: '+', '.join(sorted(opciones)))
        if opciones:
            c = self.conceptos[next(iter(opciones))]
            ids = {x for x in c.get('identidades', []) if x in self.ids}
            reglas = {tuple(x) for x in c['codigos']}
            ids.update(r['indicador_id'] for r in self.nativos if (r['fuente_id'],r['codigo_original']) in reglas)
            if ids:
                return sorted(ids), c['justificacion']
        # Una descripción exacta es utilizable sin inventar equivalencias.
        exactos = {r['indicador_id'] for r in self.nativos if normalizar_nombre(r['nombre_original'])==normalizar_nombre(texto) or r['codigo_original']==texto}
        if len(exactos)==1:
            return sorted(exactos), 'Descripción/código original exacto; sin equivalencia adicional.'
        candidatos = self.buscar(texto, 4)
        if candidatos:
            raise SeleccionAmbigua('Seleccione una definición nativa: '+json.dumps(candidatos,ensure_ascii=False))
        raise EvidenciaInsuficiente('No se encuentra el indicador en el catálogo local')

    def fuentes_resueltas(self, textos, pregunta=None):
        if not textos:
            return []
        resultado = set()
        for texto in textos:
            if texto in self.fuentes:
                resultado.add(texto)
                continue
            prefijo = GRUPOS_FUENTES.get(normalizar_nombre(texto))
            coincidencias = {k for k,v in self.fuentes.items() if (prefijo and k.startswith(prefijo)) or normalizar_nombre(texto)==normalizar_nombre(v['nombre'])}
            if not coincidencias:
                raise EvidenciaInsuficiente('Fuente solicitada no identificada en el corpus local')
            resultado.update(coincidencias)
            # Un productor original puede distribuirse en otro portal. Una petición
            # explícita de portal/descarga exclusiva conserva el filtro estricto.
            strict=bool(pregunta and re.search(r'\b(?:portal|descarg|exclusiv|solo|solamente)\w*\b',normalizar_nombre(pregunta)))
            if pregunta and not strict and prefijo in self.productores:
                resultado.update(r['fuente_id'] for r in self.productores[prefijo] if r['fuente_id'] in self.fuentes)
        return sorted(resultado)

    def contexto(self, pregunta):
        # Catálogo conciso. Las identidades nativas adicionales se buscan sin lista fija.
        resumen = '; '.join(k+': '+','.join(v['alias'][:2]) for k,v in self.conceptos.items())
        candidatos=[]
        vistos=set()
        for r in self.buscar(pregunta,16):
            if r['indicador_id'] in vistos:continue
            vistos.add(r['indicador_id'])
            if r['fuente_id'].startswith(('gmd_','hfs_')):
                # Identificadores bibliográficos solamente; no transmitir definiciones
                # ni contenido de las colecciones con condiciones específicas.
                candidatos.append({k:v for k,v in r.items() if k!='nombre_original'})
            else:candidatos.append(r|{'nombre_original':r['nombre_original'][:160]})
            if len(candidatos)>=4:break
        return {'conceptos': resumen, 'candidatos_nativos': candidatos}

    def fuentes_solicitadas(self, pregunta, propuestas, anteriores=()):
        """El LLM no puede inventar una preferencia de fuente que no pidió el usuario."""
        n=normalizar_nombre(pregunta)
        alias={'maddison':['Maddison'],'mpd':['Maddison'],'fred':['FRED'],'banco mundial':['Banco Mundial'],
               'world bank':['Banco Mundial'],'fmi':['FMI'],'imf':['FMI'],'weo':['WEO'],'ine':['INE'],
               'jst':['JST'],'gmd':['GMD'],'banco de espana':['Banco de España']}
        alias.update({k:[k] for k in GRUPOS_FUENTES if k not in alias})
        explicitas=[]
        for a,valores in alias.items():
            if re.search(r'(?<!\w)'+re.escape(a)+r'(?!\w)',n):explicitas.extend(valores)
        for propuesta in propuestas:
            if normalizar_nombre(propuesta) in n:explicitas.append(propuesta)
        if not explicitas and re.search(r'^(?:y |¿?y |comparalo|comparala|compara con|calcul|¿?puedes calcular|muestra|¿?de donde)',n):
            explicitas=list(anteriores)
        return list(dict.fromkeys(explicitas))[:3]

    def cobertura(self):
        ids = set()
        for clave in self.conceptos:
            try: ids.update(self.resolver(clave)[0])
            except (EvidenciaInsuficiente, SeleccionAmbigua): pass
        return {'conceptos':len(self.conceptos), 'alias':len(self.alias), 'identidades_mapeadas':len(ids),
                'identidades_buscables':len(self.ids), 'codigos_buscables':len(self.nativos),
                'identidades_activas':self.db.execute('SELECT count(DISTINCT indicador_id) FROM series WHERE activo=1').fetchone()[0]}
