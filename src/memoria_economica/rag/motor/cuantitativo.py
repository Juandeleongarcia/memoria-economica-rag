"""Selección explícita, aritmética Decimal y salidas gráficas sin cifras inventadas."""
from __future__ import annotations

import json
from ..almacenamiento.consultas import EvidenciaInsuficiente, SeleccionAmbigua
from ..almacenamiento.calculos import (variacion, resumen, referencia, compatibles,
                                      periodos_ausentes, capitalizar_tasas)

FORMULAS = {
    'absoluta': 'b - a', 'porcentual': '(b / a - 1) × 100',
    'crecimiento': '(b / a - 1) × 100', 'acumulado': '(b / a - 1) × 100',
    'puntos_porcentuales': 'b - a (niveles expresados en %)',
    'cagr': '((b / a) ** (1 / años) - 1) × 100',
}


def segura_observacion(o):
    """Lista positiva de campos públicos: nunca devuelve rutas locales."""
    return {**referencia(o), 'periodo_inicio':o['periodo_inicio'], 'periodo_fin':o['periodo_fin'],
            'fuente_nombre':o['fuente_nombre'], 'indicador_id':o['indicador_id'],
            'metodologia':o['metodologia'], 'magnitud':o['magnitud']}


def _opcion(s):
    return {k:s[k] for k in ('serie_id','fuente_id','codigo_original','territorio_id','unidad','frecuencia','ajuste_estacional','dimensiones_json')}


