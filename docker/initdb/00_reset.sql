-- Roda uma vez, quando o contêiner do banco sobe com o volume vazio.
-- A pasta db/ é montada em /db (ver docker-compose.yml).
\i /db/reset.sql
