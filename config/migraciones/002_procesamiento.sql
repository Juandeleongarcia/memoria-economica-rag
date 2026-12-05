ALTER TABLE indicadores ADD COLUMN normalizado INTEGER NOT NULL DEFAULT 0 CHECK(normalizado IN (0,1));
ALTER TABLE series ADD COLUMN identidad TEXT;
ALTER TABLE series ADD COLUMN activo INTEGER NOT NULL DEFAULT 1 CHECK(activo IN (0,1));
ALTER TABLE ediciones ADD COLUMN huella_entrada TEXT;
ALTER TABLE ediciones ADD COLUMN activo INTEGER NOT NULL DEFAULT 0 CHECK(activo IN (0,1));
ALTER TABLE observaciones ADD COLUMN identidad TEXT;
ALTER TABLE documentos ADD COLUMN identidad TEXT;
ALTER TABLE documentos ADD COLUMN fuente_id TEXT REFERENCES fuentes;
ALTER TABLE documentos ADD COLUMN activo INTEGER NOT NULL DEFAULT 1 CHECK(activo IN (0,1));
ALTER TABLE documentos ADD COLUMN metadatos_json TEXT NOT NULL DEFAULT '{}' CHECK(json_valid(metadatos_json));
ALTER TABLE fragmentos ADD COLUMN identidad TEXT;
ALTER TABLE fragmentos ADD COLUMN tokens INTEGER NOT NULL DEFAULT 0;
ALTER TABLE fragmentos ADD COLUMN seccion TEXT NOT NULL DEFAULT '';
ALTER TABLE fragmentos ADD COLUMN metodo_extraccion TEXT NOT NULL DEFAULT '';
ALTER TABLE fragmentos ADD COLUMN activo INTEGER NOT NULL DEFAULT 1 CHECK(activo IN (0,1));
ALTER TABLE fragmentos ADD COLUMN metadatos_json TEXT NOT NULL DEFAULT '{}' CHECK(json_valid(metadatos_json));
CREATE UNIQUE INDEX series_identidad ON series(identidad);
CREATE UNIQUE INDEX ediciones_entrada ON ediciones(fuente_id,huella_entrada);
CREATE UNIQUE INDEX observaciones_identidad ON observaciones(identidad);
CREATE INDEX observaciones_edicion_serie ON observaciones(edicion_id,serie_id);
CREATE UNIQUE INDEX documentos_identidad ON documentos(identidad);
CREATE UNIQUE INDEX fragmentos_identidad ON fragmentos(identidad);
CREATE INDEX observaciones_estado ON observaciones(estado);
CREATE INDEX series_busqueda ON series(indicador_id,territorio_id,activo,fuente_id);
CREATE INDEX documentos_activos ON documentos(activo,idioma);

CREATE TABLE recursos (
 fuente_id TEXT PRIMARY KEY REFERENCES fuentes,
 estado_descarga TEXT NOT NULL,
 presente INTEGER NOT NULL CHECK(presente IN (0,1)),
 metadatos_json TEXT NOT NULL CHECK(json_valid(metadatos_json))
) STRICT;
CREATE TABLE archivos_procedencias (
 fuente_id TEXT NOT NULL REFERENCES fuentes,
 archivo_id INTEGER NOT NULL REFERENCES archivos,
 ruta_original TEXT NOT NULL,
 sha256 TEXT NOT NULL,
 papel TEXT NOT NULL,
 activo INTEGER NOT NULL DEFAULT 1,
 PRIMARY KEY(fuente_id,ruta_original,sha256)
) STRICT;
DROP TRIGGER observacion_fuente_insert;
DROP TRIGGER observacion_fuente_update;
CREATE TRIGGER observacion_fuente_insert BEFORE INSERT ON observaciones BEGIN
 SELECT CASE WHEN
 (SELECT fuente_id FROM series WHERE serie_id=NEW.serie_id)<>(SELECT fuente_id FROM ediciones WHERE edicion_id=NEW.edicion_id)
 OR NOT EXISTS(SELECT 1 FROM archivos_procedencias p JOIN series s ON s.fuente_id=p.fuente_id WHERE p.archivo_id=NEW.archivo_id AND s.serie_id=NEW.serie_id AND p.activo=1)
 THEN RAISE(ABORT,'Fuentes incompatibles') END;
END;
CREATE TRIGGER observacion_fuente_update BEFORE UPDATE ON observaciones BEGIN
 SELECT CASE WHEN
 (SELECT fuente_id FROM series WHERE serie_id=NEW.serie_id)<>(SELECT fuente_id FROM ediciones WHERE edicion_id=NEW.edicion_id)
 OR NOT EXISTS(SELECT 1 FROM archivos_procedencias p JOIN series s ON s.fuente_id=p.fuente_id WHERE p.archivo_id=NEW.archivo_id AND s.serie_id=NEW.serie_id AND p.activo=1)
 THEN RAISE(ABORT,'Fuentes incompatibles') END;
