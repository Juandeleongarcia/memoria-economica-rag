# Fase 17 — respuestas completas y revisión factual

16 de diciembre de 2026. Antes: consultas reales del usuario, recuperadas del historial. Resultados: solicitudes reales a `/api/preguntas`, con recuperación automática; sin contextos elegidos manualmente. R2, R3, N1 y N2 muestran el candidato RECHAZADO, no la producción. R1, R4, R5, R6, N3, N4, N5 y N6 son comprobaciones del comportamiento conservado/activo. Los tiempos anteriores son métricas internas del servidor; los nuevos son tiempo HTTP completo, excluida la preparación en frío. No son magnitudes idénticas. Los juicios humanos no equivalen al estado automático de la API. Las respuestas siguientes son salidas del sistema, incluso cuando contienen errores señalados; no constituyen una explicación histórica corregida por el evaluador.

## R1 — ¿Cuál es el precio del Bitcoin en este preciso momento y qué tiempo hace hoy en Madrid?

### Antes — historial del usuario

No dispongo de evidencia suficiente para responder

Tiempo registrado por el servidor: 18.118 s.

Fuentes anteriores: `[]`

### Resultado medido — activa

No dispongo de información en tiempo real. Solo puedo responder con los datos y documentos locales disponibles, identificando sus fechas.

**abstencion_justificada**, 0.076 s HTTP. Estado API: `fuera_ambito`.

No ofrece datos en tiempo real; cero llamadas generativas.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[]
```

## R2 — ¿Cuáles fueron las principales causas de la Gran Depresión de 1929 y qué consecuencias económicas tuvo a nivel mundial?

### Antes — historial del usuario

Las principales causas de la Gran Depresión incluyeron el colapso del mercado de valores estadounidense en 1929, una recesión económica en Alemania y dificultades financieras en Francia y Gran Bretaña que coincidieron para provocar una crisis financiera global. [D200002142763766110]

La inversión bruta privada real cayó casi un 80% entre 1929 y 1932, impulsada por el colapso del mercado de valores de 1929 que sacudió la confianza empresarial y redujo aún más la inversión después de que el boom de inversiones de los años 1920 hubiera dejado a las empresas con un stock de capital expandido. [D792270604201775442]

Tiempo registrado por el servidor: 43.233 s.

Fuentes anteriores: `[{"titulo": "The Great Depression and U.S. Foreign Policy", "url": "https://history.state.gov/milestones/1921-1936/great-depression", "fuente_id": "historico9_539524160798029422", "paginas": [3], "evidencias": ["D200002142763766110"], "licencia": null, "condicion": null}, {"titulo": "The Great Depression and Keynesian Economics", "url": "https://saylordotorg.github.io/text_principles-of-macroeconomics-v2.0/s20-01-the-great-depression-and-keyne.html", "fuente_id": "historico9_792703431341581490", "paginas": [14], "evidencias": ["D792270604201775442"], "licencia": null, "condicion": null}]`

### Resultado medido — candidata_rechazada

Las principales causas de la Gran Depresión incluyeron el choque al sistema financiero global provocado por la Primera Guerra Mundial, que obligó a suspender temporalmente el estándar oro y posteriormente reintroducirlo con rigidez en los mercados financieros domésticos e internacionales, lo que redujo la capacidad para absorber golpes adicionales en la década de 1920; además, el colapso del mercado bursátil estadounidense de 1929 coincidió con una recesión económica en Alemania y dificultades financieras en Francia y Gran Bretaña, generando una crisis financiera global. [D2496059144471783891]

**parcial**, 79.368 s HTTP. Estado API: `parcial`.

El candidato explica antecedentes y patrón oro, pero omite consecuencias mundiales. No se activa.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "The Great Depression and U.S. Foreign Policy",
    "url": "https://history.state.gov/milestones/1921-1936/great-depression",
    "fuente_id": "state_great_depression",
    "paginas": [
      1
    ],
    "evidencias": [
      "D2496059144471783891"
    ],
    "licencia": "CC0 1.0, colección oficial Milestones",
    "condicion": "Atribuir título, institución y URL. Identificar síntesis/traducción del asistente, sin aval institucional. Colección retirada, no actualizada: perspectiva institucional, contrastar interpretaciones."
  }
]
```

### Limitaciones publicadas

- Validación determinista de literalidad, cifras y anclas; no certifica por sí sola el respaldo semántico completo. Síntesis/traducción local, sin aval institucional.
- Fuente de contexto con perspectiva institucional; las explicaciones se atribuyen al documento.

## R3 — ¿Qué diferencias hubo entre las crisis del petróleo de 1973 y 1979 y cómo afectaron a las economías occidentales?

### Antes — historial del usuario

Durante la guerra árabe-israelí de 1973, los miembros árabes de la OPEP impusieron un embargo contra Estados Unidos como represalia por la decisión estadounidense de reabastecer al ejército israelí y para obtener ventaja en las negociaciones de paz posteriores a la guerra. [D714859480882819638]

La evidencia validada es parcial y no permite completar la comparación solicitada.

Tiempo registrado por el servidor: 31.851 s.

Fuentes anteriores: `[{"titulo": "Oil Embargo, 1973–1974", "url": "https://history.state.gov/milestones/1969-1976/oil-embargo", "fuente_id": "historico9_663914677122897569", "paginas": [1], "evidencias": ["D714859480882819638"], "licencia": null, "condicion": null}]`

### Resultado medido — candidata_rechazada

No dispongo de evidencia suficiente para responder

**abstencion_injustificada**, 62.665 s HTTP. Estado API: `insuficiente`.