class Cuantitativo:
    def __init__(self, consultas, catalogo):
        self.q = consultas
        self.catalogo = catalogo

    def seleccionar(self, territorio, indicador, plan):
        ids, justificacion = self.catalogo.resolver(indicador)
        concepto=getattr(self.catalogo,'conceptos',{}).get(indicador)
        if concepto:ids,justificacion=self.catalogo.resolver(concepto['nombre'])
        fuentes = self.catalogo.fuentes_resueltas(plan.fuentes,pregunta=plan.pregunta_resuelta)
        if not fuentes and indicador in ('pib_real','pib_pc_real') and any(t.startswith('EUROSTAT:') for t in plan.territorios):
            ids=['eurostat:nama_10_pc' if indicador=='pib_pc_real' else 'eurostat:nama_10_gdp']
        opciones = []
        for identidad in ids:
            opciones.extend(self.q.fuentes_disponibles(territorio, identidad, frecuencia=plan.frecuencia))
        if fuentes:
            opciones = [s for s in opciones if s['fuente_id'] in fuentes]
        if not opciones:
            raise EvidenciaInsuficiente('No hay serie para el territorio, concepto y filtros solicitados')
        politica = justificacion
        if not fuentes and indicador in ('pib_nominal','pib_pc_nominal'):
            import re
            if not re.search(r'moneda local|yuan|euros?|libras?|pesetas?',plan.pregunta_resuelta,re.I):
                codigo='NY.GDP.MKTP.CD' if indicador=='pib_nominal' else 'NY.GDP.PCAP.CD'
                internacional=[s for s in opciones if s['fuente_id'].startswith('wb_') and s['codigo_original']==codigo and s['frecuencia']=='A']
                if len(internacional)==1:
                    opciones=internacional
                    politica+=' Nivel nominal: serie anual del Banco Mundial en dólares estadounidenses corrientes; no es una tasa ni un nivel real y no se empalma con otras fuentes.'
        if not fuentes and indicador=='pib_real':
            import re
            # Definición internacional comparable, nunca empalme de monedas.
            # Una unidad solicitada expresamente conserva la desambiguación.
            if not re.search(r'moneda local|yuan|euros?|libras?|pesetas?',plan.pregunta_resuelta,re.I):
                internacional=[s for s in opciones if s['fuente_id'].startswith('wb_') and s['codigo_original']=='NY.GDP.MKTP.KD']
                if len(internacional)==1:
                    opciones=internacional
                    politica+=' Nivel de PIB real: se prioriza la serie internacional del Banco Mundial NY.GDP.MKTP.KD en dólares constantes, con el año base publicado; no representa dólares corrientes ni moneda local y no se empalma con otra fuente.'
        # Comparaciones de niveles reales con agregados Eurostat: misma fuente,
        # unidad, año base y frecuencia para TODOS los territorios del turno.
        if not fuentes and indicador in ('pib_real','pib_pc_real') and any(t.startswith('EUROSTAT:') for t in plan.territorios):
            fuente='eurostat_pib_pc' if indicador=='pib_pc_real' else 'eurostat_pib'
            opciones=[s for s in opciones if s['fuente_id']==fuente]
            politica+=' Comparación con agregado Eurostat: volumen encadenado, referencia 2020, euros; misma definición para todos los territorios, sin empalmes.'
            if 'EUROSTAT:EA' in plan.territorios:politica+=' Zona euro EA de composición variable oficial (EA11–EA21 según año); no equivale a composición constante y sus cambios deben considerarse al interpretar la evolución.'
            if 'EUROSTAT:EU27_2020' in plan.territorios:politica+=' Unión Europea EU27_2020: composición de 27 países constante, distinta de Europa y de la zona euro.'
        # Decisiones por familias, publicadas y conservadoras. No se concatenan fuentes.
        if len(opciones)>1 and not fuentes:
            if ids == ['pib_pc_real']:
                mpd = [s for s in opciones if s['fuente_id'].startswith('mpd_')]
                if mpd:
                    opciones = mpd
                    politica += ' Se prioriza Maddison para PIB real por habitante histórico; PPA y año base de su edición, sin empalmes.'
            elif any(s['fuente_id'].startswith('wb_') for s in opciones):
                wb = [s for s in opciones if s['fuente_id'].startswith('wb_')]
                # Solo si una definición WB, no escoger arbitrariamente entre umbrales/sectores.
                if len({s['codigo_original'] for s in wb})==1:
                    opciones = wb
                    politica += ' Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.'
        if len(opciones)>1 and all(s['fuente_id']=='ine_paro' for s in opciones):
            totales = [s for s in opciones if all(json.loads(s['dimensiones_json']).get(k)==v for k,v in {'Sexo':'Ambos sexos','Edad':'Total'}.items())]
            if totales:
                opciones = totales
                politica += ' EPA: ambos sexos y edad total; no se promedian subgrupos.'
        if len(opciones)!=1:
            raise SeleccionAmbigua('Existen definiciones/unidades/frecuencias diferentes; especifique una fuente o código. Opciones: '+json.dumps([_opcion(s) for s in opciones[:8]],ensure_ascii=False))
        return opciones[0], politica

    def ejecutar(self, plan):
        # Todas las lecturas y cálculos de un turno usan la misma edición/snapshot.
        self.q._db.execute('BEGIN')
        try:return self._ejecutar(plan)
        finally:self.q._db.rollback()

    def ultimo_anio(self,plan):
        """Extremo real de las mismas series seleccionadas, sin red ni empalmes."""
        from datetime import date
        finales=[]
        for indicador in plan.indicadores:
            for territorio in plan.territorios:
                try:s,_=self.seleccionar(territorio,indicador,plan)
                except EvidenciaInsuficiente:continue
                row=self.q._db.execute("SELECT max(periodo_inicio) FROM observaciones_vigentes WHERE serie_id=? AND valor_decimal IS NOT NULL AND estado<>'prevision' AND periodo_inicio<=?",(s['serie_id'],date.today().isoformat())).fetchone()
                if row and row[0]:finales.append(row[0][:4])
        if not finales:raise EvidenciaInsuficiente('No hay observaciones no previstas para resolver el extremo abierto.')
        return max(finales)

    def _ejecutar(self, plan):
        if not plan.territorios or not plan.indicadores:
            raise SeleccionAmbigua('Indique territorio e indicador económico con su definición.')
        if plan.operacion=='disponibilidad':return self.disponibilidad(plan)
        if not plan.desde or not plan.hasta:
            raise SeleccionAmbigua('Indique un año o intervalo concreto; no se presupone que el último dato sea actual.')
        if plan.desde > plan.hasta:
            raise SeleccionAmbigua('El intervalo temporal está invertido.')
        salida = {'observaciones':[], 'calculos':[], 'tablas':[], 'graficos':[], 'limitaciones':[], 'texto':[], 'faltantes':[]}
        grupos = []
        for indicador in plan.indicadores:
            actuales = []
            for territorio in plan.territorios:
                try:
                    seleccion, politica = self.seleccionar(territorio, indicador, plan)
                    datos = self.q.serie(seleccion['serie_id'], plan.desde, plan.hasta, plan.incluir_previsiones)
                    if not datos:
                        raise EvidenciaInsuficiente('Sin datos en el intervalo solicitado (previsiones excluidas por defecto)')
                    if len(datos)>600:
                        raise SeleccionAmbigua('Más de 600 puntos por serie: reduzca el intervalo o especifique una frecuencia adecuada; no se agregan ni truncan datos.')
                    salida['limitaciones'].append(politica)
                    from .geografia import descripcion_agregado
                    composicion=descripcion_agregado(territorio,plan.desde,plan.hasta)
                    if composicion:salida['limitaciones'].append(composicion)
                    presentes = [o for o in datos if o['valor_decimal'] is not None]
                    if not presentes:
                        raise EvidenciaInsuficiente('No hay valores numéricos disponibles')
                    if seleccion['frecuencia'] in ('A','Q','M'):
                        ausentes = periodos_ausentes(datos, plan.desde, plan.hasta, seleccion['frecuencia'])
                        if ausentes:
                            salida['faltantes'].append(f'{territorio}, {indicador}: periodos ausentes '+', '.join(ausentes[:40])+(' …' if len(ausentes)>40 else ''))
                    estados = sorted({o['estado'] for o in presentes})
                    salida['limitaciones'].append(f'{territorio}: estados originales {", ".join(estados)}. «no_clasificado» no acredita dato observado.')
                    filas = []
                    for o in presentes:
                        public = segura_observacion(o)
                        public['definicion_unidad']={k:seleccion[k] for k in ('moneda_iso','escala_decimal','precios','anio_base','ajuste_ppa','anio_ppa','unidad_metadatos')}
                        if seleccion['fuente_id'] in ('eurostat_pib','eurostat_pib_pc') and json.loads(seleccion['dimensiones_json']).get('unit') in ('CLV20_MEUR','CLV20_EUR_HAB'):
                            public['definicion_unidad']['anio_referencia_volumen_encadenado']=2020
                        public['evidencia_id'] = 'O'+str(o['observacion_id'])
                        salida['observaciones'].append(public)
                        filas.append({'evidencia_id':public['evidencia_id'], 'fecha':o['periodo_inicio'], 'periodo':o['periodo_original'], 'valor':o['valor_decimal'], 'valor_original':o['valor_original'], 'unidad':o['unidad'], 'estado':o['estado'], 'fuente_id':o['fuente_id']})
                    etiqueta = f'{territorio} — {indicador} — {seleccion["fuente_id"]}'
                    tabla = {'etiqueta':etiqueta, 'serie_id':seleccion['serie_id'], 'columnas':['periodo','valor','unidad','estado','fuente_id'], 'filas':filas,
                             'indicador_id':indicador,'unidad':seleccion['unidad'], 'frecuencia':seleccion['frecuencia'], 'seleccion':_opcion(seleccion)}
                    salida['tablas'].append(tabla)
                    if len(filas)>1 or (plan.grafico and plan.desde==plan.hasta):
                        salida['graficos'].append({'tipo':'barras' if len(filas)==1 else 'linea', 'etiqueta':etiqueta,'indicador_id':indicador,'codigo_original':seleccion['codigo_original'], 'unidad':seleccion['unidad'], 'frecuencia':seleccion['frecuencia'],'puntos':filas, 'conectar_huecos':False, 'interpolacion':False})
                    actuales.append(presentes)
                    if plan.operacion in FORMULAS:
                        if plan.operacion=='acumulado' and presentes[0]['indicador_id'] in ('pib_crecimiento','inflacion'):
                            if salida['faltantes']:
                                raise EvidenciaInsuficiente('No se capitalizan tasas con periodos ausentes')
                            calculo = capitalizar_tasas(presentes)
                            calculo['formula'] = '(producto(1 + tasa_anual / 100) - 1) × 100'
                        else:
                            # Requerir extremos EXACTOS: no sustituir por el primer/último dato disponible.
                            a = self.q.punto(seleccion['serie_id'], plan.desde, plan.incluir_previsiones)
                            b = self.q.punto(seleccion['serie_id'], plan.hasta, plan.incluir_previsiones)
                            calculo = variacion(a,b,plan.operacion)
                            calculo['formula'] = FORMULAS[plan.operacion]
                        calculo.update(evidencia_id='C'+str(len(salida['calculos'])+1), etiqueta=etiqueta)
                        salida['calculos'].append(calculo)
                    elif plan.operacion in ('media','minimo','maximo'):
                        calculo = resumen(presentes)
                        calculo.update(operacion=plan.operacion, evidencia_id='C'+str(len(salida['calculos'])+1), etiqueta=etiqueta,
                                       formula='suma(x) / n' if plan.operacion=='media' else plan.operacion+'(x)')
                        calculo['resultado_decimal'] = calculo['media_decimal'] if plan.operacion=='media' else calculo[plan.operacion]['valor_decimal']
                        salida['calculos'].append(calculo)
                    from .descriptivo import analizar,NOMBRES
                    nombre=NOMBRES.get(territorio,territorio)
                    if territorio not in NOMBRES:
                        import sqlite3
                        try:
                            native=self.q._db.execute('SELECT nombre FROM territorios WHERE territorio_id=?',(territorio,)).fetchone()
                            if native:nombre=native[0]
                        except sqlite3.Error:pass  # Fixtures sin catálogo geográfico.
                    concepto=getattr(self.catalogo,'conceptos',{}).get(indicador,{})
                    etiqueta=f"{nombre} — {concepto.get('nombre',indicador)}"
                    tabla['etiqueta']=etiqueta
                    for graph in salida['graficos']:
                        if graph.get('puntos') is filas:graph['etiqueta']=etiqueta
                    if len(presentes)>1 and plan.operacion in ('serie','comparar'):
                        descripcion,derivados=analizar(presentes,nombre,concepto.get('nombre',indicador))
                        salida['texto'].extend(descripcion)
                        for c in derivados:c.update(evidencia_id='C'+str(len(salida['calculos'])+1),etiqueta=etiqueta);salida['calculos'].append(c)
                    else:
                        from .descriptivo import frase_valor
                        salida['texto'].extend(frase_valor(o,nombre,concepto.get('nombre',indicador)) for o in presentes[:4])
                except EvidenciaInsuficiente as e:
                    salida['faltantes'].append(f'{territorio}, {indicador}: {e.detalle}')
            grupos.append(actuales)
        if plan.operacion=='comparar':
            for grupo in grupos:
                if len(grupo)>1:
                    # Comprueba por periodo común sin mezclar ediciones/metodologías.
                    mapa = [{o['periodo_original']:o for o in g} for g in grupo]
                    comunes = set.intersection(*(set(m) for m in mapa))
                    if not comunes:
                        raise EvidenciaInsuficiente('No hay periodos comunes para comparar')
                    for p in comunes:
                        for m in mapa[1:]: compatibles(mapa[0][p],m[p],entre_territorios=True)
        if plan.operacion=='comparar':
            from .descriptivo import comparar,NOMBRES
            for indicador,grupo in zip(plan.indicadores,grupos):
                concepto=getattr(self.catalogo,'conceptos',{}).get(indicador,{})
                nombres={g[0]['territorio_id']:NOMBRES.get(g[0]['territorio_id'],g[0]['territorio_id']) for g in grupo if g}
                descripcion,derivados=comparar(grupo,nombres,concepto.get('nombre',indicador));salida['texto'].extend(descripcion)
                for c in derivados:c.update(evidencia_id='C'+str(len(salida['calculos'])+1),etiqueta=concepto.get('nombre',indicador));salida['calculos'].append(c)
        for c in salida['calculos']:
            if c['operacion'] in ('cambio_neto','variacion_relativa_descriptiva','cambio_entre_periodos','diferencia_entre_territorios'):continue
            salida['texto'].append(f'{c["etiqueta"]}: {c["operacion"]} = {c["resultado_decimal"]} {c["unidad"]} [{c["evidencia_id"]}]. Fórmula: {c["formula"]}.')
        if not salida['observaciones']:
            raise EvidenciaInsuficiente('; '.join(salida['faltantes']))
        if plan.operacion in ('serie','comparar'):
            from .descriptivo import sintetizar
            names={t['seleccion']['territorio_id']:t['etiqueta'].split(' — ')[0] for t in salida['tablas']}
            salida['texto']=sintetizar(grupos,self.catalogo,plan,names)
            import re
            if re.search(r'm[aá]xim',plan.pregunta_resuelta,re.I) and re.search(r'puntos porcentuales',plan.pregunta_resuelta,re.I):
                from decimal import Decimal
                for grupo in grupos:
                    for datos in grupo:
                        peak=max(datos,key=lambda o:Decimal(o['valor_decimal']))
                        if len(datos)<2 or peak['periodo_inicio']==datos[0]['periodo_inicio']:continue
                        c=variacion(datos[0],peak,'puntos_porcentuales');c.update(evidencia_id='C'+str(len(salida['calculos'])+1),etiqueta='Cambio desde el inicio hasta el máximo',formula=FORMULAS['puntos_porcentuales']);salida['calculos'].append(c)
                        from .descriptivo import mostrar,unidad_legible
                        salida['texto'].append(f'Desde {datos[0]["periodo_original"]} hasta el máximo de {peak["periodo_original"]}, el aumento fue {mostrar(c["resultado_decimal"])} puntos porcentuales [{c["evidencia_id"]}].')
            if plan.desde==plan.hasta and plan.operacion=='comparar':
                gaps=[c for c in salida['calculos'] if c['operacion']=='diferencia_entre_territorios']
                for c in gaps:salida['texto'].append(f'Diferencia entre los valores comparados: [{c["evidencia_id"]}].')
            used=set(re.findall(r'\[(C\d+)\]','\n'.join(salida['texto'])))
            salida['calculos']=[c for c in salida['calculos'] if c['evidencia_id'] in used]
        return salida

    def disponibilidad(self,plan):
        salida={'observaciones':[],'calculos':[],'tablas':[],'graficos':[],'limitaciones':[], 'texto':[],'faltantes':[]}
        for indicador in plan.indicadores:
            for territorio in plan.territorios:
                s,politica=self.seleccionar(territorio,indicador,plan)
                condicion="o.serie_id=? AND o.valor_decimal IS NOT NULL AND o.periodo_inicio>='1900-01-01' AND (? OR o.estado<>'prevision')"
                parametros=(s['serie_id'],int(plan.incluir_previsiones))
                resumen=dict(self.q._db.execute('SELECT count(*) AS observaciones,min(o.periodo_inicio) AS desde,max(o.periodo_fin) AS hasta FROM observaciones_vigentes o WHERE '+condicion,parametros).fetchone())
                if not resumen['observaciones']:raise EvidenciaInsuficiente('No hay valores vigentes en el ámbito temporal del proyecto')
                extremos=[]
                for orden in ('ASC','DESC'):
                    # Orden proviene de esta tupla fija, nunca del LLM.
                    r=self.q._db.execute('SELECT o.observacion_id,o.periodo_original,o.edicion_id,o.estado,a.sha256 AS archivo_sha256 FROM observaciones_vigentes o JOIN archivos a USING(archivo_id) WHERE '+condicion+' ORDER BY o.periodo_inicio '+orden+' LIMIT 1',parametros).fetchone()
                    extremos.append(dict(r))
                evidencia={'evidencia_id':'S'+str(s['serie_id']),'tipo':'disponibilidad','serie_id':s['serie_id'],
                    'territorio_id':s['territorio_id'],'indicador_id':s['indicador_id'],'fuente_id':s['fuente_id'],
                    'fuente_nombre':s['fuente_nombre'],'url_original':s['url_original'],'codigo_original':s['codigo_original'],
                    'unidad':s['unidad'],'frecuencia':s['frecuencia'],'extremos':extremos,**resumen}
                salida['observaciones'].append(evidencia)
                salida['texto'].append(f'{territorio}, {indicador}: {resumen["observaciones"]} observaciones vigentes entre {resumen["desde"]} y {resumen["hasta"]}, frecuencia {s["frecuencia"]} [{evidencia["evidencia_id"]}].')
                salida['tablas'].append({'etiqueta':'Disponibilidad: '+territorio+' — '+indicador,'columnas':['desde','hasta','observaciones','fuente_id','frecuencia'],'filas':[evidencia]})
                salida['limitaciones'].extend([politica,'Cobertura desde 1900; el primer/último periodo y el conteo no garantizan continuidad ni clasifican los datos como observados. Previsiones excluidas salvo solicitud explícita.'])
        return salida