END;
CREATE TABLE alias_globales_territorios (
 alias TEXT NOT NULL, territorio_id TEXT NOT NULL REFERENCES territorios,
 idioma TEXT NOT NULL DEFAULT 'original', procedencia TEXT NOT NULL,
 PRIMARY KEY(alias,territorio_id,procedencia)
) STRICT;
CREATE TABLE codigos_indicadores (
 codigo_id TEXT PRIMARY KEY,
 fuente_id TEXT NOT NULL REFERENCES fuentes,
 codigo_original TEXT NOT NULL,
 nombre_original TEXT NOT NULL,
 indicador_id TEXT NOT NULL REFERENCES indicadores,
 regla_equivalencia TEXT NOT NULL,
 metadatos_json TEXT NOT NULL CHECK(json_valid(metadatos_json)),
 UNIQUE(fuente_id,codigo_original)
) STRICT;
CREATE TABLE alias_indicadores (
 alias TEXT NOT NULL, indicador_id TEXT NOT NULL REFERENCES indicadores,
 idioma TEXT NOT NULL, procedencia TEXT NOT NULL,
 PRIMARY KEY(alias,indicador_id,idioma,procedencia)
) STRICT;
CREATE INDEX alias_indicadores_busqueda ON alias_indicadores(alias);
CREATE TABLE ejecuciones_procesamiento (
 ejecucion_id TEXT PRIMARY KEY, inicio_utc TEXT NOT NULL, fin_utc TEXT,
 estado TEXT NOT NULL, configuracion_json TEXT NOT NULL CHECK(json_valid(configuracion_json))
) STRICT;
CREATE TABLE procesamientos (
 fuente_id TEXT NOT NULL REFERENCES fuentes,
 etapa TEXT NOT NULL CHECK(etapa IN ('datos','documentos','metadatos')),
 huella_entrada TEXT NOT NULL,
 version_procesador TEXT NOT NULL,
 estado TEXT NOT NULL,
 cursor INTEGER NOT NULL DEFAULT 0,
 registros INTEGER NOT NULL DEFAULT 0,
 descartes_json TEXT NOT NULL DEFAULT '{}' CHECK(json_valid(descartes_json)),
 edicion_id INTEGER REFERENCES ediciones,
 ejecucion_id TEXT REFERENCES ejecuciones_procesamiento,
 actualizado_utc TEXT NOT NULL,
 segundos REAL NOT NULL DEFAULT 0,
 error_tipo TEXT,
 PRIMARY KEY(fuente_id,etapa,huella_entrada)
) STRICT;
CREATE TABLE incidencias_procesamiento (
 incidencia_id INTEGER PRIMARY KEY,
 fuente_id TEXT NOT NULL REFERENCES fuentes,
 huella_entrada TEXT NOT NULL,
 archivo_id INTEGER REFERENCES archivos,
 localizador_json TEXT NOT NULL CHECK(json_valid(localizador_json)),
 clase TEXT NOT NULL,
 detalle TEXT NOT NULL,
 UNIQUE(fuente_id,huella_entrada,archivo_id,localizador_json,clase)
) STRICT;
CREATE TABLE paginas (
 pagina_id INTEGER PRIMARY KEY,
 documento_id INTEGER NOT NULL REFERENCES documentos,
 numero INTEGER NOT NULL CHECK(numero>0),
 texto_original TEXT NOT NULL,
 texto_limpio TEXT NOT NULL,
 sha256_texto TEXT NOT NULL,
 metodo_extraccion TEXT NOT NULL,
 estado TEXT NOT NULL CHECK(estado IN ('util','vacia','error','excluida','ruido')),
 cuantitativo_validado INTEGER NOT NULL DEFAULT 0 CHECK(cuantitativo_validado IN (0,1)),
 metadatos_json TEXT NOT NULL CHECK(json_valid(metadatos_json)),
 UNIQUE(documento_id,numero)
) STRICT;
CREATE TABLE fragmentos_paginas (
 fragmento_id INTEGER NOT NULL REFERENCES fragmentos,
 pagina_id INTEGER NOT NULL REFERENCES paginas,
 inicio_en_pagina INTEGER NOT NULL,
 fin_en_pagina INTEGER NOT NULL,
 PRIMARY KEY(fragmento_id,pagina_id)
) STRICT;
CREATE TABLE cambios_fragmentos (
 cambio_id INTEGER PRIMARY KEY,
 fragmento_id INTEGER NOT NULL REFERENCES fragmentos,
 operacion TEXT NOT NULL CHECK(operacion IN ('alta','baja','modificacion')),
 sha256_texto TEXT NOT NULL,
 configuracion_fragmentador TEXT NOT NULL,
 fecha_utc TEXT NOT NULL
) STRICT;
-- La cola no crea vectores: cada consumidor futuro conserva su propio cursor.
CREATE TABLE consumidores_indices (
 consumidor TEXT PRIMARY KEY, ultimo_cambio_id INTEGER NOT NULL DEFAULT 0,
 revision_modelo TEXT, metadatos_json TEXT NOT NULL DEFAULT '{}' CHECK(json_valid(metadatos_json))
) STRICT;
CREATE VIEW observaciones_vigentes AS
 SELECT o.* FROM observaciones o JOIN ediciones e USING(edicion_id)
 JOIN series s USING(serie_id) JOIN recursos r ON r.fuente_id=s.fuente_id
 WHERE e.activo=1 AND s.activo=1 AND r.presente=1 AND r.estado_descarga='descargada';
CREATE VIEW fragmentos_vigentes AS
 SELECT f.* FROM fragmentos f JOIN documentos d USING(documento_id)
 JOIN recursos r ON r.fuente_id=d.fuente_id
 WHERE f.activo=1 AND d.activo=1 AND r.presente=1 AND r.estado_descarga='descargada';
PRAGMA user_version=2;