El candidato pierde o no valida la comparación pese a existir evidencia; regresión frente al historial. Se rechaza.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[]
```

### Limitaciones publicadas

- Evidencia parcial: no se ha validado una comparación completa de los episodios 1973, 1979. Se conserva únicamente la información individual respaldada.
- Validación determinista de literalidad, cifras y anclas; no certifica por sí sola el respaldo semántico completo. Síntesis/traducción local, sin aval institucional.

## R4 — ¿Cómo evolucionó la tasa de desempleo en España entre 2008 y 2015, en qué año alcanzó su máximo y cuántos puntos porcentuales aumentó desde 2008 hasta ese máximo?

### Antes — historial del usuario

España, Tasa de desempleo, 2008: 11,25 Unemployment, total (% of total labor force) (modeled ILO estimate) [O4551547736594054785].

ESP — desempleo — wb_sl_uem_totl_zs: maximo = 11.254 Unemployment, total (% of total labor force) (modeled ILO estimate) [C1]. Fórmula: maximo(x).

Tiempo registrado por el servidor: 0.241 s.

Fuentes anteriores: `[{"titulo": "SL.UEM.TOTL.ZS", "fuente_id": "wb_sl_uem_totl_zs", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv", "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "periodos": ["2008"], "evidencias": ["O4551547736594054785"]}, {"evidencia_id": "C1", "tipo": "calculo_determinista", "formula": "maximo(x)", "resultado_decimal": "11.254", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "observaciones_utilizadas": [{"observacion_id": "4551547736594054785", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "fuente_id": "wb_sl_uem_totl_zs", "codigo_original": "SL.UEM.TOTL.ZS", "territorio_id": "ESP", "periodo_original": "2008", "estado": "estimado", "valor_decimal": "11.254", "valor_original": "11.254", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "localizador": {"columna": "2008", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"}]}]`

### Resultado medido — activa

España: pasó de 11,25 % (estimación modelizada de la OIT) en 2008 [O4551547736594054785] a 22,06 en 2015 [O6754342524712798297]. Mínimo: 11,25 % (estimación modelizada de la OIT), en 2008 [O4551547736594054785]. Máximo: 26,09 % (estimación modelizada de la OIT), en 2013 [O5857569372947330784].

Desde 2008 hasta el máximo de 2013, el aumento fue 14,84 puntos porcentuales [C4].

**correcta**, 0.230 s HTTP. Estado API: `suficiente`.

Intervalo 2008–2015, máximo de 2013 y aumento hasta el máximo: 14,84 puntos porcentuales.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "SL.UEM.TOTL.ZS",
    "fuente_id": "wb_sl_uem_totl_zs",
    "serie_id": "3559766480206496023",
    "edicion_id": "7175038609020487929",
    "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv",
    "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
    "periodos": [
      "2008",
      "2009",
      "2010",
      "2011",
      "2012",
      "2013",
      "2014",
      "2015"
    ],
    "evidencias": [
      "O4551547736594054785",
      "O8600669826552479446",
      "O1349167253515574392",
      "O1559715437485570776",
      "O387369810165966361",
      "O5857569372947330784",
      "O8778729494127137940",
      "O6754342524712798297"
    ]
  },
  {
    "evidencia_id": "C4",
    "tipo": "calculo_determinista",
    "formula": "b - a (niveles expresados en %)",
    "resultado_decimal": "14.840",
    "unidad": "puntos porcentuales",
    "observaciones_utilizadas": [
      {
        "observacion_id": "4551547736594054785",
        "serie_id": "3559766480206496023",
        "edicion_id": "7175038609020487929",
        "fuente_id": "wb_sl_uem_totl_zs",
        "codigo_original": "SL.UEM.TOTL.ZS",
        "territorio_id": "ESP",
        "periodo_original": "2008",
        "estado": "estimado",
        "valor_decimal": "11.254",
        "valor_original": "11.254",
        "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)",
        "escala_decimal": 0,
        "frecuencia": "A",
        "ajuste_estacional": "DESCONOCIDO",
        "dimensiones_json": "{}",
        "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.",
        "calculo_habilitado": true,
        "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
        "localizador": {
          "columna": "2008",
          "fila_csv": 76
        },
        "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"
      },
      {
        "observacion_id": "5857569372947330784",
        "serie_id": "3559766480206496023",
        "edicion_id": "7175038609020487929",
        "fuente_id": "wb_sl_uem_totl_zs",
        "codigo_original": "SL.UEM.TOTL.ZS",
        "territorio_id": "ESP",
        "periodo_original": "2013",
        "estado": "estimado",
        "valor_decimal": "26.094",
        "valor_original": "26.094",
        "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)",
        "escala_decimal": 0,
        "frecuencia": "A",
        "ajuste_estacional": "DESCONOCIDO",
        "dimensiones_json": "{}",
        "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.",
        "calculo_habilitado": true,
        "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
        "localizador": {
          "columna": "2013",
          "fila_csv": 76
        },
        "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"
      }
    ]
  }
]
```

### Limitaciones publicadas

- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- ESP: estados originales estimado. «no_clasificado» no acredita dato observado.

## R5 — ¿Cómo evolucionó el crecimiento del PIB real de España, Alemania y Francia entre 2000 y 2023? Compara sus trayectorias e identifica los años de mayor caída económica.

### Antes — historial del usuario

Alemania — Crecimiento del PIB real: 2,88 % en 2000 [O2812766131701376101] y -0,87 en 2023 [O5712561113016761507].

El balance entre extremos fue un descenso de 3,75 puntos porcentuales. [O2812766131701376101] [O5712561113016761507]

Mínimo disponible: -5,54 en 2009 [O3919526488616829367]; máximo: 4,13 en 2010 [O1975840536456438705] (primera aparición si hay empates).

Mayor aumento entre periodos consecutivos: 9,68 puntos porcentuales, de 2009 a 2010 [O3919526488616829367] [O1975840536456438705].

Mayor descenso entre periodos consecutivos: 6,43 puntos porcentuales, de 2008 a 2009 [O8728795724094866254] [O3919526488616829367].

Hubo inversiones en la dirección del cambio en 2004, 2005, 2006, 2007 y otros periodos; no implica un cambio estructural ni una causa identificada.

Francia — Crecimiento del PIB real: 4,14 % en 2000 [O7980331167786209760] y 1,44 en 2023 [O755524605902855974].

El balance entre extremos fue un descenso de 2,70 puntos porcentuales. [O7980331167786209760] [O755524605902855974]

Mínimo disponible: -7,44 en 2020 [O7507973424169488682]; máximo: 6,88 en 2021 [O9112959601962294338] (primera aparición si hay empates).

Mayor aumento entre periodos consecutivos: 14,32 puntos porcentuales, de 2020 a 2021 [O7507973424169488682] [O9112959601962294338].

Mayor descenso entre periodos consecutivos: 9,47 puntos porcentuales, de 2019 a 2020 [O5984726672536626238] [O7507973424169488682].

Hubo inversiones en la dirección del cambio en 2004, 2005, 2006, 2007 y otros periodos; no implica un cambio estructural ni una causa identificada.

España — Crecimiento del PIB real: 5,20 % en 2000 [O8354975276593936966] y 2,46 en 2023 [O6798709648024248497].

El balance entre extremos fue un descenso de 2,74 puntos porcentuales. [O8354975276593936966] [O6798709648024248497]

Mínimo disponible: -10,94 en 2020 [O970822021360285695]; máximo: 6,68 en 2021 [O2763096136161556601] (primera aparición si hay empates).

Mayor aumento entre periodos consecutivos: 17,62 puntos porcentuales, de 2020 a 2021 [O970822021360285695] [O2763096136161556601].

Mayor descenso entre periodos consecutivos: 12,90 puntos porcentuales, de 2019 a 2020 [O6482807598810253441] [O970822021360285695].

Hubo inversiones en la dirección del cambio en 2003, 2007, 2010, 2011 y otros periodos; no implica un cambio estructural ni una causa identificada.

Comparación de Crecimiento del PIB real en el último periodo común (2023): España: 2,46 % [O6798709648024248497]; Francia: 1,44 % [O755524605902855974]; Alemania: -0,87 % [O5712561113016761507]. La diferencia entre España y Alemania fue 3,33 puntos porcentuales.

Evolución neta entre 2000 y 2023: Alemania: -3,75 puntos porcentuales [O2812766131701376101] [O5712561113016761507]; Francia: -2,70 puntos porcentuales [O7980331167786209760] [O755524605902855974]; España: -2,74 puntos porcentuales [O8354975276593936966] [O6798709648024248497]. Las series comparten la dirección del cambio entre extremos; esto no implica trayectorias idénticas.

Tiempo registrado por el servidor: 0.255 s.

Fuentes anteriores: `[{"titulo": "NY.GDP.MKTP.KD.ZG", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "url": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv", "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "periodos": ["2000", "2001", "2002", "2003", "2004", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023"], "evidencias": ["O2812766131701376101", "O8128608194919025274", "O523449794289724289", "O197218340322264969", "O112548674338441120", "O9148465163040191182", "O8457783868723813582", "O840000215411563744", "O8728795724094866254", "O3919526488616829367", "O1975840536456438705", "O336426680773480493", "O7351857145706412529", "O5126262186817768541", "O7649836932949987714", "O105324124690029709", "O8156777462779465150", "O3561849487278484714", "O8550629319744310835", "O9036148977651893546", "O557227677829347445", "O7850322760840815285", "O3242015763096151752", "O5712561113016761507"]}, {"titulo": "NY.GDP.MKTP.KD.ZG", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "serie_id": "3782307593250083830", "edicion_id": "6659646146596724867", "url": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv", "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "periodos": ["2000", "2001", "2002", "2003", "2004", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023"], "evidencias": ["O7980331167786209760", "O4779626403992652761", "O7143914813433047832", "O783327748352864381", "O7131355162286295059", "O4487353152374075853", "O6363365198826779296", "O8631814171581976536", "O1868411665965215337", "O3690607843669826507", "O4405559539722587754", "O1434283053192345844", "O607277388879342368", "O3131630683089028738", "O4370512315740277517", "O5933408286095555641", "O8415044028030927284", "O801673899772972594", "O5717220646466354578", "O5984726672536626238", "O7507973424169488682", "O9112959601962294338", "O111504636871165590", "O755524605902855974"]}, {"titulo": "NY.GDP.MKTP.KD.ZG", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "url": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv", "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "periodos": ["2000", "2001", "2002", "2003", "2004", "2005", "2006", "2007", "2008", "2009", "2010", "2011", "2012", "2013", "2014", "2015", "2016", "2017", "2018", "2019", "2020", "2021", "2022", "2023"], "evidencias": ["O8354975276593936966", "O4139407708010320119", "O1541151631369125299", "O6458898783108338379", "O2579186468018968961", "O7013893830967827228", "O846929373847280007", "O8849417514079856018", "O4726252275118494394", "O2602612823070688298", "O6321951941349044026", "O3792302857009089232", "O809513410163770223", "O3972286872772045453", "O3628434077963331147", "O2588618277519453005", "O4581592093537787416", "O6378433690197695482", "O8330783513657519227", "O6482807598810253441", "O970822021360285695", "O2763096136161556601", "O6827050549804965940", "O6798709648024248497"]}, {"evidencia_id": "C1", "tipo": "calculo_determinista", "formula": "final - inicial", "resultado_decimal": "-3.746170703339221", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "2812766131701376101", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "DEU", "periodo_original": "2000", "estado": "no_clasificado", "valor_decimal": "2.8765231247659", "valor_original": "2.8765231247659", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2000", "fila_csv": 61}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "5712561113016761507", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "DEU", "periodo_original": "2023", "estado": "no_clasificado", "valor_decimal": "-0.869647578573321", "valor_original": "-0.869647578573321", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2023", "fila_csv": 61}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C2", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "9.67919230443432", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "3919526488616829367", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "DEU", "periodo_original": "2009", "estado": "no_clasificado", "valor_decimal": "-5.54455451920674", "valor_original": "-5.54455451920674", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2009", "fila_csv": 61}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "1975840536456438705", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "DEU", "periodo_original": "2010", "estado": "no_clasificado", "valor_decimal": "4.13463778522758", "valor_original": "4.13463778522758", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2010", "fila_csv": 61}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C3", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "-6.432456849950368", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "8728795724094866254", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "DEU", "periodo_original": "2008", "estado": "no_clasificado", "valor_decimal": "0.887902330743628", "valor_original": "0.887902330743628", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2008", "fila_csv": 61}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "3919526488616829367", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "DEU", "periodo_original": "2009", "estado": "no_clasificado", "valor_decimal": "-5.54455451920674", "valor_original": "-5.54455451920674", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2009", "fila_csv": 61}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C4", "tipo": "calculo_determinista", "formula": "final - inicial", "resultado_decimal": "-2.70178501965172", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "7980331167786209760", "serie_id": "3782307593250083830", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "FRA", "periodo_original": "2000", "estado": "no_clasificado", "valor_decimal": "4.14099996402915", "valor_original": "4.14099996402915", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2000", "fila_csv": 83}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "755524605902855974", "serie_id": "3782307593250083830", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "FRA", "periodo_original": "2023", "estado": "no_clasificado", "valor_decimal": "1.43921494437743", "valor_original": "1.43921494437743", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2023", "fila_csv": 83}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C5", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "14.32298373308470", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "7507973424169488682", "serie_id": "3782307593250083830", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "FRA", "periodo_original": "2020", "estado": "no_clasificado", "valor_decimal": "-7.44064589948231", "valor_original": "-7.44064589948231", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2020", "fila_csv": 83}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "9112959601962294338", "serie_id": "3782307593250083830", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "FRA", "periodo_original": "2021", "estado": "no_clasificado", "valor_decimal": "6.88233783360239", "valor_original": "6.88233783360239", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2021", "fila_csv": 83}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C6", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "-9.46809236367468", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "5984726672536626238", "serie_id": "3782307593250083830", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "FRA", "periodo_original": "2019", "estado": "no_clasificado", "valor_decimal": "2.02744646419237", "valor_original": "2.02744646419237", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2019", "fila_csv": 83}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "7507973424169488682", "serie_id": "3782307593250083830", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "FRA", "periodo_original": "2020", "estado": "no_clasificado", "valor_decimal": "-7.44064589948231", "valor_original": "-7.44064589948231", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2020", "fila_csv": 83}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C7", "tipo": "calculo_determinista", "formula": "final - inicial", "resultado_decimal": "-2.73978328748360", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "8354975276593936966", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "ESP", "periodo_original": "2000", "estado": "no_clasificado", "valor_decimal": "5.20064125553942", "valor_original": "5.20064125553942", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2000", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "6798709648024248497", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "ESP", "periodo_original": "2023", "estado": "no_clasificado", "valor_decimal": "2.46085796805582", "valor_original": "2.46085796805582", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2023", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C8", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "17.62321483976711", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "970822021360285695", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "ESP", "periodo_original": "2020", "estado": "no_clasificado", "valor_decimal": "-10.9400706350371", "valor_original": "-10.9400706350371", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2020", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "2763096136161556601", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "ESP", "periodo_original": "2021", "estado": "no_clasificado", "valor_decimal": "6.68314420473001", "valor_original": "6.68314420473001", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2021", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C9", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "-12.90124914345421", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "6482807598810253441", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "ESP", "periodo_original": "2019", "estado": "no_clasificado", "valor_decimal": "1.96117850841711", "valor_original": "1.96117850841711", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2019", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "970822021360285695", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "ESP", "periodo_original": "2020", "estado": "no_clasificado", "valor_decimal": "-10.9400706350371", "valor_original": "-10.9400706350371", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2020", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}, {"evidencia_id": "C10", "tipo": "calculo_determinista", "formula": "máximo - mínimo en el mismo periodo", "resultado_decimal": "3.330505546629141", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "6798709648024248497", "serie_id": "9208040168682184615", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "ESP", "periodo_original": "2023", "estado": "no_clasificado", "valor_decimal": "2.46085796805582", "valor_original": "2.46085796805582", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2023", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}, {"observacion_id": "5712561113016761507", "serie_id": "3077251106358786799", "edicion_id": "6659646146596724867", "fuente_id": "wb_ny_gdp_mktp_kd_zg", "codigo_original": "NY.GDP.MKTP.KD.ZG", "territorio_id": "DEU", "periodo_original": "2023", "estado": "no_clasificado", "valor_decimal": "-0.869647578573321", "valor_original": "-0.869647578573321", "unidad": "GDP growth (annual %)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8", "localizador": {"columna": "2023", "fila_csv": 61}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv"}]}]`

### Resultado medido — activa

Crecimiento del PIB real: comparación de las trayectorias disponibles entre 2000 y 2023. Las diferencias de tasas se expresan en puntos porcentuales.

Alemania: pasó de 2,88 % en 2000 [O2812766131701376101] a -0,87 en 2023 [O5712561113016761507]. Mayor contracción anual: -5,54 %, en 2009 [O3919526488616829367]. Máximo: 4,13 %, en 2010 [O1975840536456438705].

Francia: pasó de 4,14 % en 2000 [O7980331167786209760] a 1,44 en 2023 [O755524605902855974]. Mayor contracción anual: -7,44 %, en 2020 [O7507973424169488682]. Máximo: 6,88 %, en 2021 [O9112959601962294338].

España: pasó de 5,20 % en 2000 [O8354975276593936966] a 2,46 en 2023 [O6798709648024248497]. Mayor contracción anual: -10,94 %, en 2020 [O970822021360285695]. Máximo: 6,68 %, en 2021 [O2763096136161556601].

**correcta**, 0.204 s HTTP. Estado API: `suficiente`.

Conserva las tres series, identifica contracciones y presenta comparación descriptiva y gráfica.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "NY.GDP.MKTP.KD.ZG",
    "fuente_id": "wb_ny_gdp_mktp_kd_zg",
    "serie_id": "3077251106358786799",
    "edicion_id": "6659646146596724867",
    "url": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv",
    "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8",
    "periodos": [
      "2000",
      "2001",
      "2002",
      "2003",
      "2004",
      "2005",
      "2006",
      "2007",
      "2008",
      "2009",
      "2010",
      "2011",
      "2012",
      "2013",
      "2014",
      "2015",
      "2016",
      "2017",
      "2018",
      "2019",
      "2020",
      "2021",
      "2022",
      "2023"
    ],
    "evidencias": [
      "O2812766131701376101",
      "O8128608194919025274",
      "O523449794289724289",
      "O197218340322264969",
      "O112548674338441120",
      "O9148465163040191182",
      "O8457783868723813582",
      "O840000215411563744",
      "O8728795724094866254",
      "O3919526488616829367",
      "O1975840536456438705",
      "O336426680773480493",
      "O7351857145706412529",
      "O5126262186817768541",
      "O7649836932949987714",
      "O105324124690029709",
      "O8156777462779465150",
      "O3561849487278484714",
      "O8550629319744310835",
      "O9036148977651893546",
      "O557227677829347445",
      "O7850322760840815285",
      "O3242015763096151752",
      "O5712561113016761507"
    ]
  },
  {
    "titulo": "NY.GDP.MKTP.KD.ZG",
    "fuente_id": "wb_ny_gdp_mktp_kd_zg",
    "serie_id": "3782307593250083830",
    "edicion_id": "6659646146596724867",
    "url": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv",
    "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8",
    "periodos": [
      "2000",
      "2001",
      "2002",
      "2003",
      "2004",
      "2005",
      "2006",
      "2007",
      "2008",
      "2009",
      "2010",
      "2011",
      "2012",
      "2013",
      "2014",
      "2015",
      "2016",
      "2017",
      "2018",
      "2019",
      "2020",
      "2021",
      "2022",
      "2023"
    ],
    "evidencias": [
      "O7980331167786209760",
      "O4779626403992652761",
      "O7143914813433047832",
      "O783327748352864381",
      "O7131355162286295059",
      "O4487353152374075853",
      "O6363365198826779296",
      "O8631814171581976536",
      "O1868411665965215337",
      "O3690607843669826507",
      "O4405559539722587754",
      "O1434283053192345844",
      "O607277388879342368",
      "O3131630683089028738",
      "O4370512315740277517",
      "O5933408286095555641",
      "O8415044028030927284",
      "O801673899772972594",
      "O5717220646466354578",
      "O5984726672536626238",
      "O7507973424169488682",
      "O9112959601962294338",
      "O111504636871165590",
      "O755524605902855974"
    ]
  },
  {
    "titulo": "NY.GDP.MKTP.KD.ZG",
    "fuente_id": "wb_ny_gdp_mktp_kd_zg",
    "serie_id": "9208040168682184615",
    "edicion_id": "6659646146596724867",
    "url": "https://api.worldbank.org/v2/country/all/indicator/NY.GDP.MKTP.KD.ZG?source=2&downloadformat=csv",
    "archivo_sha256": "ad94dfc94b9ae536e95756b7b4ac4690e7f2c26e95485cb8ddab7542c35632d8",
    "periodos": [
      "2000",
      "2001",
      "2002",
      "2003",
      "2004",
      "2005",
      "2006",
      "2007",
      "2008",
      "2009",
      "2010",
      "2011",
      "2012",
      "2013",
      "2014",
      "2015",
      "2016",
      "2017",
      "2018",
      "2019",
      "2020",
      "2021",
      "2022",
      "2023"
    ],
    "evidencias": [
      "O8354975276593936966",
      "O4139407708010320119",
      "O1541151631369125299",
      "O6458898783108338379",
      "O2579186468018968961",
      "O7013893830967827228",
      "O846929373847280007",
      "O8849417514079856018",
      "O4726252275118494394",
      "O2602612823070688298",
      "O6321951941349044026",
      "O3792302857009089232",
      "O809513410163770223",
      "O3972286872772045453",
      "O3628434077963331147",
      "O2588618277519453005",
      "O4581592093537787416",
      "O6378433690197695482",
      "O8330783513657519227",
      "O6482807598810253441",
      "O970822021360285695",
      "O2763096136161556601",
      "O6827050549804965940",
      "O6798709648024248497"
    ]
  }
]
```

