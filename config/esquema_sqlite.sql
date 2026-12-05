-- Esquema base compatible con las pruebas originales. La migración 002 añade
-- procesamiento persistente, revisiones y trazabilidad incremental.
PRAGMA foreign_keys = ON;

CREATE TABLE fuentes (
    fuente_id TEXT PRIMARY KEY,
    institucion TEXT NOT NULL,
    nombre TEXT NOT NULL,
    url_original TEXT NOT NULL,
    licencia TEXT NOT NULL,
    url_licencia TEXT NOT NULL,
    condiciones_reutilizacion TEXT NOT NULL,
    redistribucion_revisada INTEGER NOT NULL DEFAULT 0 CHECK(redistribucion_revisada IN (0,1))
) STRICT;

CREATE TABLE archivos (
    archivo_id INTEGER PRIMARY KEY,
    fuente_id TEXT NOT NULL REFERENCES fuentes,
    sha256 TEXT NOT NULL UNIQUE CHECK(length(sha256)=64),
    ruta_local TEXT NOT NULL UNIQUE,
    formato TEXT NOT NULL CHECK(formato IN ('PDF','TXT','CSV','XLSX','XLS','JSON','HTML','ZIP','DTA','RAR','GZ')),
    bytes INTEGER NOT NULL CHECK(bytes>0),
    descargado_utc TEXT NOT NULL,
    url_descarga TEXT NOT NULL,
    url_resuelta TEXT,
    padre_archivo_id INTEGER REFERENCES archivos,
    papel TEXT NOT NULL CHECK(papel IN ('original','extraido','transformado')),
    metadatos_json TEXT NOT NULL DEFAULT '{}' CHECK(json_valid(metadatos_json))
) STRICT;

-- Una entidad puede ser país, territorio histórico o agregado, sin forzar ISO actual.
CREATE TABLE territorios (
    territorio_id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK(tipo IN ('pais','territorio','historico','region','area_economica','mundo')),
    iso3 TEXT,
    inicio_validez TEXT,
    fin_validez TEXT,
    notas_fronteras TEXT NOT NULL DEFAULT '',
    CHECK(fin_validez IS NULL OR inicio_validez IS NULL OR fin_validez>=inicio_validez)
) STRICT;

CREATE TABLE alias_territorios (
    fuente_id TEXT NOT NULL REFERENCES fuentes,
    codigo_original TEXT NOT NULL,
    territorio_id TEXT NOT NULL REFERENCES territorios,
    PRIMARY KEY(fuente_id,codigo_original)
) STRICT;

CREATE TABLE miembros_agregados (
    agregado_id TEXT NOT NULL REFERENCES territorios,
    miembro_id TEXT NOT NULL REFERENCES territorios,
    desde TEXT NOT NULL,
    hasta TEXT,
    fuente_id TEXT NOT NULL REFERENCES fuentes,
    metodo_agregacion TEXT NOT NULL,
    PRIMARY KEY(agregado_id,miembro_id,desde,fuente_id),
    CHECK(agregado_id<>miembro_id), CHECK(hasta IS NULL OR hasta>=desde)
) STRICT;

CREATE TABLE indicadores (
    indicador_id TEXT PRIMARY KEY,
    nombre TEXT NOT NULL,
    concepto TEXT NOT NULL,
    definicion TEXT NOT NULL,
    naturaleza TEXT NOT NULL CHECK(naturaleza IN ('nominal','real','tasa','indice','conteo','ratio','otro'))
) STRICT;

CREATE TABLE unidades (
    unidad_id TEXT PRIMARY KEY,
    etiqueta TEXT NOT NULL,
    magnitud TEXT NOT NULL CHECK(magnitud IN ('moneda','moneda_por_persona','personas','porcentaje','puntos_porcentuales','ratio','indice','otra')),
    moneda_iso TEXT,
    escala_decimal INTEGER NOT NULL DEFAULT 0,
    precios TEXT NOT NULL CHECK(precios IN ('corrientes','constantes','encadenados','no_aplica','desconocido')),
    anio_base INTEGER,
    ajuste_ppa TEXT NOT NULL CHECK(ajuste_ppa IN ('si','no','desconocido')),
    anio_ppa INTEGER,
    descripcion TEXT NOT NULL
) STRICT;

