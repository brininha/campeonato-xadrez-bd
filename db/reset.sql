-- ============================================================================
-- reset.sql: apaga tudo e recria o banco na ordem certa
-- Uso:  psql -d xadrez -f db/reset.sql
-- \ir inclui os arquivos relativos a esta pasta, então funciona de qualquer
-- diretório (e dentro do contêiner do Docker).
-- ============================================================================

\set ON_ERROR_STOP on
SET client_min_messages TO warning;

DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;

\ir 01_schema.sql
\ir 02_restricoes.sql
\ir 03_consultas.sql
\ir 04_seed.sql
\ir 05_seed_demo.sql