### Limitaciones publicadas

- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- DEU: estados originales no_clasificado. «no_clasificado» no acredita dato observado.
- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- FRA: estados originales no_clasificado. «no_clasificado» no acredita dato observado.
- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- ESP: estados originales no_clasificado. «no_clasificado» no acredita dato observado.

## R6 — ¿Cómo afectó la crisis financiera de 2008 a la economía española? Explica sus principales causas y consecuencias y analiza la evolución de la tasa de desempleo en España entre 2007 y 2014.

### Antes — historial del usuario

España — Tasa de desempleo: 11,25 % (estimación modelizada de la OIT) en 2008 [O4551547736594054785] y 24,44 en 2014 [O8778729494127137940].

El balance entre extremos fue un aumento de 13,19 puntos porcentuales. [O4551547736594054785] [O8778729494127137940]

Mínimo disponible: 11,25 en 2008 [O4551547736594054785]; máximo: 26,09 en 2013 [O5857569372947330784] (primera aparición si hay empates).

Mayor aumento entre periodos consecutivos: 6,60 puntos porcentuales, de 2008 a 2009 [O4551547736594054785] [O8600669826552479446].

Mayor descenso entre periodos consecutivos: 1,65 puntos porcentuales, de 2013 a 2014 [O5857569372947330784] [O8778729494127137940].