-- Clave de dimensiones canónica generada por código, nunca por el LLM.
-- Sexo/edad/sector/ajuste estacional/valoración y unidad forman parte de la serie.
CREATE TABLE series (
    serie_id INTEGER PRIMARY KEY,
    fuente_id TEXT NOT NULL REFERENCES fuentes,
    codigo_original TEXT NOT NULL,
    indicador_id TEXT NOT NULL REFERENCES indicadores,
    territorio_id TEXT NOT NULL REFERENCES territorios,
    unidad_id TEXT NOT NULL REFERENCES unidades,
    frecuencia TEXT NOT NULL CHECK(frecuencia IN ('A','Q','M','D','IRREGULAR')),
    ajuste_estacional TEXT NOT NULL CHECK(ajuste_estacional IN ('NSA','SA','SAAR','OTRO','DESCONOCIDO')),
    dimensiones_json TEXT NOT NULL CHECK(json_valid(dimensiones_json)),
    clave_dimensiones TEXT NOT NULL,
    metodologia TEXT NOT NULL,
    rupturas_json TEXT NOT NULL DEFAULT '[]' CHECK(json_valid(rupturas_json)),
    UNIQUE(fuente_id,codigo_original,territorio_id,unidad_id,frecuencia,ajuste_estacional,clave_dimensiones)
) STRICT;

CREATE TABLE ediciones (
    edicion_id INTEGER PRIMARY KEY,
    fuente_id TEXT NOT NULL REFERENCES fuentes,
    etiqueta TEXT NOT NULL,
    publicada_en TEXT,
    extraida_utc TEXT NOT NULL,
    primer_anio_prevision INTEGER,
    notas TEXT NOT NULL DEFAULT '',
    UNIQUE(fuente_id,etiqueta,extraida_utc)
) STRICT;

CREATE TABLE observaciones (
    observacion_id INTEGER PRIMARY KEY,
    serie_id INTEGER NOT NULL REFERENCES series,
    edicion_id INTEGER NOT NULL REFERENCES ediciones,
    periodo_original TEXT NOT NULL,
    periodo_inicio TEXT NOT NULL,
    periodo_fin TEXT NOT NULL,
    -- Decimal canónico como texto conserva precisión; Decimal() validará la ingesta.
    -- No usar SUM/CAST REAL para cálculos exactos sin política explícita.
    valor_decimal TEXT,
    valor_original TEXT,
    estado TEXT NOT NULL CHECK(estado IN ('observado','estimado','reconstruccion_historica','prevision','provisional','ausente','no_clasificado')),
    flags_originales TEXT NOT NULL DEFAULT '',
    archivo_id INTEGER NOT NULL REFERENCES archivos,
    localizador_json TEXT NOT NULL CHECK(json_valid(localizador_json)),
    CHECK(periodo_fin>=periodo_inicio),
    CHECK((estado='ausente' AND valor_decimal IS NULL) OR (estado<>'ausente' AND valor_decimal IS NOT NULL)),
    UNIQUE(serie_id,edicion_id,periodo_original)
) STRICT;

-- Evita atribuir una observación a la edición o archivo de otra fuente.
CREATE TRIGGER observacion_fuente_insert BEFORE INSERT ON observaciones BEGIN
  SELECT CASE WHEN
    (SELECT fuente_id FROM series WHERE serie_id=NEW.serie_id)<>
    (SELECT fuente_id FROM ediciones WHERE edicion_id=NEW.edicion_id) OR
    (SELECT fuente_id FROM series WHERE serie_id=NEW.serie_id)<>
    (SELECT fuente_id FROM archivos WHERE archivo_id=NEW.archivo_id)
  THEN RAISE(ABORT,'Fuentes incompatibles') END;
END;
CREATE TRIGGER observacion_fuente_update BEFORE UPDATE ON observaciones BEGIN
  SELECT CASE WHEN
    (SELECT fuente_id FROM series WHERE serie_id=NEW.serie_id)<>
    (SELECT fuente_id FROM ediciones WHERE edicion_id=NEW.edicion_id) OR
    (SELECT fuente_id FROM series WHERE serie_id=NEW.serie_id)<>
    (SELECT fuente_id FROM archivos WHERE archivo_id=NEW.archivo_id)
  THEN RAISE(ABORT,'Fuentes incompatibles') END;
END;
CREATE INDEX observaciones_periodo ON observaciones(serie_id,periodo_inicio,periodo_fin);

