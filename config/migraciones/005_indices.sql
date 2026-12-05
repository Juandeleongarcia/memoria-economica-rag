-- La clave natural UNIQUE(serie,edición,periodo) y la PK estable ya impiden
-- duplicados. Este segundo índice sobre su hash completo era redundante.
DROP INDEX observaciones_identidad;
PRAGMA user_version=5;