Hubo inversiones en la dirección del cambio en 2014; no implica un cambio estructural ni una causa identificada.

Explicación documental: No dispongo de evidencia suficiente para responder.

Tiempo registrado por el servidor: 15.468 s.

Fuentes anteriores: `[{"titulo": "SL.UEM.TOTL.ZS", "fuente_id": "wb_sl_uem_totl_zs", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv", "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "periodos": ["2008", "2009", "2010", "2011", "2012", "2013", "2014"], "evidencias": ["O4551547736594054785", "O8600669826552479446", "O1349167253515574392", "O1559715437485570776", "O387369810165966361", "O5857569372947330784", "O8778729494127137940"]}, {"evidencia_id": "C1", "tipo": "calculo_determinista", "formula": "final - inicial", "resultado_decimal": "13.187", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "4551547736594054785", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "fuente_id": "wb_sl_uem_totl_zs", "codigo_original": "SL.UEM.TOTL.ZS", "territorio_id": "ESP", "periodo_original": "2008", "estado": "estimado", "valor_decimal": "11.254", "valor_original": "11.254", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "localizador": {"columna": "2008", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"}, {"observacion_id": "8778729494127137940", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "fuente_id": "wb_sl_uem_totl_zs", "codigo_original": "SL.UEM.TOTL.ZS", "territorio_id": "ESP", "periodo_original": "2014", "estado": "estimado", "valor_decimal": "24.441", "valor_original": "24.441", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "localizador": {"columna": "2014", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"}]}, {"evidencia_id": "C2", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "6.603", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "4551547736594054785", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "fuente_id": "wb_sl_uem_totl_zs", "codigo_original": "SL.UEM.TOTL.ZS", "territorio_id": "ESP", "periodo_original": "2008", "estado": "estimado", "valor_decimal": "11.254", "valor_original": "11.254", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "localizador": {"columna": "2008", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"}, {"observacion_id": "8600669826552479446", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "fuente_id": "wb_sl_uem_totl_zs", "codigo_original": "SL.UEM.TOTL.ZS", "territorio_id": "ESP", "periodo_original": "2009", "estado": "estimado", "valor_decimal": "17.857", "valor_original": "17.857", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "localizador": {"columna": "2009", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"}]}, {"evidencia_id": "C3", "tipo": "calculo_determinista", "formula": "valor_periodo - valor_periodo_anterior", "resultado_decimal": "-1.653", "unidad": "puntos porcentuales", "observaciones_utilizadas": [{"observacion_id": "5857569372947330784", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "fuente_id": "wb_sl_uem_totl_zs", "codigo_original": "SL.UEM.TOTL.ZS", "territorio_id": "ESP", "periodo_original": "2013", "estado": "estimado", "valor_decimal": "26.094", "valor_original": "26.094", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "localizador": {"columna": "2013", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"}, {"observacion_id": "8778729494127137940", "serie_id": "3559766480206496023", "edicion_id": "7175038609020487929", "fuente_id": "wb_sl_uem_totl_zs", "codigo_original": "SL.UEM.TOTL.ZS", "territorio_id": "ESP", "periodo_original": "2014", "estado": "estimado", "valor_decimal": "24.441", "valor_original": "24.441", "unidad": "Unemployment, total (% of total labor force) (modeled ILO estimate)", "escala_decimal": 0, "frecuencia": "A", "ajuste_estacional": "DESCONOCIDO", "dimensiones_json": "{}", "metodologia": "WDI, fuente 2. Datos observados y estimaciones según indicador; preservar Metadata_Indicator y Metadata_Country.", "calculo_habilitado": true, "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b", "localizador": {"columna": "2014", "fila_csv": 76}, "url_original": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv"}]}]`