CREATE TABLE documentos (
    documento_id INTEGER PRIMARY KEY,
    archivo_id INTEGER NOT NULL UNIQUE REFERENCES archivos,
    titulo TEXT NOT NULL,
    autor TEXT NOT NULL,
    idioma TEXT NOT NULL,
    fecha_publicacion TEXT,
    cobertura_desde INTEGER,
    cobertura_hasta INTEGER,
    geografia_json TEXT NOT NULL DEFAULT '[]' CHECK(json_valid(geografia_json)),
    clase TEXT NOT NULL CHECK(clase IN ('informe','articulo','discurso','historico','metodologia')),
    version_extractor TEXT NOT NULL,
    ocr_necesario INTEGER NOT NULL DEFAULT 0 CHECK(ocr_necesario IN (0,1))
) STRICT;

CREATE TABLE eventos (
    evento_id TEXT PRIMARY KEY, nombre TEXT NOT NULL,
    desde INTEGER, hasta INTEGER, descripcion TEXT NOT NULL
) STRICT;
CREATE TABLE documentos_eventos (
    documento_id INTEGER NOT NULL REFERENCES documentos,
    evento_id TEXT NOT NULL REFERENCES eventos,
    PRIMARY KEY(documento_id,evento_id)
) STRICT;

CREATE TABLE fragmentos (
    fragmento_id INTEGER PRIMARY KEY,
    documento_id INTEGER NOT NULL REFERENCES documentos,
    ordinal INTEGER NOT NULL CHECK(ordinal>=0),
    texto TEXT NOT NULL CHECK(length(texto)>0),
    pagina_inicio INTEGER CHECK(pagina_inicio>0),
    pagina_fin INTEGER,
    linea_inicio INTEGER CHECK(linea_inicio>0),
    linea_fin INTEGER,
    offset_inicio INTEGER NOT NULL CHECK(offset_inicio>=0),
    offset_fin INTEGER NOT NULL CHECK(offset_fin>offset_inicio),
    sha256_texto TEXT NOT NULL CHECK(length(sha256_texto)=64),
    configuracion_fragmentador TEXT NOT NULL,
    UNIQUE(documento_id,ordinal),
    CHECK(pagina_fin IS NULL OR pagina_fin>=pagina_inicio),
    CHECK(linea_fin IS NULL OR linea_fin>=linea_inicio)
) STRICT;

CREATE VIRTUAL TABLE fragmentos_fts USING fts5(
    texto, content='fragmentos', content_rowid='fragmento_id',
    tokenize='unicode61 remove_diacritics 2'
);
CREATE TRIGGER fragmentos_ai AFTER INSERT ON fragmentos BEGIN
  INSERT INTO fragmentos_fts(rowid,texto) VALUES(new.fragmento_id,new.texto);
END;
CREATE TRIGGER fragmentos_ad AFTER DELETE ON fragmentos BEGIN
  INSERT INTO fragmentos_fts(fragmentos_fts,rowid,texto) VALUES('delete',old.fragmento_id,old.texto);
END;
CREATE TRIGGER fragmentos_au AFTER UPDATE ON fragmentos BEGIN
  INSERT INTO fragmentos_fts(fragmentos_fts,rowid,texto) VALUES('delete',old.fragmento_id,old.texto);
  INSERT INTO fragmentos_fts(rowid,texto) VALUES(new.fragmento_id,new.texto);
END;

CREATE TABLE indices_vectoriales (
    indice_id INTEGER PRIMARY KEY,
    modelo TEXT NOT NULL,
    revision_modelo TEXT NOT NULL,
    dimension INTEGER NOT NULL CHECK(dimension>0),
    normalizado INTEGER NOT NULL CHECK(normalizado IN (0,1)),
    metrica TEXT NOT NULL CHECK(metrica IN ('IP','L2')),
    sha256_indice TEXT NOT NULL CHECK(length(sha256_indice)=64),
    ruta_local TEXT NOT NULL,
    configuracion_json TEXT NOT NULL CHECK(json_valid(configuracion_json))
) STRICT;
CREATE TABLE fragmentos_vectores (
    indice_id INTEGER NOT NULL REFERENCES indices_vectoriales,
    faiss_id INTEGER NOT NULL CHECK(faiss_id>=0),
    fragmento_id INTEGER NOT NULL REFERENCES fragmentos,
    sha256_texto TEXT NOT NULL CHECK(length(sha256_texto)=64),
    PRIMARY KEY(indice_id,faiss_id), UNIQUE(indice_id,fragmento_id)
) STRICT;
