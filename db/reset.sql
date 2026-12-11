-- ============================================================================
-- reset.sql: apaga tudo e recria o banco na ordem certa
-- Responsável: Frente 1.
--
-- Uso:  psql -d xadrez -f db/reset.sql
--
-- ATENÇÃO: apaga TODOS os dados do esquema public do banco em que rodar.
--
-- Como funciona:
--   * ON_ERROR_STOP faz o psql parar no primeiro erro (sem isso ele seguiria
--     em frente e o banco ficaria pela metade, sem ninguém perceber).
--   * DROP SCHEMA ... CASCADE apaga tabelas, funções e triggers de uma vez,
--     sem precisar saber a ordem das chaves estrangeiras.
--   * \ir inclui os arquivos relativos a ESTA pasta, então o comando funciona
--     de qualquer diretório (e dentro do contêiner do Docker).
--   * A ordem importa: tabelas -> triggers -> consultas -> dados. Os dados
--     entram por último para já passarem pelos triggers.
-- ============================================================================

\set ON_ERROR_STOP on
SET client_min_messages TO warning;

\echo '>> Apagando o esquema public'
DROP SCHEMA IF EXISTS public CASCADE;
CREATE SCHEMA public;

\echo '>> 01_schema.sql: tabelas'
\ir 01_schema.sql
\echo '>> 02_restricoes.sql: triggers'
\ir 02_restricoes.sql
\echo '>> 03_consultas.sql: consultas'
\ir 03_consultas.sql
\echo '>> 04_seed.sql: dados de teste'
\ir 04_seed.sql
\echo '>> 05_seed_demo.sql: dados da demonstração'
\ir 05_seed_demo.sql
\echo '>> Banco recriado com sucesso.'