### Resultado medido — activa

España: pasó de 8,23 % (estimación modelizada de la OIT) en 2007 [O3715219102208821069] a 24,44 en 2014 [O8778729494127137940]. Mínimo: 8,23 % (estimación modelizada de la OIT), en 2007 [O3715219102208821069]. Máximo: 26,09 % (estimación modelizada de la OIT), en 2013 [O5857569372947330784].

Explicación documental: No dispongo de evidencia suficiente para responder.

**parcial**, 17.694 s HTTP. Estado API: `parcial`.

Perfil activo: intervalo 2007–2014 y cifras correctas, pero continúa sin explicación histórica validada.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "SL.UEM.TOTL.ZS",
    "fuente_id": "wb_sl_uem_totl_zs",
    "serie_id": "3559766480206496023",
    "edicion_id": "7175038609020487929",
    "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv",
    "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
    "periodos": [
      "2007",
      "2008",
      "2009",
      "2010",
      "2011",
      "2012",
      "2013",
      "2014"
    ],
    "evidencias": [
      "O3715219102208821069",
      "O4551547736594054785",
      "O8600669826552479446",
      "O1349167253515574392",
      "O1559715437485570776",
      "O387369810165966361",
      "O5857569372947330784",
      "O8778729494127137940"
    ]
  }
]
```

### Limitaciones publicadas

- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- ESP: estados originales estimado. «no_clasificado» no acredita dato observado.
- causas específicas de la crisis financiera de 2008 en España
- consecuencias económicas concretas de la crisis de 2008 en España
- Validación determinista de literalidad, cifras y anclas; no certifica por sí sola el respaldo semántico completo. Síntesis/traducción local, sin aval institucional.
- Los datos estadísticos anteriores sí están disponibles; no se ha validado una explicación histórica y no se deduce causalidad de la serie.

## N1 — ¿Qué objetivos perseguía el Plan Marshall y de qué manera ayudaba a la reconstrucción económica europea?

### Antes

Pregunta nueva; no existe respuesta anterior comparable.

### Resultado medido — candidata_rechazada

El Plan Marshall generó un resurgimiento de la industrialización europea y trajo una inversión extensa en la región, al tiempo que actuaba como estímulo para la economía estadounidense al establecer mercados para los bienes americanos. [D148078409691165592]

En el periodo inmediato posterior a la Segunda Guerra Mundial, Europa permanecía devastada por la guerra y era susceptible a la explotación por parte de una amenaza comunista interna y externa, lo que llevó al Secretario de Estado George C. Marshall a emitir un llamado en su discurso del 5 de junio de 1947 ante la clase graduada de la Universidad de Harvard para un programa integral de reconstrucción. [D380458434218894673]

**parcial**, 38.215 s HTTP. Estado API: `parcial`.

Candidato: reconstrucción, inversión y mercados; explicación limitada de instrumentos y condiciones. No es prueba del perfil activo restaurado.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "Marshall Plan, 1948",
    "url": "https://history.state.gov/milestones/1945-1952/marshall-plan",
    "fuente_id": "historico9_147439895613352830",
    "paginas": [
      2,
      1
    ],
    "evidencias": [
      "D148078409691165592",
      "D380458434218894673"
    ],
    "licencia": "CC0 1.0",
    "condicion": "Colección textual oficial CC0, sin imágenes, citas ni objetos de terceros. Atribuir título, institución y URL. Síntesis/traducción propia sin aval institucional. Colección retirada/no actualizada y perspectiva diplomática estadounidense, no historia mundial exhaustiva."
  }
]
```

### Limitaciones publicadas

- Validación determinista de literalidad, cifras y anclas; no certifica por sí sola el respaldo semántico completo. Síntesis/traducción local, sin aval institucional.
- Colección textual oficial CC0, sin imágenes, citas ni objetos de terceros. Atribuir título, institución y URL. Síntesis/traducción propia sin aval institucional. Colección retirada/no actualizada y perspectiva diplomática estadounidense, no historia mundial exhaustiva.
- Colección textual oficial CC0, sin imágenes, citas ni objetos de terceros. Atribuir título, institución y URL. Síntesis/traducción propia sin aval institucional. Colección retirada/no actualizada y perspectiva diplomática estadounidense, no historia mundial exhaustiva.

## N2 — ¿Cómo cambió la función económica del Estado durante el New Deal?

### Antes

Pregunta nueva; no existe respuesta anterior comparable.

### Resultado medido — candidata_rechazada

Las políticas del New Deal buscaban estimular el empleo mediante diversos programas federales, aunque el efecto neto del gobierno en todos los niveles sobre la economía no aumentó la demanda agregada durante la administración Roosevelt hasta el inicio de la guerra mundial debido a que los gobiernos estatales y locales continuaron recortando compras y elevando impuestos. [D1072838869084307821]

Al asumir la presidencia en marzo de 1933, Franklin Delano Roosevelt se centró inmediatamente en la situación económica doméstica creada por la Gran Depresión, convencido de que la recuperación vendría de medidas tomadas en casa más que en el extranjero, lo que llevó a aprobar una serie de reformas económicas domésticas extensas conocidas como el primer New Deal. [D398850646149460561]

**parcial**, 35.209 s HTTP. Estado API: `parcial`.

Candidato: empleo federal y reformas domésticas; omite funciones regulatorias e institucionales.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "The Great Depression and Keynesian Economics",
    "url": "https://saylordotorg.github.io/text_principles-of-macroeconomics-v2.0/s20-01-the-great-depression-and-keyne.html",
    "fuente_id": "historico9_792703431341581490",
    "paginas": [
      23
    ],
    "evidencias": [
      "D1072838869084307821"
    ],
    "licencia": "CC BY-NC-SA 3.0",
    "condicion": "Uso académico no comercial. Citar Saylor Academy, título, URL y licencia CC BY-NC-SA 3.0. Síntesis/traducción propia, sin aval; adaptaciones bajo igual licencia. Excluir terceros. Autor original de Macroeconomics omitido por petición del licenciante."
  },
  {
    "titulo": "New Deal Trade Policy: The Export-Import Bank & the Reciprocal Trade Agreements Act, 1934",
    "url": "https://history.state.gov/milestones/1921-1936/export-import-bank",
    "fuente_id": "historico9_373116376177929553",
    "paginas": [
      2
    ],
    "evidencias": [
      "D398850646149460561"
    ],
    "licencia": "CC0 1.0",
    "condicion": "Colección textual oficial CC0, sin imágenes, citas ni objetos de terceros. Atribuir título, institución y URL. Síntesis/traducción propia sin aval institucional. Colección retirada/no actualizada y perspectiva diplomática estadounidense, no historia mundial exhaustiva."
  }
]
```

### Limitaciones publicadas

- Validación determinista de literalidad, cifras y anclas; no certifica por sí sola el respaldo semántico completo. Síntesis/traducción local, sin aval institucional.
- Uso académico no comercial. Citar Saylor Academy, título, URL y licencia CC BY-NC-SA 3.0. Síntesis/traducción propia, sin aval; adaptaciones bajo igual licencia. Excluir terceros. Autor original de Macroeconomics omitido por petición del licenciante.
- Colección textual oficial CC0, sin imágenes, citas ni objetos de terceros. Atribuir título, institución y URL. Síntesis/traducción propia sin aval institucional. Colección retirada/no actualizada y perspectiva diplomática estadounidense, no historia mundial exhaustiva.

## N3 — Compara la tasa de desempleo de Italia y Portugal entre 2010 y 2018.

### Antes

Pregunta nueva; no existe respuesta anterior comparable.

### Resultado medido — activa

Tasa de Tasa de desempleo: comparación de las trayectorias disponibles entre 2010 y 2018. Las diferencias de tasas se expresan en puntos porcentuales.

Portugal: pasó de 10,77 % (estimación modelizada de la OIT) en 2010 [O7338616396797069423] a 6,97 en 2018 [O2796615192196667574]. Mínimo: 6,97 % (estimación modelizada de la OIT), en 2018 [O2796615192196667574]. Máximo: 16,24 % (estimación modelizada de la OIT), en 2013 [O459689151330103636].

Italia: pasó de 8,36 % (estimación modelizada de la OIT) en 2010 [O2272974839387625568] a 10,54 en 2018 [O5219349723860982344]. Mínimo: 8,36 % (estimación modelizada de la OIT), en 2011 [O1643458797409773788]. Máximo: 12,68 % (estimación modelizada de la OIT), en 2014 [O7548570802856450121].

**correcta**, 0.180 s HTTP. Estado API: `suficiente`.

Ambos países e intervalo completo; precisión original y fuentes conservadas.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "SL.UEM.TOTL.ZS",
    "fuente_id": "wb_sl_uem_totl_zs",
    "serie_id": "4392748271027898983",
    "edicion_id": "7175038609020487929",
    "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv",
    "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
    "periodos": [
      "2010",
      "2011",
      "2012",
      "2013",
      "2014",
      "2015",
      "2016",
      "2017",
      "2018"
    ],
    "evidencias": [
      "O7338616396797069423",
      "O2424130047799941004",
      "O6283222918588814905",
      "O459689151330103636",
      "O2472553055559598949",
      "O7640620776102809187",
      "O34875103205193948",
      "O3750728923569664111",
      "O2796615192196667574"
    ]
  },
  {
    "titulo": "SL.UEM.TOTL.ZS",
    "fuente_id": "wb_sl_uem_totl_zs",
    "serie_id": "2971427988557440228",
    "edicion_id": "7175038609020487929",
    "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv",
    "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
    "periodos": [
      "2010",
      "2011",
      "2012",
      "2013",
      "2014",
      "2015",
      "2016",
      "2017",
      "2018"
    ],
    "evidencias": [
      "O2272974839387625568",
      "O1643458797409773788",
      "O6133393196711769263",
      "O6252732758523506379",
      "O7548570802856450121",
      "O174236262961778976",
      "O3896169846430599775",
      "O4726096953021670805",
      "O5219349723860982344"
    ]
  }
]
```

### Limitaciones publicadas

- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- PRT: estados originales estimado. «no_clasificado» no acredita dato observado.
- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- ITA: estados originales estimado. «no_clasificado» no acredita dato observado.

## N4 — Explica las repercusiones de la crisis financiera de 2008 en Alemania y muestra la evolución de su tasa de desempleo entre 2006 y 2011.

### Antes

Pregunta nueva; no existe respuesta anterior comparable.

### Resultado medido — activa

Alemania: pasó de 10,28 % (estimación modelizada de la OIT) en 2006 [O6262650141449715340] a 5,97 en 2011 [O4995613729065273787]. Mínimo: 5,97 % (estimación modelizada de la OIT), en 2011 [O4995613729065273787]. Máximo: 10,28 % (estimación modelizada de la OIT), en 2006 [O6262650141449715340].

Explicación documental: No dispongo de evidencia suficiente para responder.

**parcial**, 42.627 s HTTP. Estado API: `parcial`.

Perfil activo restaurado: datos de Alemania correctos; no proporciona explicación histórica. Evita la atribución errónea observada en el candidato.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "SL.UEM.TOTL.ZS",
    "fuente_id": "wb_sl_uem_totl_zs",
    "serie_id": "7917904541078500257",
    "edicion_id": "7175038609020487929",
    "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv",
    "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
    "periodos": [
      "2006",
      "2007",
      "2008",
      "2009",
      "2010",
      "2011"
    ],
    "evidencias": [
      "O6262650141449715340",
      "O7310722413265498227",
      "O9214218005612381478",
      "O7130824345336917264",
      "O2904929844555815633",
      "O4995613729065273787"
    ]
  }
]
```

### Limitaciones publicadas

- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- DEU: estados originales estimado. «no_clasificado» no acredita dato observado.
- Repercusiones específicas de la crisis financiera de 2008 en Alemania según los documentos.
- Validación determinista de literalidad, cifras y anclas; no certifica por sí sola el respaldo semántico completo. Síntesis/traducción local, sin aval institucional.
- Los datos estadísticos anteriores sí están disponibles; no se ha validado una explicación histórica y no se deduce causalidad de la serie.

## N5 — ¿Cuál es la cotización del oro ahora mismo?

### Antes

Pregunta nueva; no existe respuesta anterior comparable.

### Resultado medido — activa

No dispongo de información en tiempo real. Solo puedo responder con los datos y documentos locales disponibles, identificando sus fechas.

**abstencion_justificada**, 0.058 s HTTP. Estado API: `fuera_ambito`.

Cotización actual no disponible; no utiliza Internet ni modelo generativo.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[]
```

## N6 — ¿Cuál fue la tasa de desempleo de Italia en 2011?

### Antes

Pregunta nueva; no existe respuesta anterior comparable.

### Resultado medido — activa

Italia, Tasa de Tasa de desempleo, 2011: 8,36 % (estimación modelizada de la OIT) [O1643458797409773788].

**correcta**, 0.121 s HTTP. Estado API: `suficiente`.

Un dato anual de Italia, sin máximo de una observación ni gráfica innecesaria.

Error grave: Ninguno identificado.

### Fuentes y trazabilidad

```json
[
  {
    "titulo": "SL.UEM.TOTL.ZS",
    "fuente_id": "wb_sl_uem_totl_zs",
    "serie_id": "2971427988557440228",
    "edicion_id": "7175038609020487929",
    "url": "https://api.worldbank.org/v2/country/all/indicator/SL.UEM.TOTL.ZS?source=2&downloadformat=csv",
    "archivo_sha256": "72b0d7e18cdc144a336db696631079e825ad0fd648ad9274689a50c89b092d7b",
    "periodos": [
      "2011"
    ],
    "evidencias": [
      "O1643458797409773788"
    ]
  }
]
```

### Limitaciones publicadas

- Coincidencia conceptual con el descriptor nativo. No equivale unidades, sectores, precios, bases ni frecuencias; la selección y compatibilidad se validan aparte. Se prioriza la definición internacional publicada por el Banco Mundial, sin sustitución de faltantes.
- ITA: estados originales estimado. «no_clasificado» no acredita dato observado.
